"""Re-label already-extracted CIC-IDS2017 feature tables with another label source (no PCAP re-extraction).

Typical use: replace the ORIGINAL CIC-IDS2017 labels with the corrected labels of Engelen et al. (2021,
"Troubleshooting an Intrusion Detection Dataset: the CICIDS2017 Case Study"). Only the label columns
(``label_raw``, ``label``, ``label_source``, ``label_matched``) change; features, ``flow_uid`` and row order are
kept, so the fixed population and all splits stay comparable.

The input dataset directory is NEVER modified: a complete copy (tables + ``_done`` markers with new label counts)
is written to ``--out``. Point ``xdataset prepare --features`` at the parent of ``--out``.

    python -m nids.datasets.cic_relabel \\
        --features D:/cic2017/IDS_Datasets/CICIDS2017/nids/features/cic_ids2017 \\
        --labels   D:/cic2017/corrected_labels \\
        --out      D:/cic2017/features_corrected/cic_ids2017

The CSV clock offset (CSV wall-clock vs PCAP UTC) is measured per capture on its ``flows`` table, exactly as at
extraction. Labels that the corrected CSVs mark as attempted (``... - Attempted`` or a non-negative
``Attempted Category``) follow the taxonomy's ``attempted_policy`` (default: unknown, i.e. excluded).
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import time
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

from nids.datasets.cic import build_cic_index
from nids.datasets.labels import US, IntervalLabelIndex, LabelMatch, calibrate_offset, make_key
from nids.datasets.taxonomy import Taxonomy

REPO = Path(__file__).resolve().parents[2]
DEFAULT_TABLES = ("early_w1", "early_w5", "early_w10", "flows")
KEY_COLS = ["id_proto", "id_init_addr", "id_init_port", "id_resp_addr", "id_resp_port", "first_ts_us"]
LABEL_COLS = ("label_raw", "label", "label_source", "label_matched")


def _keys(tbl: Any) -> list[tuple[tuple[object, ...], int]]:
    c = {k: tbl.column(k).to_pylist() for k in KEY_COLS}
    return [(make_key(int(p), str(a), int(ap), str(b), int(bp)), int(t))
            for p, a, ap, b, bp, t in zip(c["id_proto"], c["id_init_addr"], c["id_init_port"], c["id_resp_addr"],
                                         c["id_resp_port"], c["first_ts_us"], strict=True)]


def calibrate_capture(index: IntervalLabelIndex, flows_file: Path, hours: range,
                      n_sample: int = 3000) -> tuple[int, int, int]:
    """Best CSV clock offset for one capture, from up to ``n_sample`` flows spread over its ``flows`` table."""
    import pyarrow.parquet as pq

    tbl = pq.read_table(flows_file, columns=KEY_COLS)
    step = max(1, tbl.num_rows // n_sample)
    smp = _keys(tbl.take(list(range(0, tbl.num_rows, step))[:n_sample]))
    best, counts = calibrate_offset(index, smp, [h * 3600 * US for h in hours])
    return best, counts.get(best, 0), len(smp)


def relabel_file(src: Path, dst: Path, index: IntervalLabelIndex,
                 cache: dict[tuple[tuple[object, ...], int], LabelMatch | None]) -> dict[str, int]:
    """Write ``src`` to ``dst`` with new label columns; returns per-category row counts."""
    import pyarrow as pa
    import pyarrow.parquet as pq

    pf = pq.ParquetFile(src)
    tbl = pf.read()
    raw: list[str | None] = []
    cat: list[str] = []
    srcrow: list[str | None] = []
    matched: list[bool] = []
    for ck in _keys(tbl):
        if ck in cache:
            m = cache[ck]
        else:
            m = cache[ck] = index.lookup(*ck)
        raw.append(m.label if m else None)
        cat.append(m.attack_category if m else "unknown")
        srcrow.append(m.source_row if m else None)
        matched.append(m is not None)
    new = {"label_raw": pa.array(raw, pa.string()), "label": pa.array(cat, pa.string()),
           "label_source": pa.array(srcrow, pa.string()), "label_matched": pa.array(matched, pa.bool_())}
    for c in LABEL_COLS:
        i = tbl.schema.get_field_index(c)
        tbl = tbl.set_column(i, tbl.schema.field(c), new[c])
    meta = {**(tbl.schema.metadata or {}), b"label_offset_us": str(index.offset_us).encode(),
            b"label_status": b"cic_relabel"}
    tbl = tbl.replace_schema_metadata(meta)
    rg = pf.metadata.row_group(0).num_rows if pf.metadata.num_row_groups else None
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_suffix(".parquet.part")
    pq.write_table(tbl, tmp, compression="zstd", row_group_size=rg)
    tmp.replace(dst)
    out: dict[str, int] = {}
    for c in cat:
        out[c] = out.get(c, 0) + 1
    return out


def relabel(features: Path, labels: Path, out: Path, tables: Sequence[str] = DEFAULT_TABLES,
            dataset: str = "cic_ids2017", dayfirst: bool = True, tolerance_s: float = 2.0,
            hours: range = range(-6, 7), log: Callable[[str], None] = print) -> dict[str, Any]:
    if out.resolve() == features.resolve():
        raise SystemExit("--out must differ from --features (the original tables are never overwritten)")
    for t in tables:
        if not (features / t).is_dir():
            raise SystemExit(f"table {t} not found under {features}")
    if not (features / "flows").is_dir():
        raise SystemExit(f"'flows' table (needed for clock calibration) not found under {features}")
    tax = Taxonomy.load(REPO / "configs" / "labels" / "taxonomy.yaml")
    csvs = sorted(labels.rglob("*.csv")) if labels.is_dir() else [labels]
    if not csvs:
        raise SystemExit(f"no CSV files under {labels}")
    log(f"labels: {len(csvs)} CSV files -> building index ...")
    t0 = time.time()
    index = build_cic_index(csvs, dataset, tax, tolerance_us=int(tolerance_s * US), dayfirst=dayfirst)
    log(f"  {len(index):,} label rows indexed in {time.time() - t0:.0f}s")
    captures = sorted(p.stem for p in (features / "flows").glob("*.parquet"))
    report: dict[str, Any] = {"labels": [str(c) for c in csvs], "captures": {}, "tables": {},
                              "attempted_policy": tax.attempted_policy}
    per_capture: dict[str, dict[str, dict[str, int]]] = {}
    for cid in captures:
        best, hits, n = calibrate_capture(index, features / "flows" / f"{cid}.parquet", hours)
        index.offset_us = best
        log(f"{cid}: CSV clock offset {best / 3600 / US:+.0f} h ({hits}/{n} sampled flows matched)")
        report["captures"][cid] = {"offset_h": best / 3600 / US, "matched_sample": hits, "sampled": n}
        cache: dict[tuple[tuple[object, ...], int], LabelMatch | None] = {}
        for t in tables:
            src = features / t / f"{cid}.parquet"
            if not src.exists():
                log(f"  {t}: missing for this capture - skipped")
                continue
            t1 = time.time()
            counts = relabel_file(src, out / t / f"{cid}.parquet", index, cache)
            per_capture.setdefault(cid, {})[t] = counts
            tc = report["tables"].setdefault(t, {})
            for k, v in counts.items():
                tc[k] = tc.get(k, 0) + v
            log(f"  {t}: {sum(counts.values()):,} rows in {time.time() - t1:.0f}s {dict(sorted(counts.items()))}")
    (out / "_done").mkdir(parents=True, exist_ok=True)
    for marker in sorted((features / "_done").glob("*.json")):
        m = json.loads(marker.read_text())
        cap_counts = per_capture.get(marker.stem)
        if cap_counts is None:
            continue
        m["label_counts"] = cap_counts
        flows = cap_counts.get("flows") or next(iter(cap_counts.values()))
        m["label_lookups"] = {"matched": int(sum(v for k, v in flows.items() if k != "unknown")),
                              "unmatched": int(flows.get("unknown", 0))}
        m["labels"] = {"kind": "cic_relabel", "files": [c.name for c in csvs],
                       "offset_h": report["captures"][marker.stem]["offset_h"]}
        (out / "_done" / marker.name).write_text(json.dumps(m, indent=1, default=str))
    for extra in ("extraction_summary.json",):
        if (features / extra).exists():
            shutil.copyfile(features / extra, out / extra)
    (out / "relabel_report.json").write_text(json.dumps(report, indent=1))
    log(f"done -> {out} (report: relabel_report.json)")
    return report


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m nids.datasets.cic_relabel", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--features", type=Path, required=True, help="extracted dataset dir (contains flows/, _done/)")
    ap.add_argument("--labels", type=Path, required=True, help="corrected label CSV file or directory")
    ap.add_argument("--out", type=Path, required=True, help="NEW dataset dir to write (must differ from --features)")
    ap.add_argument("--tables", default=",".join(DEFAULT_TABLES))
    ap.add_argument("--dataset", default="cic_ids2017", help="taxonomy section")
    ap.add_argument("--monthfirst", action="store_true", help="CSV dates are m/d/Y (default d/m/Y)")
    ap.add_argument("--tolerance-s", type=float, default=2.0)
    ap.add_argument("--calibrate-hours", default="-6:6", help="candidate CSV clock offsets in hours, a:b")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(line_buffering=True)  # type: ignore[union-attr]
    lo, hi = (int(x) for x in a.calibrate_hours.split(":"))
    relabel(a.features, a.labels, a.out, [t for t in a.tables.split(",") if t], a.dataset, not a.monthfirst,
            a.tolerance_s, range(lo, hi + 1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
