"""CSE-CIC-IDS2018 labels from the official attack schedule (configs/labels/cse_cic_ids2018_schedule.yaml).

Rules, applied to every flow (key = endpoints, time = flow start ``first_ts_us``, UTC):

1. **attack**: one endpoint is an attacker and the other a victim of a schedule row, and the flow starts inside that
   row's window (+/- ``margin_s``). Label = the row's ``label`` (official CSV wording, mapped by the taxonomy).
2. **unknown** (excluded from training, never assumed benign):
   * any other flow touching an attacker address on a capture date that has attacks from that address (attacker
     traffic outside the documented window: setup, retries, clock skew);
   * during infiltration windows, flows between the infiltrated host and other internal hosts (second-stage
     Nmap/port scans from the compromised machine: real attack activity, but the page gives no per-target list).
3. **benign**: everything else.

The schedule's times are the testbed's local clock with no stated timezone. ``calibrate_offset`` MEASURES the offset
(utc = local + offset) as the shift that places the most attacker<->victim flows inside their windows.
"""

from __future__ import annotations

import datetime as dt
import ipaddress
import json
import re
import shutil
import time
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import numpy.typing as npt
import yaml

from nids.datasets.labels import LabelMatch
from nids.datasets.taxonomy import Taxonomy

DATASET = "cse_cic_ids2018"
US = 1_000_000
INTERNAL = ipaddress.ip_network("172.31.0.0/16")
DEFAULT_SCHEDULE = Path(__file__).resolve().parents[2] / "configs" / "labels" / "cse_cic_ids2018_schedule.yaml"
BENIGN_RAW = "Benign"


def _norm(addr: str) -> str:
    return str(ipaddress.ip_address(str(addr).strip()))


@dataclass(frozen=True)
class Attack:
    index: int
    date: dt.date
    start_local_us: int  # local wall clock expressed as if it were UTC
    end_local_us: int
    label: str
    category: str
    attackers: frozenset[str]
    victims: frozenset[str]
    infiltrated: frozenset[str]


def _local_us(day: dt.date, hhmm: str) -> int:
    h, m = (int(x) for x in str(hhmm).split(":"))
    t = dt.datetime(day.year, day.month, day.day, h, m, tzinfo=dt.UTC)
    return int(t.timestamp()) * US


def load_schedule(path: Path | None = None, taxonomy: Taxonomy | None = None) -> list[Attack]:
    raw = yaml.safe_load((path or DEFAULT_SCHEDULE).read_text())
    tax = taxonomy or Taxonomy.load()
    out: list[Attack] = []
    for i, a in enumerate(raw["attacks"]):
        day = a["date"] if isinstance(a["date"], dt.date) else dt.date.fromisoformat(str(a["date"]))
        start, end = _local_us(day, a["start"]), _local_us(day, a["end"])
        if end <= start:
            raise ValueError(f"schedule row {i}: end before start")
        cat = tax.category(DATASET, str(a["label"]))
        if cat in ("unknown", "benign"):
            raise ValueError(f"schedule row {i}: label {a['label']!r} maps to {cat!r} (fix taxonomy.yaml)")
        out.append(Attack(i, day, start, end, str(a["label"]), cat, frozenset(_norm(x) for x in a["attackers"]),
                          frozenset(_norm(x) for x in a["victims"]), frozenset(_norm(x) for x in a.get("infiltrated", []))))
    return out


@dataclass
class ScheduleLabeller:
    """LabelIndex for CSE-CIC-IDS2018 (see module docstring). ``offset_us``: utc = local + offset."""

    attacks: Sequence[Attack]
    offset_us: int = 0
    margin_s: int = 120
    name: str = "schedule"
    _by_date: dict[dt.date, list[Attack]] = field(default_factory=dict, init=False, repr=False)

    def __post_init__(self) -> None:
        for a in self.attacks:
            self._by_date.setdefault(a.date, []).append(a)

    # ---- scalar (LabelIndex protocol; used by notebook 03 / process_capture) ---------------------------------
    def lookup(self, flow_key: tuple[object, ...], first_ts_us: int) -> LabelMatch | None:
        _, a, b = flow_key
        x, y = str(a[0]), str(b[0])  # type: ignore[index]
        local = first_ts_us - self.offset_us
        day = dt.datetime.fromtimestamp(local / US, dt.UTC).date()
        ambiguous = False
        m = self.margin_s * US
        for at in self._by_date.get(day, ()):
            if at.start_local_us - m <= local <= at.end_local_us + m and (
                    (x in at.attackers and y in at.victims) or (y in at.attackers and x in at.victims)):
                return LabelMatch(at.label, at.category, f"{self.name}:{at.index}")
            if x in at.attackers or y in at.attackers:
                ambiguous = True
            elif at.infiltrated and at.start_local_us - m <= local <= at.end_local_us + m and (
                    (x in at.infiltrated and _internal(y)) or (y in at.infiltrated and _internal(x))):
                ambiguous = True
        if ambiguous:
            return None
        return LabelMatch(BENIGN_RAW, "benign", f"{self.name}:default")

    # ---- vectorised (relabelling extracted tables) -----------------------------------------------------------
    def label_arrays(self, init: npt.ArrayLike, resp: npt.ArrayLike, first_ts_us: npt.ArrayLike
                     ) -> tuple[npt.NDArray[np.object_], npt.NDArray[np.object_], npt.NDArray[np.object_], npt.NDArray[np.bool_]]:
        """Returns (label_raw, category, label_source, matched) arrays; unknown rows have None / 'unknown' / False."""
        x = np.asarray(init).astype(str)
        y = np.asarray(resp).astype(str)
        local = np.asarray(first_ts_us, dtype=np.int64) - self.offset_us
        day_idx = (local // (86_400 * US)).astype(np.int64)
        n = len(x)
        raw = np.full(n, BENIGN_RAW, dtype=object)
        cat = np.full(n, "benign", dtype=object)
        src = np.full(n, f"{self.name}:default", dtype=object)
        done = np.zeros(n, dtype=bool)  # attack-labelled
        amb = np.zeros(n, dtype=bool)
        x_int, y_int = _internal_arr(x), _internal_arr(y)
        m = self.margin_s * US
        for at in self.attacks:
            on_day = day_idx == (dt.datetime(at.date.year, at.date.month, at.date.day, tzinfo=dt.UTC).timestamp() // 86_400)
            if not on_day.any():
                continue
            xa, ya = np.isin(x, list(at.attackers)), np.isin(y, list(at.attackers))
            xv, yv = np.isin(x, list(at.victims)), np.isin(y, list(at.victims))
            inwin = on_day & (local >= at.start_local_us - m) & (local <= at.end_local_us + m)
            hit = inwin & ((xa & yv) | (ya & xv)) & ~done
            raw[hit], cat[hit], src[hit] = at.label, at.category, f"{self.name}:{at.index}"
            done |= hit
            amb |= on_day & (xa | ya)
            if at.infiltrated:
                xi, yi = np.isin(x, list(at.infiltrated)), np.isin(y, list(at.infiltrated))
                amb |= inwin & ((xi & y_int) | (yi & x_int))
        unk = amb & ~done
        raw[unk], cat[unk], src[unk] = None, "unknown", None
        return raw, cat, src, ~unk


def _internal(addr: str) -> bool:
    try:
        return ipaddress.ip_address(addr) in INTERNAL
    except ValueError:
        return False


def _internal_arr(a: npt.NDArray[np.str_]) -> npt.NDArray[np.bool_]:
    return np.char.startswith(a, "172.31.")


def calibrate_offset(labeller: ScheduleLabeller, flows: Iterable[tuple[npt.ArrayLike, npt.ArrayLike, npt.ArrayLike]],
                     candidates_h: Sequence[float] = tuple(range(-14, 15))) -> tuple[int, dict[float, int]]:
    """Choose utc = local + offset maximising attacker<->victim flows inside their windows.

    ``flows`` yields (init_addr, resp_addr, first_ts_us) array batches; only flows touching an attacker address are
    kept, so a sample of the extracted ``flows`` tables suffices. Ties -> smallest |offset|."""
    attackers = sorted({h for a in labeller.attacks for h in a.attackers})
    xs, ys, ts = [], [], []
    for x, y, t in flows:
        x, y, t = np.asarray(x).astype(str), np.asarray(y).astype(str), np.asarray(t, dtype=np.int64)
        keep = np.isin(x, attackers) | np.isin(y, attackers)
        xs.append(x[keep])
        ys.append(y[keep])
        ts.append(t[keep])
    if not xs or not sum(len(v) for v in xs):
        return 0, {}
    x, y, t = np.concatenate(xs), np.concatenate(ys), np.concatenate(ts)
    saved = labeller.offset_us
    counts: dict[float, int] = {}
    for h in candidates_h:
        labeller.offset_us = int(h * 3600 * US)
        raw, cat, _, _ = labeller.label_arrays(x, y, t)
        counts[h] = int(np.sum((cat != "benign") & (cat != "unknown")))
    labeller.offset_us = saved
    best = max(counts, key=lambda h: (counts[h], -abs(h)))
    return int(best * 3600 * US), counts


# ------------------------------------------------------------------------------------------- relabel tables
LABEL_COLS = ("label_raw", "label", "label_source", "label_matched")


def retry_io(fn: Callable[..., Any], tries: int = 6, base_s: float = 2.0, what: str = "") -> Any:
    """Retry an I/O call on OSError with exponential back-off. Google Drive's Colab mount intermittently fails
    stat()/read on large directories ("error stat()ing file"); a short wait usually clears it."""
    for i in range(tries):
        try:
            return fn()
        except OSError as e:
            if i == tries - 1:
                raise
            wait = base_s * 2**i
            print(f"  I/O error ({e}) {what} - retrying in {wait:.0f}s")
            time.sleep(wait)
    raise AssertionError("unreachable")


def _label_status(labeller: ScheduleLabeller) -> dict[str, Any]:
    return {"source": "cse_cic_ids2018_schedule.yaml", "offset_hours": labeller.offset_us / 3600 / US,
            "margin_s": labeller.margin_s}


def relabel_dataset(dataset_dir: Path, labeller: ScheduleLabeller, tables: Iterable[str] | None = None,
                    local_tmp: Path | None = None, log: Callable[[str], None] = print) -> dict[str, Any]:
    """Rewrite the label columns of every parquet file under ``dataset_dir`` (notebook-03 layout) in place (atomic
    per file), and update the per-capture ``_done`` markers. Returns counts per table and label.

    Resumable: files already labelled with the same schedule/offset/margin are not rewritten (their labels are only
    counted). ``local_tmp``: copy each file to this local directory, process it there and copy it back (one
    sequential read + write per file; much more reliable than random access on a Google Drive mount). All Drive I/O
    is retried."""
    import pyarrow as pa
    import pyarrow.parquet as pq

    status = _label_status(labeller)
    status_b = json.dumps(status).encode()
    report: dict[str, Any] = {"offset_hours": status["offset_hours"], "margin_s": labeller.margin_s,
                              "tables": {}, "files": 0, "already_labelled": 0}
    per_capture: dict[str, dict[str, dict[str, int]]] = {}
    tdirs = [p for p in sorted(retry_io(lambda: list(dataset_dir.iterdir()), what="listing"))
             if p.is_dir() and p.name != "_done" and (tables is None or p.name in set(tables))]
    if local_tmp is not None:
        local_tmp.mkdir(parents=True, exist_ok=True)
    for tdir in tdirs:
        tc = report["tables"].setdefault(tdir.name, {})
        files = sorted(retry_io(lambda d=tdir: list(d.glob("*.parquet")), what=f"listing {tdir.name}"))
        log(f"{tdir.name}: {len(files)} files")
        for n_done, f in enumerate(files, 1):
            src_path = f
            if local_tmp is not None:
                src_path = local_tmp / f.name
                retry_io(lambda f=f, d=src_path: shutil.copyfile(f, d), what=f"copying {f.name}")
            meta = retry_io(lambda p=src_path: pq.read_schema(p).metadata or {}, what=f"reading {f.name}")
            if meta.get(b"label_status") == status_b:  # resumable: already labelled identically
                cat = np.asarray(retry_io(lambda p=src_path: pq.read_table(p, columns=["label"]).column(0)
                                          .to_numpy(zero_copy_only=False), what=f.name)).astype(str)
                report["already_labelled"] += 1
            else:
                pf = retry_io(lambda p=src_path: pq.ParquetFile(p), what=f.name)
                tbl = retry_io(pf.read, what=f.name)
                raw, cat, src, matched = labeller.label_arrays(tbl.column("id_init_addr").to_numpy(zero_copy_only=False),
                                                               tbl.column("id_resp_addr").to_numpy(zero_copy_only=False),
                                                               tbl.column("first_ts_us").to_numpy())
                new = {"label_raw": pa.array(raw.tolist(), pa.string()), "label": pa.array(cat.tolist(), pa.string()),
                       "label_source": pa.array(src.tolist(), pa.string()),
                       "label_matched": pa.array(matched, pa.bool_())}
                for c in LABEL_COLS:
                    i = tbl.schema.get_field_index(c)
                    tbl = tbl.set_column(i, tbl.schema.field(c), new[c])
                tbl = tbl.replace_schema_metadata({**(tbl.schema.metadata or {}), b"label_status": status_b})
                rg = pf.metadata.row_group(0).num_rows if pf.metadata.num_row_groups else None
                out_local = src_path.with_suffix(".parquet.part")
                if local_tmp is not None:
                    pq.write_table(tbl, out_local, compression="zstd", row_group_size=rg)
                    retry_io(lambda o=out_local, f=f: shutil.copyfile(o, f.with_suffix(".parquet.part")),
                             what=f"writing {f.name}")
                    out_local.unlink(missing_ok=True)
                else:
                    retry_io(lambda f=f, t=tbl, rg=rg: pq.write_table(t, f.with_suffix(".parquet.part"), compression="zstd",
                                                               row_group_size=rg), what=f"writing {f.name}")
                retry_io(lambda f=f: f.with_suffix(".parquet.part").replace(f), what=f"replacing {f.name}")
                report["files"] += 1
                cat = cat.astype(str)
            if local_tmp is not None:
                src_path.unlink(missing_ok=True)
            vals, cnts = np.unique(cat, return_counts=True)
            pcap = per_capture.setdefault(f.stem, {})
            for v, c in zip(vals, cnts, strict=True):
                tc[str(v)] = tc.get(str(v), 0) + int(c)
                pcap.setdefault(tdir.name, {})[str(v)] = int(c)
            if n_done % 200 == 0:
                log(f"  {tdir.name}: {n_done}/{len(files)}")
    for marker in sorted(retry_io(lambda: list((dataset_dir / "_done").glob("*.json")), what="listing _done")):
        counts = per_capture.get(marker.stem)
        if counts is None:
            continue
        m = json.loads(retry_io(marker.read_text, what=marker.name))
        m["label_counts"] = counts
        flows = counts.get("flows") or next(iter(counts.values()))
        m["label_lookups"] = {"matched": int(sum(v for k, v in flows.items() if k != "unknown")),
                              "unmatched": int(flows.get("unknown", 0))}
        m["labels"] = status
        tmp = marker.with_suffix(".json.part")
        retry_io(lambda t=tmp, m=m: t.write_text(json.dumps(m, indent=1, default=str)), what=marker.name)
        retry_io(lambda t=tmp, mk=marker: t.replace(mk), what=marker.name)
    return report


def calibration_files(dataset_dir: Path, labeller: ScheduleLabeller, max_files: int = 300) -> list[Path]:
    """``flows`` files that can contain attacker<->victim traffic: captures named after a victim's internal address
    (CSE-2018 capture files carry the host IP, e.g. 'UCAP172.31.69.25-part1.pcap'). Falls back to an even sample."""
    files = sorted(retry_io(lambda: list((dataset_dir / "flows").glob("*.parquet")), what="listing flows"))
    victims = sorted({v for a in labeller.attacks for v in a.victims if v.startswith("172.31.")}, key=len, reverse=True)
    pat = [re.compile(re.escape(v) + r"(?!\d)") for v in victims]  # 172.31.69.2 must not match 172.31.69.25
    hits = [f for f in files if any(p.search(f.name) for p in pat)]
    if hits:
        return hits[:max_files]
    step = max(1, len(files) // max_files)
    return files[::step][:max_files]


def iter_flow_batches(dataset_dir: Path, max_files: int | None = None,
                      files: Sequence[Path] | None = None) -> Iterable[tuple[Any, Any, Any]]:
    """(init, resp, first_ts_us) arrays from the extracted ``flows`` table, for calibrate_offset (Drive I/O retried)."""
    import pyarrow.parquet as pq

    chosen = list(files) if files is not None else sorted((dataset_dir / "flows").glob("*.parquet"))[: max_files or None]
    for f in chosen:
        t = retry_io(lambda f=f: pq.read_table(f, columns=["id_init_addr", "id_resp_addr", "first_ts_us"]),
                     what=f"reading {f.name}")
        yield (t.column(0).to_numpy(zero_copy_only=False), t.column(1).to_numpy(zero_copy_only=False),
               t.column(2).to_numpy())


def summarize_offsets(counts: Mapping[float, int]) -> str:
    best = max(counts.values()) if counts else 0
    return " ".join(f"{h:+g}h:{c}" + ("*" if c == best and best else "") for h, c in sorted(counts.items()))
