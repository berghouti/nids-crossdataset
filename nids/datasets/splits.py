"""Leakage-safe split strategies (docs/datasets.md §6). Random row splits are deliberately not offered.

Every splitter works on column arrays (``dict[str, np.ndarray]``, e.g. ``{c: df[c].to_numpy() for c in ...}``),
is fitted once on the whole dataset and then applied chunk by chunk (so 05 can stream Parquet files), and
serialises its fitted definition with ``to_dict()`` for ``dataset_manifest.json``.

Split values: ``train``, ``val``, ``test``, ``gap`` (rows inside a temporal guard band; dropped) and
``exclude`` (rows of groups not assigned to any split).
"""

from __future__ import annotations

import hashlib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Protocol

import numpy as np
from numpy.typing import NDArray

SPLITS = ("train", "val", "test", "gap", "exclude")
DAY_US = 86_400_000_000
Columns = Mapping[str, NDArray[Any]]


class Splitter(Protocol):
    def fit(self, cols: Columns) -> Splitter: ...

    def assign(self, cols: Columns) -> NDArray[np.str_]: ...

    def to_dict(self) -> dict[str, Any]: ...


def capture_day(ts_us: NDArray[np.int64], tz_offset_s: int = 0) -> NDArray[np.str_]:
    """'YYYY-MM-DD' of each timestamp (UTC + optional offset), for day-grouped splits."""
    days = (np.asarray(ts_us, dtype=np.int64) + tz_offset_s * 1_000_000) // DAY_US
    return np.datetime_as_string(days.astype("datetime64[D]"), unit="D")


@dataclass
class TemporalSplit:
    """Within each group (capture day / attack episode / file): earliest ``train_frac`` of flows -> train,
    next ``val_frac`` -> val, rest -> test, separated by guard gaps (rows inside -> 'gap'). The gap of a group is
    ``min(gap_us, max_gap_frac * group duration)`` so short captures are not swallowed by the gap."""

    group_col: str = "capture_day"
    ts_col: str = "first_ts_us"
    train_frac: float = 0.70
    val_frac: float = 0.15
    gap_us: int = 300_000_000
    max_gap_frac: float = 0.02
    bounds: dict[str, list[int]] = field(default_factory=dict)  # group -> [cut1, cut2, gap]

    def fit(self, cols: Columns) -> TemporalSplit:
        if not 0 < self.train_frac < 1 or not 0 <= self.val_frac < 1 - self.train_frac + 1e-12:
            raise ValueError("bad fractions")
        g = np.asarray(cols[self.group_col]).astype(str)
        t = np.asarray(cols[self.ts_col], dtype=np.int64)
        self.bounds = {}
        for grp in np.unique(g):
            ts = np.sort(t[g == grp])
            c1 = int(ts[min(int(len(ts) * self.train_frac), len(ts) - 1)])
            c2 = int(ts[min(int(len(ts) * (self.train_frac + self.val_frac)), len(ts) - 1)]) if self.val_frac else c1
            gap = min(self.gap_us, int(self.max_gap_frac * (int(ts[-1]) - int(ts[0]))))
            self.bounds[str(grp)] = [c1, max(c2, c1 + gap) if self.val_frac else c1, gap]
        return self

    def assign(self, cols: Columns) -> NDArray[np.str_]:
        g = np.asarray(cols[self.group_col]).astype(str)
        t = np.asarray(cols[self.ts_col], dtype=np.int64)
        out = np.full(len(t), "exclude", dtype="<U7")
        for grp, bnd in self.bounds.items():
            c1, c2 = bnd[0], bnd[1]
            gap = bnd[2] if len(bnd) > 2 else self.gap_us
            m = g == grp
            tt = t[m]
            s = np.full(len(tt), "gap", dtype="<U7")
            s[tt < c1] = "train"
            if self.val_frac:
                s[(tt >= c1 + gap) & (tt < c2)] = "val"
                s[tt >= c2 + gap] = "test"
            else:
                s[tt >= c1 + gap] = "test"
            out[m] = s
        return out

    def to_dict(self) -> dict[str, Any]:
        return {"strategy": "temporal", "group_col": self.group_col, "ts_col": self.ts_col,
                "train_frac": self.train_frac, "val_frac": self.val_frac, "gap_us": self.gap_us,
                "max_gap_frac": self.max_gap_frac, "bounds": self.bounds}


@dataclass
class GroupSplit:
    """Explicit group -> split mapping (leave-day-out, by capture session, leave-scenario-out, by file)."""

    group_col: str
    mapping: dict[str, str]
    default: str = "exclude"

    def fit(self, cols: Columns) -> GroupSplit:
        bad = {v for v in self.mapping.values() if v not in SPLITS} | ({self.default} - set(SPLITS))
        if bad:
            raise ValueError(f"unknown split names {bad}")
        return self

    def assign(self, cols: Columns) -> NDArray[np.str_]:
        g = np.asarray(cols[self.group_col]).astype(str)
        out = np.full(len(g), self.default, dtype="<U7")
        for grp, split in self.mapping.items():
            out[g == grp] = split
        return out

    def to_dict(self) -> dict[str, Any]:
        return {"strategy": "group", "group_col": self.group_col, "mapping": self.mapping, "default": self.default}


@dataclass
class HostHashSplit:
    """Assign every value of ``host_col`` (e.g. responder/victim address) to one split by a seeded stable hash,
    so all flows of a host land in the same split."""

    host_col: str
    fractions: dict[str, float] = field(default_factory=lambda: {"train": 0.7, "val": 0.15, "test": 0.15})
    seed: int = 1337

    def fit(self, cols: Columns) -> HostHashSplit:
        if abs(sum(self.fractions.values()) - 1) > 1e-9:
            raise ValueError("fractions must sum to 1")
        return self

    def _bucket(self, host: str) -> str:
        h = int.from_bytes(hashlib.sha256(f"{self.seed}|{host}".encode()).digest()[:8], "big") / 2**64
        acc = 0.0
        for name, frac in self.fractions.items():
            acc += frac
            if h < acc:
                return name
        return list(self.fractions)[-1]

    def assign(self, cols: Columns) -> NDArray[np.str_]:
        hosts = np.asarray(cols[self.host_col]).astype(str)
        uniq, inv = np.unique(hosts, return_inverse=True)
        lut = np.array([self._bucket(str(h)) for h in uniq], dtype="<U7")
        return lut[inv] if len(uniq) else np.zeros(0, dtype="<U7")

    def to_dict(self) -> dict[str, Any]:
        return {"strategy": "host_hash", "host_col": self.host_col, "fractions": self.fractions, "seed": self.seed}


def splitter_from_config(cfg: Mapping[str, Any]) -> Splitter:
    s = cfg["strategy"]
    if s == "temporal":
        return TemporalSplit(cfg.get("group_col", "capture_day"), cfg.get("ts_col", "first_ts_us"),
                             float(cfg.get("train_frac", 0.7)), float(cfg.get("val_frac", 0.15)),
                             int(cfg.get("gap_us", 300_000_000)), float(cfg.get("max_gap_frac", 0.02)))
    if s == "group":
        return GroupSplit(cfg["group_col"], dict(cfg["mapping"]), cfg.get("default", "exclude"))
    if s == "host_hash":
        return HostHashSplit(cfg["host_col"], dict(cfg.get("fractions", {"train": 0.7, "val": 0.15, "test": 0.15})),
                             int(cfg.get("seed", 1337)))
    raise ValueError(f"unknown split strategy {s!r} (random row splits are not supported on purpose)")


def key_overlap(split: Sequence[str] | NDArray[Any], keys: Sequence[str] | NDArray[Any]) -> dict[str, int]:
    """Leakage probe: how many distinct flow keys (5-tuples) occur in more than one of train/val/test."""
    s = np.asarray(split).astype(str)
    k = np.asarray(keys).astype(str)
    sets = {name: set(k[s == name].tolist()) for name in ("train", "val", "test")}
    return {
        "train&val": len(sets["train"] & sets["val"]),
        "train&test": len(sets["train"] & sets["test"]),
        "val&test": len(sets["val"] & sets["test"]),
        "keys_total": len(set(k[np.isin(s, ["train", "val", "test"])].tolist())),
    }


def time_order_check(split: Sequence[str] | NDArray[Any], ts: NDArray[np.int64],
                     groups: Sequence[str] | NDArray[Any]) -> dict[str, dict[str, Any]]:
    """Per group: max train ts < min test ts? (only meaningful for temporal splits)."""
    s = np.asarray(split).astype(str)
    g = np.asarray(groups).astype(str)
    t = np.asarray(ts, dtype=np.int64)
    out: dict[str, dict[str, Any]] = {}
    for grp in np.unique(g):
        m = g == grp
        tr, te = t[m & (s == "train")], t[m & (s == "test")]
        ok = bool(len(tr) == 0 or len(te) == 0 or tr.max() < te.min())
        out[str(grp)] = {"train_max": int(tr.max()) if len(tr) else None,
                         "test_min": int(te.min()) if len(te) else None, "train_before_test": ok}
    return out
