"""Local PCAP -> feature extraction (same output as Kaggle notebook 03), as a command-line tool.

    python -m nids.datasets.extract_local --pcaps D:/CIC-IDS2017/PCAPs --labels D:/CIC-IDS2017/labels \\
        --dataset cic_ids2017 --out D:/nids/features

Output (identical layout and content to notebook 03, consumed unchanged by notebooks 04/05):
    <out>/<dataset>/<table>/<capture_id>.parquet      tables: early_w1..early_w20, flows, seq
    <out>/<dataset>/_done/<capture_id>.json           per-capture stats; a capture with a marker is never redone
    <out>/extraction_summary.json                     aggregate + configuration + label calibration

Label sources (--labels-kind; default: `cic` when --labels is given, else `none`):
    cic           CICFlowMeter CSVs with flow ids (CIC-IDS2017 TrafficLabelling / Distrinet-corrected CSVs,
                  CIC-DDoS2019); the CSV clock offset is MEASURED per capture file (--calibrate-hours range)
    unsw          UNSW-NB15 ground truth (*GT*.csv) + Argus CSVs (UNSW-NB15_[1-4].csv) in the --labels directory
    zeek          Zeek conn.log.labeled files (IoT-23)
    edge_iiotset  Edge-IIoTset folder structure (labels from capture files + attacker hosts; --labels not needed)
    cse_schedule  CSE-CIC-IDS2018 official attack schedule (configs/labels/cse_cic_ids2018_schedule.yaml)
    none          no labels (label = unknown; can be joined later)

Resumable: re-run the same command after an interruption; finished captures are skipped. Works on Linux, macOS and
Windows (worker processes receive the label index once, at start-up).
"""

from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import os
import platform
import sys
import time
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from nids.datasets.archive_extract import PCAP_MAGICS, ExtractConfig, write_summary
from nids.datasets.labels import US, calibrate_offset
from nids.datasets.pipeline import capture_id, is_done, process_capture, sample_flows
from nids.datasets.provenance import CAPTURE_SUFFIXES
from nids.datasets.taxonomy import Taxonomy

REPO = Path(__file__).resolve().parents[2]
TABLES = ("early_w1", "early_w3", "early_w5", "early_w10", "early_w20", "flows", "seq")


def find_pcaps(root: Path) -> list[Path]:
    """Every capture under root: known extension OR pcap/pcapng magic bytes (names do not matter)."""
    out = []
    for p in sorted(root.rglob("*")):
        if not p.is_file() or p.name.endswith((".part", ".json", ".csv", ".parquet")):
            continue
        if p.name.lower().endswith(CAPTURE_SUFFIXES):
            out.append(p)
            continue
        try:
            with open(p, "rb") as fh:
                if fh.read(4) in PCAP_MAGICS:
                    out.append(p)
        except OSError:
            continue
    return out


def build_labels(kind: str, labels: Path | None, dataset: str, captures: Sequence[Path], tax: Taxonomy,
                 tolerance_s: float, dayfirst: bool, log: Any = print) -> tuple[Any, dict[str, Any]]:
    """Return (label index or {capture path: index} or None, info)."""
    if kind == "none":
        return None, {"kind": "none"}
    if kind == "cic":
        from nids.datasets.cic import build_cic_index

        assert labels is not None, "--labels is required for kind 'cic'"
        files = sorted(labels.rglob("*.csv")) if labels.is_dir() else [labels]
        log(f"labels: {len(files)} CSV files -> building index ...")
        idx = build_cic_index(files, dataset, tax, tolerance_us=int(tolerance_s * US), dayfirst=dayfirst)
        return idx, {"kind": "cic", "files": [str(f) for f in files], "rows": len(idx), "dayfirst": dayfirst}
    if kind == "unsw":
        from nids.datasets.unsw import build_unsw_index

        assert labels is not None and labels.is_dir(), "--labels must be the UNSW-NB15 CSV directory"
        gt, argus = sorted(labels.rglob("*GT*.csv")), sorted(labels.rglob("UNSW-NB15_[1-4].csv"))
        return build_unsw_index(gt, argus, tax, tolerance_us=int(tolerance_s * US)), {"kind": "unsw", "gt": len(gt),
                                                                                    "argus": len(argus)}
    if kind == "zeek":
        # IoT-23 / Stratosphere layout: each scenario folder holds its capture(s) and bro/conn.log.labeled. Each
        # capture is labelled from ITS scenario's log only; the index is built inside the worker that processes the
        # capture (memory = largest scenario, not the whole dataset). Zeek ts come from the same capture: offset 0.
        mapping = {str(c): [str(f) for f in zeek_logs_for(c, labels)] for c in captures}
        missing = [c for c, f in mapping.items() if not f]
        for c in missing:
            log(f"  no conn.log.labeled found for {Path(c).name}: its flows will be 'unknown'")
        return PerCaptureZeek(mapping, dataset, tolerance_s), {
            "kind": "zeek", "per_capture": True, "captures_with_labels": len(mapping) - len(missing),
            "label_files": sorted({f for fs in mapping.values() for f in fs})}
    if kind == "edge_iiotset":
        from nids.datasets.edge_iiotset import build_indexes

        idx_by_file, report = build_indexes(captures, tax)
        return idx_by_file, {"kind": "edge_iiotset", "report": report}
    if kind == "cse_schedule":
        from nids.datasets import cse2018_labels as cl

        lab = cl.ScheduleLabeller(cl.load_schedule(REPO / "configs" / "labels" / "cse_cic_ids2018_schedule.yaml", tax))
        batches = []
        for cap in list(captures)[:8]:
            smp = sample_flows(cap, max_flows=20_000)
            batches.append(([str(k[1][0]) for k, _ in smp], [str(k[2][0]) for k, _ in smp],  # type: ignore[index]
                            [t for _, t in smp]))
        lab.offset_us, counts = cl.calibrate_offset(lab, batches)
        log(f"schedule offset utc = local {lab.offset_us / 3600 / US:+g} h | {cl.summarize_offsets(counts)}")
        return lab, {"kind": "cse_schedule", "offset_hours": lab.offset_us / 3600 / US, "counts": counts}
    raise ValueError(f"unknown labels kind {kind!r}")


def zeek_logs_for(capture: Path, labels: Path | None) -> list[Path]:
    """conn.log.labeled file(s) of a capture's scenario: the nearest folder (the capture's own folder, then up to two
    parents, never above `labels` when given) that contains any; a single file passed as --labels is used as is."""
    if labels is not None and labels.is_file():
        return [labels]
    d = capture.parent
    for _ in range(3):
        found = sorted(d.rglob("*conn.log.labeled*"))
        if found:
            return found
        if labels is not None and d.resolve() == labels.resolve():
            break
        d = d.parent
    return []


class PerCaptureZeek:
    """Lazy per-capture Zeek label indexes (picklable spec; the worker builds the index it needs)."""

    def __init__(self, mapping: dict[str, list[str]], dataset: str, tolerance_s: float) -> None:
        self.mapping, self.dataset, self.tolerance_s = mapping, dataset, tolerance_s

    def build(self, capture: str, shard: tuple[int, int] | None = None) -> Any:
        from nids.datasets.zeek import build_zeek_index

        files = self.mapping.get(capture) or []
        if not files:
            return None
        return build_zeek_index(files, self.dataset, Taxonomy.load(REPO / "configs" / "labels" / "taxonomy.yaml"),
                                tolerance_us=int(self.tolerance_s * US), shard=shard)


# ---- worker side ----------------------------------------------------------------------------------------------
_W: dict[str, Any] = {}


def _init_worker(index: Any, cfg: dict[str, Any], out: str) -> None:
    _W.update(index=index, cfg=ExtractConfig(**cfg), out=Path(out))


def _run(task: tuple[str, str, int | None, tuple[int, int] | None, str]) -> dict[str, Any]:
    path, cid, offset, shard, base_cid = task
    idx, cfg = _W["index"], _W["cfg"]
    if isinstance(idx, dict):  # per-file indexes (edge_iiotset)
        idx = idx.get(path)
    elif isinstance(idx, PerCaptureZeek):  # built here (only this shard's labels), freed when the task ends
        idx = idx.build(path, shard)
    if idx is not None and offset is not None and hasattr(idx, "offset_us"):
        idx.offset_us = offset
    res = process_capture(path, _W["out"] / cfg.dataset, cfg.dataset, cid, idx, cfg.windows,
                          idle_timeout_us=cfg.idle_timeout_us, active_timeout_us=cfg.active_timeout_us,
                          flush_incomplete=cfg.flush_incomplete, seq_len=cfg.seq_len, rows_per_group=cfg.rows_per_group,
                          max_packets=cfg.max_packets_per_member, shard=shard, capture_file=base_cid,
                          extra_metadata={"label_offset_us": str(getattr(idx, "offset_us", 0) if idx is not None else 0)})
    for t in TABLES:  # tables the user chose not to keep
        if t not in cfg.keep_tables:
            (_W["out"] / cfg.dataset / t / f"{cid}.parquet").unlink(missing_ok=True)
    return res


# ---- main ------------------------------------------------------------------------------------------------------
def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m nids.datasets.extract_local",
                                 description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pcaps", type=Path, required=True, help="directory with the capture files (searched recursively)")
    ap.add_argument("--out", type=Path, required=True, help="output 'features' directory")
    ap.add_argument("--dataset", default="cic_ids2017", help="dataset name (taxonomy section), e.g. cic_ids2017")
    ap.add_argument("--labels", type=Path, help="label file or directory (see --labels-kind)")
    ap.add_argument("--labels-kind", choices=["cic", "unsw", "zeek", "edge_iiotset", "cse_schedule", "none"])
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    ap.add_argument("--windows", default="1,3,5,10,20", help="early-packet windows")
    ap.add_argument("--keep-tables", default=",".join(TABLES), help="tables to keep (drop e.g. 'seq' to save space)")
    ap.add_argument("--tolerance-s", type=float, default=2.0, help="label time tolerance (seconds)")
    ap.add_argument("--calibrate-hours", default="-6:6", help="candidate CSV clock offsets for 'cic' (hours, a:b)")
    ap.add_argument("--monthfirst", action="store_true", help="CSV dates are m/d/Y (default d/m/Y, CIC-IDS2017)")
    ap.add_argument("--max-packets", type=int, help="trial: only the first N packets of each capture")
    ap.add_argument("--rows-per-group", type=int, default=200_000,
                    help="rows buffered per output table before writing (lower = less RAM, e.g. 50000)")
    ap.add_argument("--only", nargs="*",
                    help="process only captures whose path (e.g. scenario folder 'Capture-43-1') contains one of these")
    ap.add_argument("--shards", type=int, default=1,
                    help="split each big capture into N flow-hash shards processed in parallel (exact same output). "
                         "Use about the number of workers for a few huge captures, e.g. 16")
    ap.add_argument("--shard-min-gb", type=float, default=1.0, help="only captures at least this big are sharded")
    a = ap.parse_args(argv)

    kind = a.labels_kind or ("cic" if a.labels else "none")
    windows = tuple(int(x) for x in a.windows.split(","))
    keep = tuple(t for t in a.keep_tables.split(",") if t)
    bad = [t for t in keep if t not in TABLES]
    if bad:
        ap.error(f"unknown tables {bad}; valid: {', '.join(TABLES)}")
    cfg = ExtractConfig(dataset=a.dataset, windows=windows, keep_tables=keep, workers=a.workers,
                        max_packets_per_member=a.max_packets, rows_per_group=a.rows_per_group)
    out = a.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    tax = Taxonomy.load(REPO / "configs" / "labels" / "taxonomy.yaml")

    caps = find_pcaps(a.pcaps)
    if a.only:
        caps = [c for c in caps if any(s in str(c.relative_to(a.pcaps)) for s in a.only)]
    if not caps:
        print(f"no capture files found under {a.pcaps}", file=sys.stderr)
        return 2
    print(f"{len(caps)} captures, {sum(c.stat().st_size for c in caps) / 2**30:.1f} GiB | dataset={a.dataset} "
          f"labels={kind} | workers={a.workers} | out={out}")

    index, info = build_labels(kind, a.labels, a.dataset, caps, tax, a.tolerance_s, dayfirst=not a.monthfirst)
    calibration: dict[str, Any] = {}
    tasks: list[tuple[str, str, int | None, tuple[int, int] | None, str]] = []
    for cap in caps:
        cid = capture_id(cap, a.pcaps)
        if is_done(out / a.dataset, cid):
            print("skip (done):", cid)
            continue
        n_sh = a.shards if a.shards > 1 and cap.stat().st_size >= a.shard_min_gb * 2**30 else 1
        offset = None
        if kind == "cic":  # CSV local time vs PCAP UTC: measured per capture file
            lo, hi = (int(x) for x in a.calibrate_hours.split(":"))
            smp = sample_flows(cap, max_flows=3000)
            best, counts = calibrate_offset(index, smp, [h * 3600 * US for h in range(lo, hi + 1)])
            offset = best if counts.get(best, 0) > 0 else 0
            calibration[cid] = {"best_offset_h": offset / 3600 / US, "matches": counts.get(best, 0), "sampled": len(smp)}
            print(f"  {cid}: CSV clock offset {offset / 3600 / US:+.0f} h "
                  f"({counts.get(best, 0)}/{len(smp)} sampled flows matched)")
        if n_sh == 1:
            tasks.append((str(cap), cid, offset, None, cid))
            continue
        todo = [i for i in range(n_sh) if not is_done(out / a.dataset, f"{cid}__s{i:02d}of{n_sh:02d}")]
        print(f"  {cid}: {cap.stat().st_size / 2**30:.1f} GiB -> {n_sh} shards ({n_sh - len(todo)} already done)")
        tasks += [(str(cap), f"{cid}__s{i:02d}of{n_sh:02d}", offset, (i, n_sh), cid) for i in todo]
    print(f"{len(tasks)} tasks to process (captures and capture shards)")

    ctx = mp.get_context("fork" if platform.system() != "Windows" else "spawn")
    results, errors = [], []
    t0 = time.time()
    with ctx.Pool(max(1, min(a.workers, len(tasks) or 1)), initializer=_init_worker,
                  initargs=(index, cfg.__dict__, str(out))) as pool:
        pending = {pool.apply_async(_run, (t,)): t for t in tasks}
        while pending:
            for ar in [r for r in pending if r.ready()]:
                t = pending.pop(ar)
                try:
                    r = ar.get()
                    results.append(r)
                    cs = r["capture_stats"]
                    print(f"done {t[1]}: {cs['frames']:,} packets, malformed={cs['malformed']} | flows={r['rows']['flows']:,} "
                          f"| labels matched={r['label_lookups']['matched']:,} unmatched={r['label_lookups']['unmatched']:,} "
                          f"| {r['seconds'] / 60:.1f} min")
                except Exception as e:  # noqa: BLE001 - keep going; reported in the summary
                    errors.append({"capture": t[1], "error": f"{type(e).__name__}: {e}"})
                    print("ERROR", t[1], e, file=sys.stderr)
            time.sleep(0.5)
    for table in TABLES:  # notebooks 04/05 discover tables by directory: remove dirs of dropped tables
        d = out / a.dataset / table
        if table not in keep and d.is_dir() and not any(d.iterdir()):
            d.rmdir()
    elapsed = round(time.time() - t0)
    run: dict[str, Any] = {"processed": len(results), "errors": errors, "budget_stop": None, "seconds": elapsed}
    env = {"python": sys.version.split()[0], "platform": platform.platform(), "cpu_count": os.cpu_count(),
           "workers": a.workers}
    summary = write_summary(out, cfg, [run], env, labels=info | {"calibration": calibration},
                            notebook="extract_local")
    agg = json.loads(summary.read_text())["aggregate"].get(a.dataset, {})
    tot = agg.get("matched", 0) + agg.get("unmatched", 0)
    print(f"\nfinished {len(results)} tasks, {len(errors)} errors in {elapsed / 60:.1f} min | "
          f"label match rate {agg.get('matched', 0) / tot if tot else 0:.3f} | rows {agg.get('rows')}")
    print(f"summary: {summary}\nnext: upload {out} as a Kaggle dataset (keep the folder name), then run notebook 04")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
