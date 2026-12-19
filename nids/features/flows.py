"""Streaming flow extraction for training data: early_v1 windows + full-flow statistics + sequences.

Two kinds of output are produced from ONE pass over a packet stream (``nids.features.pcap.iter_packets``):

1. Early records (L1/L2 training) for several windows W at once. Each window has its own
   :class:`EarlyWindowTracker` with *exactly* the kernel semantics: ``nids.features.early.FlowAccumulator``
   for the features, and the kernel re-arm rule (ADR-014) for flow boundaries: idle > ``idle_timeout_us``
   since the last packet of the 5-tuple, or TCP SYN-without-ACK on a flow classified because of FIN/RST.
   Note that the re-arm decision depends on W (a FIN inside the window only terminates for that W), which is
   why each W is tracked separately. Output is identical to ``early.extract(..., idle_timeout_us=...)``
   (tested), but memory is bounded: flows idle for longer than the timeout are evicted (an evicted flow would
   be re-armed by its next packet anyway, so eviction does not change any record as long as timestamps are
   non-decreasing; see docs/data_pipeline.md for the out-of-order caveat).

2. Full flows (L3 training): same bidirectional key and initiator rule, ended by idle timeout (default 120 s,
   as the kernel), active timeout (default 1800 s), TCP 5-tuple reuse (SYN without ACK after FIN/RST was seen)
   or end of input. Each carries direction-aware statistics and the first ``seq_len`` (default 32) packets as
   signed length (+fwd / -bwd), IAT (us, first = 0), TCP flags and TCP window sequences.

All times are integer microseconds; lengths are L3 lengths (ADR-008).
"""

from __future__ import annotations

import hashlib
import math
from collections import OrderedDict
from collections.abc import Callable, Iterable, Iterator, Sequence
from dataclasses import dataclass, field

from nids.features.early import SCHEMA, EarlyFlowRecord, FlowAccumulator, PacketLike, flow_key, initiator_of, rearm_decision

TCP = 6
DEFAULT_WINDOWS: tuple[int, ...] = (1, 3, 5, 10, 20)
DEFAULT_IDLE_TIMEOUT_US = 120_000_000  # kernel default idle_timeout_ms = 120000
DEFAULT_ACTIVE_TIMEOUT_US = 1_800_000_000
DEFAULT_SEQ_LEN = 32
BULK_MIN_PKTS = 4  # same-direction run of >= 4 packets = one "bulk" transfer
BURST_GAP_US = 1_000  # packets closer than 1 ms belong to the same time burst
IDLE_GAP_US = 1_000_000  # gaps > 1 s are counted as idle periods

FlowKey = tuple[object, ...]


def _is_syn_noack(p: PacketLike) -> bool:
    return p.proto == TCP and (p.flags & 0x12) == 0x02


# ---------------------------------------------------------------------------------------------
# Early windows (kernel-exact, memory bounded)
# ---------------------------------------------------------------------------------------------

class _EarlyState:
    __slots__ = ("acc", "last_seen")

    def __init__(self, acc: FlowAccumulator, last_seen: int) -> None:
        self.acc = acc
        self.last_seen = last_seen


class EarlyWindowTracker:
    """Kernel-semantics early extractor for one window with idle eviction."""

    def __init__(self, window: int, idle_timeout_us: int = DEFAULT_IDLE_TIMEOUT_US, flush_incomplete: bool = False,
                 rearm_any_syn: bool = False) -> None:
        if not 1 <= window <= SCHEMA.max_window:
            raise ValueError(f"window must be in 1..{SCHEMA.max_window}")
        self.window = window
        self.idle = idle_timeout_us
        self.flush_incomplete = flush_incomplete
        self.rearm_any_syn = rearm_any_syn  # research option, see early.rearm_decision
        self.flows: OrderedDict[FlowKey, _EarlyState] = OrderedDict()
        self.rearms = 0

    def _incomplete(self, k: FlowKey, acc: FlowAccumulator) -> EarlyFlowRecord | None:
        if self.flush_incomplete and not acc.done and acc.n > 0:
            return EarlyFlowRecord(k, acc.initiator, acc.n, False, list(acc.feat), acc.first_ts)
        return None

    def push(self, p: PacketLike, k: FlowKey, out: list[EarlyFlowRecord]) -> None:
        st = self.flows.get(k)
        if st is not None:
            decision = rearm_decision(st.acc, p, st.last_seen, self.idle, self.rearm_any_syn)
            if decision is not None:
                rec = self._incomplete(k, st.acc)
                if rec is not None:
                    out.append(rec)
                self.rearms += 1
                if decision == "reopen":
                    st = _EarlyState(FlowAccumulator(window=self.window, initiator=st.acc.initiator, reopened=True),
                                     p.ts_us)
                    self.flows[k] = st
                else:
                    st = None
            self.flows.move_to_end(k)
        if st is None:
            st = _EarlyState(FlowAccumulator(window=self.window, initiator=initiator_of(p)), p.ts_us)
            self.flows[k] = st
            self.flows.move_to_end(k)
        st.last_seen = p.ts_us
        acc = st.acc
        if acc.add(p):
            out.append(EarlyFlowRecord(k, acc.initiator, acc.n, acc.terminated, list(acc.feat), acc.first_ts))

    def sweep(self, now_us: int, out: list[EarlyFlowRecord]) -> None:
        """Evict flows idle for more than the timeout (oldest first, by last-packet order)."""
        flows = self.flows
        while flows:
            k, st = next(iter(flows.items()))
            if now_us - st.last_seen <= self.idle:
                break
            flows.popitem(last=False)
            rec = self._incomplete(k, st.acc)
            if rec is not None:
                out.append(rec)

    def flush(self, out: list[EarlyFlowRecord]) -> None:
        for k, st in self.flows.items():
            rec = self._incomplete(k, st.acc)
            if rec is not None:
                out.append(rec)
        self.flows.clear()


# ---------------------------------------------------------------------------------------------
# Full flows
# ---------------------------------------------------------------------------------------------

FULL_FLOW_STATS: tuple[str, ...] = (
    "proto", "resp_port", "duration_us",
    "fwd_pkts", "bwd_pkts", "fwd_bytes", "bwd_bytes",
    "fwd_len_min", "fwd_len_max", "fwd_len_mean", "fwd_len_std",
    "bwd_len_min", "bwd_len_max", "bwd_len_mean", "bwd_len_std",
    "len_min", "len_max", "len_mean", "len_std",
    "iat_min_us", "iat_max_us", "iat_mean_us", "iat_std_us",
    "fwd_iat_min_us", "fwd_iat_max_us", "fwd_iat_mean_us", "fwd_iat_std_us",
    "bwd_iat_min_us", "bwd_iat_max_us", "bwd_iat_mean_us", "bwd_iat_std_us",
    "fin_cnt", "syn_cnt", "rst_cnt", "psh_cnt", "ack_cnt", "urg_cnt", "ece_cnt", "cwr_cnt",
    "fwd_psh_cnt", "bwd_psh_cnt", "win_init_fwd", "win_init_bwd",
    "dir_changes", "dir_runs", "dir_run_max",
    "fwd_bulk_cnt", "fwd_bulk_pkts", "fwd_bulk_bytes", "bwd_bulk_cnt", "bwd_bulk_pkts", "bwd_bulk_bytes",
    "burst_cnt", "burst_max_pkts", "idle_periods",
)
FLOAT_STATS = frozenset(n for n in FULL_FLOW_STATS if n.endswith(("_mean", "_std", "_mean_us", "_std_us")))
_FLAG_NAMES = ("fin_cnt", "syn_cnt", "rst_cnt", "psh_cnt", "ack_cnt", "urg_cnt", "ece_cnt", "cwr_cnt")


class _Moments:
    """Exact integer sums -> min/max/mean/std (population)."""

    __slots__ = ("n", "s", "sq", "lo", "hi")

    def __init__(self) -> None:
        self.n = 0
        self.s = 0
        self.sq = 0
        self.lo = 0
        self.hi = 0

    def add(self, v: int) -> None:
        if self.n == 0 or v < self.lo:
            self.lo = v
        if self.n == 0 or v > self.hi:
            self.hi = v
        self.n += 1
        self.s += v
        self.sq += v * v

    def mean(self) -> float:
        return self.s / self.n if self.n else 0.0

    def std(self) -> float:
        if self.n == 0:
            return 0.0
        var = (self.sq * self.n - self.s * self.s) / (self.n * self.n)
        return math.sqrt(var) if var > 0 else 0.0


@dataclass
class FullFlowRecord:
    key: FlowKey
    initiator: tuple[str, int]
    responder: tuple[str, int]
    first_ts_us: int
    last_ts_us: int
    end_reason: str  # idle | active | tcp_reuse | eof
    stats: dict[str, float | int]
    seq_len: list[int] = field(default_factory=list)  # +L3 len for fwd, -L3 len for bwd
    seq_iat_us: list[int] = field(default_factory=list)  # first element 0
    seq_flags: list[int] = field(default_factory=list)
    seq_win: list[int] = field(default_factory=list)


class _FullState:
    __slots__ = ("key", "init", "resp", "proto", "resp_port", "first", "last", "prev", "last_fwd", "last_bwd",
                 "ln", "ln_f", "ln_b", "iat", "iat_f", "iat_b", "flags", "psh_f", "psh_b",
                 "win_f", "win_b", "seen_bwd", "saw_finrst", "run_dir", "run_len", "run_bytes", "runs",
                 "run_max", "changes", "bulk", "burst_len", "bursts", "burst_max", "idle_periods",
                 "seq_len", "seq_iat", "seq_flags", "seq_win")

    def __init__(self, k: FlowKey, p: PacketLike) -> None:
        self.key = k
        self.init = initiator_of(p)  # SEC-06: same direction rule as the kernel / early extractor
        self.resp = (p.dst, p.dport) if self.init == (p.src, p.sport) else (p.src, p.sport)
        self.proto = p.proto
        self.resp_port = self.resp[1]
        self.first = p.ts_us
        self.last = p.ts_us
        self.prev = p.ts_us
        self.last_fwd: int | None = None
        self.last_bwd: int | None = None
        self.ln, self.ln_f, self.ln_b = _Moments(), _Moments(), _Moments()
        self.iat, self.iat_f, self.iat_b = _Moments(), _Moments(), _Moments()
        self.flags = [0] * 8
        self.psh_f = self.psh_b = 0
        self.win_f = self.win_b = 0
        self.seen_bwd = False
        self.saw_finrst = False
        self.run_dir = 0
        self.run_len = self.run_bytes = self.runs = self.run_max = self.changes = 0
        self.bulk = [0, 0, 0, 0, 0, 0]  # fwd cnt, pkts, bytes, bwd cnt, pkts, bytes
        self.burst_len = self.bursts = self.burst_max = self.idle_periods = 0
        self.seq_len: list[int] = []
        self.seq_iat: list[int] = []
        self.seq_flags: list[int] = []
        self.seq_win: list[int] = []

    def _close_run(self) -> None:
        if self.run_len >= BULK_MIN_PKTS:
            o = 0 if self.run_dir > 0 else 3
            self.bulk[o] += 1
            self.bulk[o + 1] += self.run_len
            self.bulk[o + 2] += self.run_bytes

    def _close_burst(self) -> None:
        if self.burst_len >= 2:
            self.bursts += 1
            self.burst_max = max(self.burst_max, self.burst_len)

    def add(self, p: PacketLike, seq_cap: int) -> None:
        fwd = (p.src, p.sport) == self.init
        ln = p.l3_len
        n_before = self.ln.n
        if n_before:
            iat = max(p.ts_us - self.prev, 0)
            self.iat.add(iat)
            if iat <= BURST_GAP_US:
                self.burst_len += 1
            else:
                self._close_burst()
                self.burst_len = 1
            if iat > IDLE_GAP_US:
                self.idle_periods += 1
        else:
            iat = 0
            self.burst_len = 1
        prev_dir = self.last_fwd if fwd else self.last_bwd
        if prev_dir is not None:
            (self.iat_f if fwd else self.iat_b).add(max(p.ts_us - prev_dir, 0))
        if fwd:
            self.last_fwd = p.ts_us
            self.ln_f.add(ln)
        else:
            self.last_bwd = p.ts_us
            self.ln_b.add(ln)
        self.ln.add(ln)
        self.last = max(self.last, p.ts_us)
        self.prev = p.ts_us
        d = 1 if fwd else -1
        if d != self.run_dir:
            if self.run_dir != 0:
                self.changes += 1
                self._close_run()
            self.runs += 1
            self.run_dir, self.run_len, self.run_bytes = d, 0, 0
        self.run_len += 1
        self.run_bytes += ln
        self.run_max = max(self.run_max, self.run_len)
        fl = p.flags if p.proto == TCP else 0
        if p.proto == TCP:
            for i in range(8):
                if fl >> i & 1:
                    self.flags[i] += 1
            if fl & 0x08:
                if fwd:
                    self.psh_f += 1
                else:
                    self.psh_b += 1
            if fwd and n_before == 0:
                self.win_f = p.win
            if not fwd and not self.seen_bwd:
                self.win_b = p.win
            if fl & 0x05:
                self.saw_finrst = True
        if not fwd:
            self.seen_bwd = True
        if len(self.seq_len) < seq_cap:
            self.seq_len.append(ln if fwd else -ln)
            self.seq_iat.append(iat)
            self.seq_flags.append(fl)
            self.seq_win.append(p.win if p.proto == TCP else 0)

    def finish(self, reason: str) -> FullFlowRecord:
        self._close_run()
        self._close_burst()
        s: dict[str, float | int] = {
            "proto": self.proto, "resp_port": self.resp_port, "duration_us": self.last - self.first,
            "fwd_pkts": self.ln_f.n, "bwd_pkts": self.ln_b.n, "fwd_bytes": self.ln_f.s, "bwd_bytes": self.ln_b.s,
        }
        for name, m in (("fwd_len", self.ln_f), ("bwd_len", self.ln_b), ("len", self.ln)):
            s[f"{name}_min"], s[f"{name}_max"], s[f"{name}_mean"], s[f"{name}_std"] = m.lo, m.hi, m.mean(), m.std()
        for name, m in (("iat", self.iat), ("fwd_iat", self.iat_f), ("bwd_iat", self.iat_b)):
            s[f"{name}_min_us"], s[f"{name}_max_us"] = m.lo, m.hi
            s[f"{name}_mean_us"], s[f"{name}_std_us"] = m.mean(), m.std()
        for i, nm in enumerate(_FLAG_NAMES):
            s[nm] = self.flags[i]
        s.update(fwd_psh_cnt=self.psh_f, bwd_psh_cnt=self.psh_b, win_init_fwd=self.win_f, win_init_bwd=self.win_b,
                 dir_changes=self.changes, dir_runs=self.runs, dir_run_max=self.run_max,
                 fwd_bulk_cnt=self.bulk[0], fwd_bulk_pkts=self.bulk[1], fwd_bulk_bytes=self.bulk[2],
                 bwd_bulk_cnt=self.bulk[3], bwd_bulk_pkts=self.bulk[4], bwd_bulk_bytes=self.bulk[5],
                 burst_cnt=self.bursts, burst_max_pkts=self.burst_max, idle_periods=self.idle_periods)
        stats = {n: s[n] for n in FULL_FLOW_STATS}
        return FullFlowRecord(self.key, self.init, self.resp, self.first, self.last, reason, stats,
                              self.seq_len, self.seq_iat, self.seq_flags, self.seq_win)


class FullFlowTracker:
    def __init__(self, idle_timeout_us: int = DEFAULT_IDLE_TIMEOUT_US, active_timeout_us: int = DEFAULT_ACTIVE_TIMEOUT_US,
                 seq_len: int = DEFAULT_SEQ_LEN) -> None:
        self.idle = idle_timeout_us
        self.active = active_timeout_us
        self.seq_cap = seq_len
        self.flows: OrderedDict[FlowKey, _FullState] = OrderedDict()

    def push(self, p: PacketLike, k: FlowKey, out: list[FullFlowRecord]) -> None:
        st = self.flows.get(k)
        if st is not None:
            reason = None
            if p.ts_us - st.last > self.idle:
                reason = "idle"
            elif p.ts_us - st.first > self.active:
                reason = "active"
            elif st.saw_finrst and _is_syn_noack(p):
                reason = "tcp_reuse"
            if reason is not None:
                out.append(st.finish(reason))
                st = None
            else:
                self.flows.move_to_end(k)
        if st is None:
            st = _FullState(k, p)
            self.flows[k] = st
            self.flows.move_to_end(k)
        st.add(p, self.seq_cap)

    def sweep(self, now_us: int, out: list[FullFlowRecord]) -> None:
        flows = self.flows
        while flows:
            k, st = next(iter(flows.items()))
            if now_us - st.last <= self.idle:
                break
            flows.popitem(last=False)
            out.append(st.finish("idle"))

    def flush(self, out: list[FullFlowRecord]) -> None:
        for st in self.flows.values():
            out.append(st.finish("eof"))
        self.flows.clear()


# ---------------------------------------------------------------------------------------------
# Combined single-pass extractor
# ---------------------------------------------------------------------------------------------

@dataclass
class WindowRecord:
    window: int
    record: EarlyFlowRecord


@dataclass
class ExtractorStats:
    packets: int = 0
    out_of_order: int = 0  # packets whose ts is earlier than the max ts seen so far
    early_records: dict[int, int] = field(default_factory=dict)
    full_flows: int = 0
    max_live_flows: int = 0


def extract_capture(packets: Iterable[PacketLike], windows: Sequence[int] = DEFAULT_WINDOWS, *,
                    idle_timeout_us: int = DEFAULT_IDLE_TIMEOUT_US,
                    active_timeout_us: int = DEFAULT_ACTIVE_TIMEOUT_US,
                    flush_incomplete: bool = True, full_flows: bool = True, seq_len: int = DEFAULT_SEQ_LEN,
                    sweep_interval_us: int = 10_000_000,
                    stats: ExtractorStats | None = None,
                    keep: Callable[[FlowKey], bool] | None = None) -> Iterator[WindowRecord | FullFlowRecord]:
    """Single pass: early records for every window (kernel semantics) and full flows.

    ``keep``: only flows whose key passes are tracked, but EVERY packet still advances the clock (max timestamp,
    idle sweeps), so a flow-hash shard of a capture produces exactly the records an unsharded run produces for it.

    Records are yielded as soon as they are final, so callers can write them in chunks.
    """
    st = stats if stats is not None else ExtractorStats()
    trackers = [EarlyWindowTracker(w, idle_timeout_us, flush_incomplete) for w in windows]
    ff = FullFlowTracker(idle_timeout_us, active_timeout_us, seq_len) if full_flows else None
    early_out: list[EarlyFlowRecord] = []
    ff_out: list[FullFlowRecord] = []
    max_ts: int | None = None
    next_sweep: int | None = None

    def drain(w: int) -> Iterator[WindowRecord]:
        for r in early_out:
            st.early_records[w] = st.early_records.get(w, 0) + 1
            yield WindowRecord(w, r)
        early_out.clear()

    for p in packets:
        st.packets += 1
        ts = p.ts_us
        if max_ts is None or ts > max_ts:
            max_ts = ts
        elif ts < max_ts:
            st.out_of_order += 1
        k = flow_key(p)
        if keep is None or keep(k):
            for tr in trackers:
                tr.push(p, k, early_out)
                if early_out:
                    yield from drain(tr.window)
            if ff is not None:
                ff.push(p, k, ff_out)
        if next_sweep is None:
            next_sweep = ts + sweep_interval_us
        elif max_ts >= next_sweep:
            live = max((len(t.flows) for t in trackers), default=0)
            st.max_live_flows = max(st.max_live_flows, live, len(ff.flows) if ff is not None else 0)
            for tr in trackers:
                tr.sweep(max_ts, early_out)
                yield from drain(tr.window)
            if ff is not None:
                ff.sweep(max_ts, ff_out)
            next_sweep = max_ts + sweep_interval_us
        if ff_out:
            st.full_flows += len(ff_out)
            yield from ff_out
            ff_out.clear()
    for tr in trackers:
        tr.flush(early_out)
        yield from drain(tr.window)
    if ff is not None:
        ff.flush(ff_out)
        st.full_flows += len(ff_out)
        yield from ff_out
        ff_out.clear()


def flow_uid(dataset: str, capture_file: str, initiator: tuple[str, int], responder: tuple[str, int], proto: int,
             first_ts_us: int) -> int:
    """Stable signed 64-bit id of a flow occurrence (links early / full-flow / label rows)."""
    h = hashlib.blake2b(digest_size=8)
    h.update(f"{dataset}|{capture_file}|{proto}|{initiator[0]}|{initiator[1]}|{responder[0]}|{responder[1]}|"
             f"{first_ts_us}".encode())
    return int.from_bytes(h.digest(), "big", signed=True)


def responder_of(key: FlowKey, initiator: tuple[str, int]) -> tuple[str, int]:
    """Other endpoint of a bidirectional key ``(proto, lo, hi)``."""
    lo, hi = key[1], key[2]
    assert isinstance(lo, tuple) and isinstance(hi, tuple)
    other = hi if lo == initiator else lo
    return (str(other[0]), int(other[1]))
