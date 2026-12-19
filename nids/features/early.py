"""Pure-Python REFERENCE implementation of the early_v1 feature extractor.

Semantics are defined in configs/features/early_v1.yaml and must match kernel/xdp/nids_xdp.c
exactly (verified by tests/kernel/test_feature_parity.py). This module is imported by the Kaggle
notebooks to build training data from PCAP-derived packet records, so training features and kernel
features are produced by the same specification.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from typing import Protocol

from nids.features.schema import load_schema

SCHEMA = load_schema("early_v1")
F = {n: i for i, n in enumerate(SCHEMA.names)}
U32_MAX = 0xFFFFFFFF
TCP = 6


class PacketLike(Protocol):
    src: str
    dst: str
    proto: int
    sport: int
    dport: int
    flags: int
    win: int
    ts_us: int

    @property
    def l3_len(self) -> int: ...

    @property
    def tcp_payload(self) -> bool: ...


def flow_key(p: PacketLike) -> tuple[object, ...]:
    a = (p.src, p.sport)
    b = (p.dst, p.dport)
    lo, hi = (a, b) if a <= b else (b, a)
    return (p.proto, lo, hi)


def initiator_of(p: PacketLike) -> tuple[str, int]:
    """Initiator of a flow whose first observed packet is `p` (kernel, SEC-06): a TCP SYN-ACK seen
    first was sent by the responder, so its destination is the initiator."""
    if p.proto == TCP and (p.flags & 0x12) == 0x12:
        return (p.dst, p.dport)
    return (p.src, p.sport)


@dataclass
class FlowAccumulator:
    window: int
    initiator: tuple[str, int]
    n: int = 0
    first_ts: int = 0
    last_ts: int = 0
    seen_fwd: bool = False
    seen_bwd: bool = False
    done: bool = False
    terminated: bool = False
    reopened: bool = False  # SEC-05: re-opened once after data followed a FIN/RST
    term_by: tuple[str, int] | None = None
    feat: list[int] = field(default_factory=lambda: [0] * SCHEMA.num_features)

    def add(self, p: PacketLike) -> bool:
        """Add a packet; returns True when the flow becomes classifiable (exactly once)."""
        if self.done or self.n >= self.window:
            return False
        f = self.feat
        fwd = (p.src, p.sport) == self.initiator
        ln = p.l3_len
        if self.n == 0:
            self.first_ts = p.ts_us
            f[F["proto"]] = p.proto
            f[F["resp_port"]] = p.dport if fwd else p.sport
            f[F["len_min"]] = f[F["len_max"]] = f[F["len_first"]] = ln
            f[F["flags_first"]] = p.flags if p.proto == TCP else 0
        else:
            iat = min(max(p.ts_us - self.last_ts, 0), U32_MAX)
            if self.n == 1 or iat < f[F["iat_min_us"]]:
                f[F["iat_min_us"]] = iat
            f[F["iat_max_us"]] = max(f[F["iat_max_us"]], iat)
            f[F["len_min"]] = min(f[F["len_min"]], ln)
            f[F["len_max"]] = max(f[F["len_max"]], ln)
        self.last_ts = p.ts_us
        f[F["duration_us"]] = min(max(p.ts_us - self.first_ts, 0), U32_MAX)
        side = "fwd" if fwd else "bwd"
        f[F[f"{side}_pkts"]] += 1
        f[F[f"{side}_bytes"]] += ln
        if p.proto == TCP:
            fl = p.flags
            f[F["syn_cnt"]] += bool(fl & 0x02)
            f[F["ack_cnt"]] += bool(fl & 0x10)
            f[F["rst_cnt"]] += bool(fl & 0x04)
            f[F["fin_cnt"]] += bool(fl & 0x01)
            f[F["psh_cnt"]] += bool(fl & 0x08)
            if fwd and not self.seen_fwd:
                f[F["win_init_fwd"]] = p.win
            if not fwd and not self.seen_bwd:
                f[F["win_init_bwd"]] = p.win
        if fwd:
            self.seen_fwd = True
        else:
            self.seen_bwd = True
        self.n += 1
        term = p.proto == TCP and bool(p.flags & 0x05) and not self.reopened
        if self.n >= self.window or term:
            self.done = True
            self.terminated = term
            if term:
                self.term_by = (p.src, p.sport)
            return True
        return False


def rearm_decision(acc: FlowAccumulator, p: PacketLike, last_seen_us: int, idle_timeout_us: int,
                   rearm_any_syn: bool = False) -> str | None:
    """Kernel re-arm rule (ADR-014, SEC-05/15). Returns "new", "reopen" or None.

    The kernel additionally refuses to re-arm flows whose verdict is MALICIOUS; verdicts do not exist
    at training time, so training extraction treats every flow as non-malicious here (documented gap).

    ``rearm_any_syn=True`` is a RESEARCH option (not the kernel's behaviour): a TCP SYN without ACK also starts a new
    flow when the current flow was classified without FIN/RST. It models the mitigation for 5-tuple reuse (a later
    connection on the same 5-tuple is otherwise merged into an already-classified flow and never classified).
    """
    if p.ts_us - last_seen_us > idle_timeout_us:
        return "new"
    if rearm_any_syn and acc.done and not acc.terminated and p.proto == TCP and (p.flags & 0x12) == 0x02:
        return "new"
    if not acc.terminated or p.proto != TCP:
        return None
    if (p.flags & 0x12) == 0x02:
        return "new"
    if (not acc.reopened and not (p.flags & 0x07) and p.tcp_payload
            and (p.src, p.sport) == acc.term_by):
        return "reopen"
    return None


@dataclass
class EarlyFlowRecord:
    key: tuple[object, ...]
    initiator: tuple[str, int]
    window_pkts: int
    terminated: bool
    features: list[int]
    first_ts_us: int


def extract(packets: Iterable[PacketLike], window: int, flush_incomplete: bool = False,
            idle_timeout_us: int | None = None, rearm_any_syn: bool = False) -> Iterator[EarlyFlowRecord]:
    """Yield one record per flow when it becomes classifiable.

    flush_incomplete=True also emits flows that ended with fewer than `window` packets and no
    FIN/RST (the kernel never classifies these; the training pipeline must decide explicitly
    whether to include them — see docs/models.md "short flows").

    idle_timeout_us=None (default) keeps one flow per 5-tuple for the whole input (original
    behaviour). When set, the kernel re-arm rule (ADR-014) is applied: a packet whose timestamp is
    more than `idle_timeout_us` after the previous packet of the same 5-tuple (any direction, also
    after classification), or a TCP SYN without ACK on a flow that was classified because of FIN/RST,
    starts a NEW flow; a data segment from the FIN/RST sender re-opens a terminated flow once (SEC-05).
    With flush_incomplete=True the unfinished flow being replaced is emitted at that point.
    """
    if not 1 <= window <= SCHEMA.max_window:
        raise ValueError(f"window must be in 1..{SCHEMA.max_window}")
    flows: dict[tuple[object, ...], FlowAccumulator] = {}
    last_seen: dict[tuple[object, ...], int] = {}
    for p in packets:
        k = flow_key(p)
        acc = flows.get(k)
        if acc is not None and idle_timeout_us is not None:
            decision = rearm_decision(acc, p, last_seen[k], idle_timeout_us, rearm_any_syn)
            if decision is not None:
                if flush_incomplete and not acc.done and acc.n > 0:
                    yield EarlyFlowRecord(k, acc.initiator, acc.n, False, list(acc.feat), acc.first_ts)
                if decision == "reopen":
                    acc = FlowAccumulator(window=window, initiator=acc.initiator, reopened=True)
                    flows[k] = acc
                else:
                    acc = None
        if acc is None:
            acc = FlowAccumulator(window=window, initiator=initiator_of(p))
            flows[k] = acc
        if idle_timeout_us is not None:
            last_seen[k] = p.ts_us
        if acc.add(p):
            yield EarlyFlowRecord(k, acc.initiator, acc.n, acc.terminated, list(acc.feat), acc.first_ts)
    if flush_incomplete:
        for k, acc in flows.items():
            if not acc.done and acc.n > 0:
                yield EarlyFlowRecord(k, acc.initiator, acc.n, False, list(acc.feat), acc.first_ts)
