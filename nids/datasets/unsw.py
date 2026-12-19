"""UNSW-NB15 label joiner.

Two sources:

* ``UNSW-NB15_GT.csv`` — IXIA ground truth of attacks: start/last time (epoch s), protocol name, 5-tuple, attack
  category. Header names are matched after normalisation; the exact header is UNVERIFIED, accepted aliases:
  ``Start time|stime``, ``Last time|ltime``, ``Attack category|attack_cat``, ``Protocol|proto``,
  ``Source IP|srcip``, ``Source Port|sport``, ``Destination IP|dstip``, ``Destination Port|dsport``.
* ``UNSW-NB15_1..4.csv`` — Argus/Bro flow records (49 columns, NO header): used only to confirm *benign* traffic
  (label 0). Traffic in neither source stays unmatched (``unknown``).

Ports may be hexadecimal strings (``0x000b``) or ``-``; protocols are names (``tcp``, ``udp``, ``icmp``...).
Times have 1 s resolution, so intervals are [start, last + 1 s).
"""

from __future__ import annotations

import csv
from collections.abc import Iterable
from pathlib import Path

from nids.datasets.cic import _open_text, canon
from nids.datasets.labels import US, ChainIndex, IntervalLabelIndex, make_key, parse_port, parse_proto
from nids.datasets.taxonomy import Taxonomy

DATASET = "unsw_nb15"
_GT_ALIASES = {
    "start": ("starttime", "stime"),
    "end": ("lasttime", "ltime"),
    "cat": ("attackcategory", "attackcat"),
    "proto": ("protocol", "proto"),
    "srcip": ("sourceip", "srcip"),
    "srcport": ("sourceport", "sport"),
    "dstip": ("destinationip", "dstip"),
    "dstport": ("destinationport", "dsport", "dport"),
}
# Column positions of the header-less UNSW-NB15_1..4.csv files (UNSW-NB15_features.csv order).
ARGUS_COLS = {"srcip": 0, "srcport": 1, "dstip": 2, "dstport": 3, "proto": 4, "start": 28, "end": 29, "cat": 47,
              "label": 48}


def _epoch_us(v: str) -> int | None:
    try:
        return int(float(v) * US)
    except ValueError:
        return None


def _add_row(idx: IntervalLabelIndex, row: list[str], cols: dict[str, int], label: str, tax: Taxonomy, src: str,
             rowno: int) -> bool:
    proto = parse_proto(row[cols["proto"]])
    sp, dp = parse_port(row[cols["srcport"]]), parse_port(row[cols["dstport"]])
    start, end = _epoch_us(row[cols["start"]]), _epoch_us(row[cols["end"]])
    if proto < 0 or start is None or end is None:
        return False
    if proto in (6, 17) and (sp < 0 or dp < 0):
        return False
    try:
        key = make_key(proto, row[cols["srcip"]], max(sp, 0), row[cols["dstip"]], max(dp, 0))
    except ValueError:
        return False
    idx.add(key, start, end + US - 1, label, tax.category(DATASET, label), src, rowno)
    return True


def build_unsw_gt_index(paths: Iterable[str | Path], taxonomy: Taxonomy | None = None, tolerance_us: int = 2 * US,
                        offset_us: int = 0) -> IntervalLabelIndex:
    tax = taxonomy or Taxonomy.load()
    idx = IntervalLabelIndex(tolerance_us, offset_us, name="unsw_nb15:gt")
    for p in paths:
        p = Path(p)
        with _open_text(p) as fh:
            rd = csv.reader(fh)
            header = next(rd, None)
            if header is None:
                continue
            pos = {canon(c): i for i, c in enumerate(header)}
            cols: dict[str, int] = {}
            for f, names in _GT_ALIASES.items():
                for n in names:
                    if n in pos:
                        cols[f] = pos[n]
                        break
            missing = set(_GT_ALIASES) - cols.keys()
            if missing:
                raise ValueError(f"{p}: missing GT columns {sorted(missing)}")
            need = max(cols.values())
            for rowno, row in enumerate(rd):
                ok = len(row) > need and _add_row(idx, row, cols, row[cols["cat"]].strip() or "Unknown attack", tax,
                                                  p.name, rowno)
                if not ok:
                    idx.stats.rows_skipped += 1
    return idx.finalize()


def build_unsw_argus_index(paths: Iterable[str | Path], taxonomy: Taxonomy | None = None, tolerance_us: int = 2 * US,
                           offset_us: int = 0) -> IntervalLabelIndex:
    tax = taxonomy or Taxonomy.load()
    idx = IntervalLabelIndex(tolerance_us, offset_us, name="unsw_nb15:argus")
    for p in paths:
        p = Path(p)
        with _open_text(p) as fh:
            for rowno, row in enumerate(csv.reader(fh)):
                if len(row) <= ARGUS_COLS["label"]:
                    idx.stats.rows_skipped += 1
                    continue
                if rowno == 0 and row[0].strip().lower() == "srcip":  # tolerate a header line
                    continue
                lab = row[ARGUS_COLS["label"]].strip()
                label = "normal" if lab == "0" else (row[ARGUS_COLS["cat"]].strip() or "Unknown attack")
                if not _add_row(idx, row, ARGUS_COLS, label, tax, p.name, rowno):
                    idx.stats.rows_skipped += 1
    return idx.finalize()


def build_unsw_index(gt_paths: Iterable[str | Path], argus_paths: Iterable[str | Path] = (),
                     taxonomy: Taxonomy | None = None, tolerance_us: int = 2 * US, offset_us: int = 0) -> ChainIndex:
    """GT first (attacks), then Argus records (benign confirmation / attacks missing from GT)."""
    tax = taxonomy or Taxonomy.load()
    parts = [build_unsw_gt_index(gt_paths, tax, tolerance_us, offset_us)]
    argus = list(argus_paths)
    if argus:
        parts.append(build_unsw_argus_index(argus, tax, tolerance_us, offset_us))
    return ChainIndex(parts)
