"""Generic label-join machinery shared by all dataset-specific joiners.

A *label index* answers: "which ground-truth row describes the flow with this bidirectional key whose
first packet was seen at ``first_ts_us``?" All joiners implement :class:`LabelIndex`::

    lookup(flow_key, first_ts_us) -> LabelMatch(label, attack_category, source_row) | None

``flow_key`` is ``nids.features.early.flow_key`` output: ``(proto, (addrA, portA), (addrB, portB))`` with the two
endpoints sorted, so CSV rows written in either direction match (direction swap is handled by construction).
``None`` means "no ground truth": the caller must label the flow ``unknown`` and exclude it, never assume benign.

:class:`IntervalLabelIndex` stores rows as numpy arrays sorted by (key hash, start): ~40 bytes/row, so millions of
CSV rows fit in a Kaggle session. A row matches when ``start - tol <= t <= end + tol`` with
``t = first_ts_us - offset_us``; among matches the row whose start is closest to ``t`` wins (rows that actually
contain ``t`` are preferred over rows only inside the tolerance).
"""

from __future__ import annotations

import calendar
import hashlib
import re
from array import array
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from typing import NamedTuple, Protocol

import numpy as np
import numpy.typing as npt

from nids.features.pcap import normalize_ip

US = 1_000_000

PROTO_NUMBERS = {
    "hopopt": 0, "icmp": 1, "igmp": 2, "ipv4": 4, "tcp": 6, "egp": 8, "udp": 17, "ipv6": 41, "gre": 47, "esp": 50,
    "ah": 51, "icmp6": 58, "icmpv6": 58, "ipv6-icmp": 58, "ipv6 icmp": 58, "ospf": 89, "ospfigp": 89, "pim": 103,
    "sctp": 132, "udplite": 136,
}


class LabelMatch(NamedTuple):
    label: str  # raw label string as in the source
    attack_category: str  # unified taxonomy category
    source_row: str  # "<source file>:<row number>" (row 0 = first data row)


class LabelIndex(Protocol):
    def lookup(self, flow_key: tuple[object, ...], first_ts_us: int) -> LabelMatch | None: ...


def parse_proto(v: object) -> int:
    """Protocol number from an int / numeric string / name ('tcp', 'udp', ...). -1 if unknown."""
    s = str(v).strip().lower()
    if not s or s == "-":
        return -1
    if s.isdigit():
        return int(s)
    return PROTO_NUMBERS.get(s, -1)


def parse_port(v: object) -> int:
    """Port from int / decimal / hex ('0x000b', UNSW) strings. -1 if missing ('-', '', nan)."""
    s = str(v).strip().lower()
    if not s or s in ("-", "nan", "none"):
        return -1
    try:
        n = int(float(s)) if "." in s else int(s, 0)
    except ValueError:
        return -1
    return n if 0 <= n <= 0xFFFF else -1


def make_key(proto: int, a_ip: str, a_port: int, b_ip: str, b_port: int) -> tuple[object, ...]:
    """Same normalisation as ``early.flow_key``; ICMP/ICMPv6/other non-TCP/UDP keys use ports 0."""
    if proto not in (6, 17):
        a_port = b_port = 0
    a = (normalize_ip(a_ip), a_port)
    b = (normalize_ip(b_ip), b_port)
    lo, hi = (a, b) if a <= b else (b, a)
    return (proto, lo, hi)


def key_hash(key: tuple[object, ...]) -> int:
    proto, lo, hi = key
    assert isinstance(lo, tuple) and isinstance(hi, tuple)
    h = hashlib.blake2b(f"{proto}|{lo[0]}|{lo[1]}|{hi[0]}|{hi[1]}".encode(), digest_size=8).digest()
    return int.from_bytes(h, "big", signed=True)


# ---------------------------------------------------------------------------------------------
# Timestamps
# ---------------------------------------------------------------------------------------------

_DMY = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{2,4})[ T]+(\d{1,2}):(\d{2})(?::(\d{2})(?:\.(\d+))?)?\s*([AaPp][Mm])?$")
_ISO = re.compile(r"^(\d{4})-(\d{2})-(\d{2})[ T](\d{1,2}):(\d{2})(?::(\d{2})(?:\.(\d+))?)?(Z|[+-]\d{2}:?\d{2})?$")
_NUM = re.compile(r"^\d+(\.\d+)?$")


@dataclass(frozen=True)
class ParsedTime:
    us: int  # naive wall-clock (or epoch) interpreted as UTC, microseconds
    resolution_us: int  # 1 for sub-second input, 1 s, or 60 s when seconds are missing
    ampm_ambiguous: bool  # 12-hour clock without AM/PM (hour 1..12)


def parse_timestamp(text: str, dayfirst: bool = True) -> ParsedTime | None:
    """Parse the timestamp formats found in CIC / UNSW / Zeek files.

    * ``d/m/Y H:M[:S[.f]] [AM|PM]`` (CIC; ``dayfirst=False`` for m/d/Y),
    * ISO ``Y-m-d H:M[:S[.f]][Z|+hh:mm]``,
    * epoch seconds (int/float) or epoch ms/us (by magnitude).

    Naive times are returned as if they were UTC: the dataset-specific timezone offset is applied by the
    index (``offset_us``), usually after :func:`calibrate_offset`.
    """
    s = text.strip()
    if not s:
        return None
    if _NUM.match(s):
        v = float(s)
        if v > 1e17:
            return ParsedTime(int(v) // 1000, 1, False)  # ns
        if v > 1e14:
            return ParsedTime(int(v), 1, False)  # us
        if v > 1e11:
            return ParsedTime(int(v * 1000), 1000, False)  # ms
        return ParsedTime(round(v * US), 1 if "." in s else US, False)
    m = _DMY.match(s)
    tz_us = 0
    if m:
        a, b, y, hh, mm, ss, frac, ampm = m.groups()
        day, mon = (int(a), int(b)) if dayfirst else (int(b), int(a))
        year = int(y) + (2000 if len(y) == 2 else 0)
    else:
        m = _ISO.match(s)
        if not m:
            return None
        y, mo, d, hh, mm, ss, frac, tz = m.groups()
        year, mon, day, ampm = int(y), int(mo), int(d), None
        if tz and tz != "Z":
            sign = -1 if tz[0] == "-" else 1
            t = tz[1:].replace(":", "")
            tz_us = sign * (int(t[:2]) * 3600 + int(t[2:]) * 60) * US
    hour = int(hh)
    ambiguous = False
    if ampm:
        pm = ampm.lower() == "pm"
        hour = (hour % 12) + (12 if pm else 0)
    elif m.re is _DMY and 1 <= hour <= 12:
        ambiguous = True
    if not (1 <= mon <= 12 and 1 <= day <= 31 and hour < 24 and int(mm) < 60 and int(ss or 0) < 61):
        return None
    secs = calendar.timegm((year, mon, day, hour, int(mm), int(ss or 0), 0, 0, 0))
    sub = int((frac or "0")[:6].ljust(6, "0"))
    res = 1 if frac else (US if ss is not None else 60 * US)
    return ParsedTime(secs * US + sub - tz_us, res, ambiguous)


# ---------------------------------------------------------------------------------------------
# Interval index
# ---------------------------------------------------------------------------------------------

@dataclass
class IndexStats:
    rows_added: int = 0
    rows_skipped: int = 0  # unparsable key/time
    lookups: int = 0
    matched: int = 0
    conflicts: int = 0  # >1 candidate with DIFFERENT categories; nearest start was used
    by_category: dict[str, int] = field(default_factory=dict)


class IntervalLabelIndex:
    """Bidirectional 5-tuple + time-interval index (see module docstring)."""

    def __init__(self, tolerance_us: int = 2 * US, offset_us: int = 0, name: str = "labels") -> None:
        self.tolerance_us = tolerance_us
        self.offset_us = offset_us
        self.name = name
        self.stats = IndexStats()
        # Compact columns (32 B/row): IoT-23 scenarios reach 70+ M rows per conn.log.
        self._kh = array("q")
        self._start = array("q")
        self._end = array("q")
        self._label = array("h")  # label id (< 32768 distinct labels)
        self._file = array("h")  # source file id (< 32768 files)
        self._row = array("I")  # row number in its file (< 2**32)
        # sorted columns, set by finalize()
        self.kh: npt.NDArray[np.int64] = np.empty(0, np.int64)
        self.start: npt.NDArray[np.int64] = np.empty(0, np.int64)
        self.end: npt.NDArray[np.int64] = np.empty(0, np.int64)
        self.label: npt.NDArray[np.int16] = np.empty(0, np.int16)
        self.file: npt.NDArray[np.int16] = np.empty(0, np.int16)
        self.row: npt.NDArray[np.uint32] = np.empty(0, np.uint32)
        self._labels: list[tuple[str, str]] = []
        self._label_ids: dict[tuple[str, str], int] = {}
        self._files: list[str] = []
        self._file_ids: dict[str, int] = {}
        self._frozen = False
        self._max_span = 0

    def __len__(self) -> int:
        return len(self.kh) if self._frozen else len(self._kh)

    def add(self, key: tuple[object, ...], start_us: int, end_us: int, label: str, category: str,
            source_file: str, row: int) -> None:
        if self._frozen:
            raise RuntimeError("index already finalized")
        lid = self._label_ids.get((label, category))
        if lid is None:
            if len(self._labels) >= 32767:
                raise OverflowError("more than 32767 distinct labels in one index")
            lid = len(self._labels)
            self._labels.append((label, category))
            self._label_ids[(label, category)] = lid
        fid = self._file_ids.get(source_file)
        if fid is None:
            if len(self._files) >= 32767:
                raise OverflowError("more than 32767 source files in one index")
            fid = len(self._files)
            self._files.append(source_file)
            self._file_ids[source_file] = fid
        end_us = max(end_us, start_us)
        self._kh.append(key_hash(key))
        self._start.append(start_us)
        self._end.append(end_us)
        self._label.append(lid)
        self._file.append(fid)
        self._row.append(row)
        self.stats.rows_added += 1

    def finalize(self) -> IntervalLabelIndex:
        """Sort by (key hash, start) with low peak memory: the sort order is computed on zero-copy views of the
        build buffers, then each column is reordered and its build buffer released ONE AT A TIME
        (peak ~ build size + order + one column, instead of several full copies)."""
        order = np.lexsort((np.frombuffer(self._start, dtype=np.int64), np.frombuffer(self._kh, dtype=np.int64)))
        cols = (("kh", "_kh", np.int64), ("start", "_start", np.int64), ("end", "_end", np.int64),
                ("label", "_label", np.int16), ("file", "_file", np.int16), ("row", "_row", np.uint32))
        for name, buf, dt in cols:
            view = np.frombuffer(getattr(self, buf), dtype=dt)
            setattr(self, name, view[order])
            del view
            setattr(self, buf, array(getattr(self, buf).typecode))  # free the build buffer now
        del order
        self._max_span = int((self.end - self.start).max()) if len(self.kh) else 0
        self._frozen = True
        return self

    def lookup(self, flow_key: tuple[object, ...], first_ts_us: int) -> LabelMatch | None:
        if not self._frozen:
            self.finalize()
        self.stats.lookups += 1
        h = key_hash(flow_key)
        lo = int(np.searchsorted(self.kh, h, "left"))
        hi = int(np.searchsorted(self.kh, h, "right"))
        if lo == hi:
            return None
        t = first_ts_us - self.offset_us
        tol = self.tolerance_us
        # candidates: start <= t + tol and start >= t - tol - max_span
        a = lo + int(np.searchsorted(self.start[lo:hi], t - tol - self._max_span, "left"))
        b = lo + int(np.searchsorted(self.start[lo:hi], t + tol, "right"))
        best = -1
        best_score: tuple[int, int] | None = None
        cats: set[str] = set()
        for i in range(a, b):
            s, e = int(self.start[i]), int(self.end[i])
            if s - tol <= t <= e + tol:
                cats.add(self._labels[int(self.label[i])][1])
                score = (0 if s <= t <= e else 1, abs(t - s))
                if best_score is None or score < best_score:
                    best, best_score = i, score
        if best < 0:
            return None
        if len(cats) > 1:
            self.stats.conflicts += 1
        label, cat = self._labels[int(self.label[best])]
        self.stats.matched += 1
        self.stats.by_category[cat] = self.stats.by_category.get(cat, 0) + 1
        return LabelMatch(label, cat, f"{self._files[int(self.file[best])]}:{int(self.row[best])}")


class ChainIndex:
    """First index that matches wins (e.g. attack ground truth first, then benign flow records)."""

    def __init__(self, indexes: Sequence[LabelIndex]) -> None:
        self.indexes = list(indexes)

    def lookup(self, flow_key: tuple[object, ...], first_ts_us: int) -> LabelMatch | None:
        for idx in self.indexes:
            m = idx.lookup(flow_key, first_ts_us)
            if m is not None:
                return m
        return None


def calibrate_offset(index: IntervalLabelIndex, samples: Iterable[tuple[tuple[object, ...], int]],
                     candidates_us: Iterable[int]) -> tuple[int, dict[int, int]]:
    """Find the constant clock offset (pcap_time = label_time + offset) maximising matches.

    ``samples`` = (flow_key, first_ts_us) of flows decoded from the capture (a few thousand suffice). Ties are
    broken towards the smallest |offset|. The index offset is left set to the best value.
    """
    smp = list(samples)
    counts: dict[int, int] = {}
    saved = index.stats
    for off in candidates_us:
        index.offset_us = off
        index.stats = IndexStats()
        counts[off] = sum(1 for k, t in smp if index.lookup(k, t) is not None)
    index.stats = saved
    best = max(counts, key=lambda o: (counts[o], -abs(o))) if counts else 0
    index.offset_us = best
    return best, counts
