"""CIC-IDS2017 / CSE-CIC-IDS2018 / CIC-DDoS2019 (CICFlowMeter CSV) label joiner.

Accepted inputs: any CICFlowMeter-style CSV that keeps flow identifiers: the original
``GeneratedLabelledFlows`` / ``TrafficLabelling`` CSVs (column names with leading spaces, e.g. `` Source IP``),
the Distrinet / CNS2022 relabelled CSVs (``Src IP``, ``Dst Port``, ...; exact columns UNVERIFIED), and CSE-CIC-IDS2018
days that include IPs. Column names are matched after normalisation (lower-case, alphanumerics only).

Known timestamp problems handled here (see docs/datasets.md §1.1):

* Formats: ``d/m/Y H:M`` (minute resolution), ``d/m/Y H:M:S``, ``... AM/PM``, ISO with microseconds.
  Rows with minute/second resolution get their interval widened by the resolution.
* 12-hour clock without AM/PM (reported for afternoon CIC-IDS2017 CSVs): with ``ampm_ambiguous=True`` (default)
  such rows are indexed at both t and t+12 h; the tolerance window disambiguates.
* Timezone: CSV times are local wall-clock, PCAP timestamps are UTC epoch. The offset is NOT hard-coded (reported
  values are UNVERIFIED): pass ``offset_us`` or run :func:`nids.datasets.labels.calibrate_offset` per capture day.
* Rows whose label column says ``... - Attempted`` (or a non-negative ``Attempted Category`` column, UNVERIFIED
  semantics) keep the raw label; the taxonomy's ``attempted_policy`` decides their category.
"""

from __future__ import annotations

import csv
import io
from collections.abc import Iterable
from pathlib import Path

from nids.datasets.labels import US, IntervalLabelIndex, make_key, parse_port, parse_proto, parse_timestamp
from nids.datasets.taxonomy import Taxonomy, normalize_text

_ALIASES = {
    "srcip": ("sourceip", "srcip", "srcaddr", "ipsrc"),
    "srcport": ("sourceport", "srcport", "sport"),
    "dstip": ("destinationip", "dstip", "dstaddr", "ipdst"),
    "dstport": ("destinationport", "dstport", "dport", "dsport"),
    "proto": ("protocol", "proto"),
    "ts": ("timestamp", "flowstarttime", "stime"),
    "dur": ("flowduration",),
    "label": ("label",),
    "attempted": ("attemptedcategory",),
}
TWELVE_H = 12 * 3600 * US


def canon(col: str) -> str:
    return normalize_text(col).replace(" ", "")


def resolve_columns(header: Iterable[str]) -> dict[str, int]:
    pos = {canon(c): i for i, c in enumerate(header)}
    out: dict[str, int] = {}
    for field, names in _ALIASES.items():
        for n in names:
            if n in pos:
                out[field] = pos[n]
                break
    return out


def _open_text(path: Path) -> io.TextIOWrapper:
    # CIC-IDS2017 CSVs contain a cp1252 en-dash in "Web Attack – ..." labels: decode leniently.
    return open(path, encoding="utf-8", errors="replace", newline="")  # noqa: SIM115


def add_cic_csv(index: IntervalLabelIndex, path: str | Path, dataset: str, taxonomy: Taxonomy,
                dayfirst: bool = True, ampm_ambiguous: bool = True) -> int:
    """Add one CICFlowMeter CSV to ``index``. Returns the number of rows added."""
    path = Path(path)
    added = 0
    with _open_text(path) as fh:
        rd = csv.reader(fh)
        header = next(rd, None)
        if header is None:
            return 0
        cols = resolve_columns(header)
        missing = {"srcip", "srcport", "dstip", "dstport", "proto", "ts", "label"} - cols.keys()
        if missing:
            raise ValueError(f"{path}: missing columns {sorted(missing)} (have {header[:12]}...)")
        need = max(cols.values())
        for rowno, row in enumerate(rd):
            if len(row) <= need:
                index.stats.rows_skipped += 1
                continue
            proto = parse_proto(row[cols["proto"]])
            sp, dp = parse_port(row[cols["srcport"]]), parse_port(row[cols["dstport"]])
            pt = parse_timestamp(row[cols["ts"]], dayfirst=dayfirst)
            if proto < 0 or sp < 0 or dp < 0 or pt is None:
                index.stats.rows_skipped += 1  # also catches repeated header lines inside CIC CSVs
                continue
            try:
                key = make_key(proto, row[cols["srcip"]], sp, row[cols["dstip"]], dp)
            except ValueError:
                index.stats.rows_skipped += 1
                continue
            dur = 0
            if "dur" in cols:
                try:
                    dur = max(int(float(row[cols["dur"]])), 0)  # CICFlowMeter: microseconds (negative values exist)
                except ValueError:
                    dur = 0
            label = row[cols["label"]].strip()
            if "attempted" in cols:
                att = row[cols["attempted"]].strip()
                if att not in ("", "-1", "nan") and not Taxonomy.is_attempted(label):
                    label = f"{label} - Attempted"
            cat = taxonomy.category(dataset, label)
            start = pt.us
            end = start + dur + (pt.resolution_us - 1 if pt.resolution_us > 1 else 0)
            src = path.name
            index.add(key, start, end, label, cat, src, rowno)
            added += 1
            if ampm_ambiguous and pt.ampm_ambiguous:
                hour = (start // (3600 * US)) % 24
                shift = -TWELVE_H if hour == 12 else TWELVE_H
                index.add(key, start + shift, end + shift, label, cat, src, rowno)
    return added


def build_cic_index(paths: Iterable[str | Path], dataset: str = "cic_ids2017", taxonomy: Taxonomy | None = None,
                    tolerance_us: int = 2 * US, offset_us: int = 0, dayfirst: bool = True,
                    ampm_ambiguous: bool = True) -> IntervalLabelIndex:
    tax = taxonomy or Taxonomy.load()
    idx = IntervalLabelIndex(tolerance_us=tolerance_us, offset_us=offset_us, name=f"cic:{dataset}")
    for p in paths:
        add_cic_csv(idx, p, dataset, tax, dayfirst=dayfirst, ampm_ambiguous=ampm_ambiguous)
    return idx.finalize()
