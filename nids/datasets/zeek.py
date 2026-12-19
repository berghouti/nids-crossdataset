"""Zeek ``conn.log.labeled`` joiner (IoT-23, also usable for CTU/Stratosphere-style labelled Zeek logs).

Format: Zeek TSV with ``#fields`` header. IoT-23 quirk: the last columns (``tunnel_parents label detailed-label``)
are separated by spaces instead of tabs, in the header AND in the data, so lines are split on any whitespace
(Zeek conn.log values never contain spaces; empty values are ``-`` / ``(empty)``).

Join: Zeek connections use the same bidirectional 5-tuple, ``ts`` = first packet, ``duration`` = last - first.
ICMP: Zeek stores type/code in ``id.orig_p``/``id.resp_p``; our key uses ports 0, so they are dropped. Zeek writes
``icmp`` for ICMPv6 too; it is mapped to 58 when the addresses are IPv6.

Raw label = ``detailed-label`` when it is not ``-``, else ``label`` (``Benign`` / ``Malicious``).
"""

from __future__ import annotations

import gzip
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import TextIO

from nids.datasets.labels import US, IntervalLabelIndex, LabelMatch, key_hash, make_key, parse_port, parse_proto
from nids.datasets.taxonomy import Taxonomy

REQUIRED = ("ts", "id.orig_h", "id.orig_p", "id.resp_h", "id.resp_p", "proto", "label")


def _open(path: Path) -> TextIO:
    with open(path, "rb") as f:
        gz = f.read(2) == b"\x1f\x8b"
    if gz:
        return gzip.open(path, "rt", encoding="utf-8", errors="replace")
    return open(path, encoding="utf-8", errors="replace")  # noqa: SIM115


def iter_zeek(path: str | Path) -> Iterator[tuple[int, dict[str, str]]]:
    """Yield (row number, {field: value}) for every data line of a Zeek TSV log (optionally gzipped)."""
    fields: list[str] | None = None
    rowno = 0
    with _open(Path(path)) as fh:
        for line in fh:
            line = line.rstrip("\r\n")
            if not line:
                continue
            if line.startswith("#"):
                if line.startswith("#fields"):
                    fields = line.split()[1:]
                continue
            if fields is None:
                raise ValueError(f"{path}: data before #fields header")
            vals = line.split()
            if len(vals) < len(fields):
                vals += ["-"] * (len(fields) - len(vals))
            yield rowno, dict(zip(fields, vals, strict=False))
            rowno += 1


def raw_label(rec: dict[str, str]) -> str:
    det = rec.get("detailed-label", "-")
    if det and det not in ("-", "(empty)"):
        return det
    return rec.get("label", "-")


class ZeekLabelIndex:
    """Interval index over conn.log.labeled rows plus an optional uid map."""

    def __init__(self, interval: IntervalLabelIndex, uids: dict[str, LabelMatch] | None) -> None:
        self.interval = interval
        self.uids = uids

    def lookup(self, flow_key: tuple[object, ...], first_ts_us: int) -> LabelMatch | None:
        return self.interval.lookup(flow_key, first_ts_us)

    def lookup_uid(self, uid: str) -> LabelMatch | None:
        if self.uids is None:
            raise RuntimeError("index built with keep_uids=False")
        return self.uids.get(uid)


def build_zeek_index(paths: Iterable[str | Path], dataset: str = "iot_23", taxonomy: Taxonomy | None = None,
                     tolerance_us: int = 1 * US, offset_us: int = 0, keep_uids: bool = False,
                     shard: tuple[int, int] | None = None) -> ZeekLabelIndex:
    """``shard=(i, n)``: index only rows whose flow key hash is i mod n (same partition as process_capture), so a
    sharded worker holds 1/n of a huge scenario's labels."""
    tax = taxonomy or Taxonomy.load()
    idx = IntervalLabelIndex(tolerance_us, offset_us, name=f"zeek:{dataset}")
    uids: dict[str, LabelMatch] | None = {} if keep_uids else None
    for p in paths:
        p = Path(p)
        for rowno, rec in iter_zeek(p):
            if any(f not in rec for f in REQUIRED):
                raise ValueError(f"{p}: missing Zeek fields {[f for f in REQUIRED if f not in rec]}")
            proto = parse_proto(rec["proto"])
            orig, resp = rec["id.orig_h"], rec["id.resp_h"]
            if proto == 1 and ":" in orig:
                proto = 58
            sp, dp = parse_port(rec["id.orig_p"]), parse_port(rec["id.resp_p"])
            try:
                ts = int(round(float(rec["ts"]) * US))
                dur_s = rec.get("duration", "-")
                dur = int(round(float(dur_s) * US)) if dur_s not in ("-", "") else 0
                key = make_key(proto, orig, max(sp, 0), resp, max(dp, 0))
            except ValueError:
                idx.stats.rows_skipped += 1
                continue
            if proto < 0 or (proto in (6, 17) and (sp < 0 or dp < 0)):
                idx.stats.rows_skipped += 1
                continue
            if shard is not None and key_hash(key) % shard[1] != shard[0]:
                continue
            label = raw_label(rec)
            cat = tax.category(dataset, label)
            idx.add(key, ts, ts + dur, label, cat, p.name, rowno)
            if uids is not None and "uid" in rec:
                uids[rec["uid"]] = LabelMatch(label, cat, f"{p.name}:{rowno}")
    return ZeekLabelIndex(idx.finalize(), uids)
