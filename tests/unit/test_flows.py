"""Full-flow statistics, sequences, timeouts and kernel-parity of the streaming early trackers."""

from __future__ import annotations

import math
import random

import pytest

from nids.features.early import extract
from nids.features.flows import (
    FULL_FLOW_STATS,
    EarlyWindowTracker,
    ExtractorStats,
    FullFlowRecord,
    WindowRecord,
    extract_capture,
    flow_uid,
    responder_of,
)
from nids.testing.packets import ACK, FIN, PSH, RST, SYN, Pkt

C, S = "10.0.0.1", "10.0.0.2"


def fwd(t: int, fl: int, win: int = 502, payload: int = 0) -> Pkt:
    return Pkt(C, S, 6, 40000, 80, fl, win, payload=payload, ts_us=t)


def bwd(t: int, fl: int, win: int = 509, payload: int = 0) -> Pkt:
    return Pkt(S, C, 6, 80, 40000, fl, win, payload=payload, ts_us=t)


def example() -> list[Pkt]:
    return [
        fwd(0, SYN, 64240), bwd(1000, SYN | ACK, 65160), fwd(1050, ACK), fwd(1100, PSH | ACK, payload=100),
        fwd(1200, ACK, payload=100), fwd(1300, ACK, payload=100), bwd(2_001_300, ACK, payload=1000),
        bwd(2_001_400, FIN | ACK), fwd(2_001_500, FIN | ACK),
    ]


def full(pk: list[Pkt], **kw: int) -> list[FullFlowRecord]:
    return [r for r in extract_capture(pk, (1,), **kw) if isinstance(r, FullFlowRecord)]  # type: ignore[arg-type]


def test_full_flow_stats_hand_computed() -> None:
    (r,) = full(example())
    s = r.stats
    assert list(s) == list(FULL_FLOW_STATS)
    assert r.initiator == (C, 40000) and r.responder == (S, 80) and r.end_reason == "eof"
    assert (r.first_ts_us, r.last_ts_us, s["duration_us"]) == (0, 2_001_500, 2_001_500)
    assert (s["proto"], s["resp_port"]) == (6, 80)
    assert (s["fwd_pkts"], s["bwd_pkts"], s["fwd_bytes"], s["bwd_bytes"]) == (6, 3, 540, 1120)
    assert (s["fwd_len_min"], s["fwd_len_max"], s["fwd_len_mean"], s["fwd_len_std"]) == (40, 140, 90.0, 50.0)
    assert (s["bwd_len_min"], s["bwd_len_max"]) == (40, 1040)
    assert s["bwd_len_mean"] == pytest.approx(1120 / 3)
    assert s["bwd_len_std"] == pytest.approx(math.sqrt(((40 - 1120 / 3) ** 2 * 2 + (1040 - 1120 / 3) ** 2) / 3))
    assert (s["iat_min_us"], s["iat_max_us"], s["iat_mean_us"]) == (50, 2_000_000, 2_001_500 / 8)
    assert (s["fwd_iat_min_us"], s["fwd_iat_max_us"], s["fwd_iat_mean_us"]) == (50, 2_000_200, 400_300.0)
    assert (s["bwd_iat_min_us"], s["bwd_iat_max_us"], s["bwd_iat_mean_us"]) == (100, 2_000_300, 1_000_200.0)
    assert s["bwd_iat_std_us"] == pytest.approx(1_000_100.0)
    assert (s["syn_cnt"], s["ack_cnt"], s["fin_cnt"], s["psh_cnt"], s["rst_cnt"], s["urg_cnt"]) == (2, 8, 2, 1, 0, 0)
    assert (s["fwd_psh_cnt"], s["bwd_psh_cnt"], s["win_init_fwd"], s["win_init_bwd"]) == (1, 0, 64240, 65160)
    assert (s["dir_changes"], s["dir_runs"], s["dir_run_max"]) == (4, 5, 4)
    assert (s["fwd_bulk_cnt"], s["fwd_bulk_pkts"], s["fwd_bulk_bytes"], s["bwd_bulk_cnt"]) == (1, 4, 460, 0)
    assert (s["burst_cnt"], s["burst_max_pkts"], s["idle_periods"]) == (2, 6, 1)
    assert r.seq_len == [40, -40, 40, 140, 140, 140, -1040, -40, 40]
    assert r.seq_iat_us == [0, 1000, 50, 50, 100, 100, 2_000_000, 100, 100]
    assert r.seq_flags == [SYN, SYN | ACK, ACK, PSH | ACK, ACK, ACK, ACK, FIN | ACK, FIN | ACK]
    assert r.seq_win[:2] == [64240, 65160]


def test_sequence_is_capped_and_udp_has_no_tcp_fields() -> None:
    pk = [Pkt("1.1.1.1", "2.2.2.2", 17, 5, 53, payload=i, ts_us=i * 10) for i in range(50)]
    (r,) = full(pk, seq_len=32)
    assert len(r.seq_len) == 32 and r.stats["fwd_pkts"] == 50 and r.seq_flags == [0] * 32
    assert r.stats["win_init_fwd"] == 0 and r.stats["syn_cnt"] == 0 and r.stats["bwd_len_std"] == 0.0


def test_idle_active_and_tcp_reuse_timeouts() -> None:
    u = [Pkt("1.1.1.1", "2.2.2.2", 17, 5, 53, ts_us=t) for t in (0, 1_000_000, 122_000_000)]
    rs = full(u)
    assert [r.end_reason for r in rs] == ["idle", "eof"] and [r.stats["fwd_pkts"] for r in rs] == [2, 1]
    # direction of the packet that starts the new flow defines the new initiator
    u2 = [Pkt("1.1.1.1", "2.2.2.2", 17, 5, 53, ts_us=0), Pkt("2.2.2.2", "1.1.1.1", 17, 53, 5, ts_us=200_000_000)]
    assert [r.initiator for r in full(u2)] == [("1.1.1.1", 5), ("2.2.2.2", 53)]
    steady = [Pkt("1.1.1.1", "2.2.2.2", 17, 5, 53, ts_us=t * 100_000_000) for t in range(25)]
    rs = full(steady, active_timeout_us=1_800_000_000)
    assert [r.end_reason for r in rs] == ["active", "eof"] and rs[0].stats["fwd_pkts"] == 19
    reuse = [fwd(0, SYN), bwd(10, SYN | ACK), fwd(20, RST), fwd(30, SYN), bwd(40, SYN | ACK)]
    rs = full(reuse)
    assert [r.end_reason for r in rs] == ["tcp_reuse", "eof"] and [r.first_ts_us for r in rs] == [0, 30]


def test_sweep_evicts_idle_flows_and_keeps_memory_bounded() -> None:
    pk = [Pkt(f"10.0.{i // 250}.{i % 250}", "2.2.2.2", 17, 5, 53, ts_us=i * 1_000_000) for i in range(600)]
    st = ExtractorStats()
    out = list(extract_capture(pk, (1, 5), idle_timeout_us=5_000_000, sweep_interval_us=1_000_000, stats=st))
    assert st.max_live_flows <= 8
    assert sum(isinstance(r, FullFlowRecord) for r in out) == 600
    assert sum(isinstance(r, WindowRecord) and r.window == 5 for r in out) == 600  # flush_incomplete default True
    assert st.packets == 600 and st.out_of_order == 0


def traffic_with_gaps(seed: int) -> list[Pkt]:
    rng = random.Random(seed)
    pk: list[Pkt] = []
    for i in range(40):
        t = rng.randrange(0, 20_000_000)
        cli, srv = f"10.9.0.{i % 7 + 1}", "10.9.1.1"  # few clients + reused ports => 5-tuple reuse
        sport, dport = 1000 + i % 5, rng.choice([80, 53])
        proto = 6 if dport == 80 else 17
        for k in range(rng.randrange(1, 25)):
            is_fwd = k == 0 or rng.random() < 0.5
            fl = 0
            if proto == 6:
                fl = SYN if k == 0 or rng.random() < 0.05 else rng.choice([ACK, ACK | PSH, ACK | FIN, RST, ACK])
            s, d, sp, dp = (cli, srv, sport, dport) if is_fwd else (srv, cli, dport, sport)
            pk.append(Pkt(s, d, proto, sp, dp, fl, rng.randrange(65536), payload=rng.randrange(600), ts_us=t))
            t += rng.choice([10, 500, 20_000, 300_000, 3_000_000])
    pk.sort(key=lambda p: p.ts_us)
    return pk


def _norm(recs: list[tuple[object, ...]]) -> list[str]:
    return sorted(repr(r) for r in recs)


@pytest.mark.parametrize("seed", [1, 2, 3])
@pytest.mark.parametrize("flush", [False, True])
def test_streaming_early_equals_reference_extract_with_rearm(seed: int, flush: bool) -> None:
    pk = traffic_with_gaps(seed)
    idle = 2_000_000
    windows = (1, 3, 5, 10, 20)
    got: dict[int, list[tuple[object, ...]]] = {w: [] for w in windows}
    for r in extract_capture(pk, windows, idle_timeout_us=idle, flush_incomplete=flush, sweep_interval_us=700_000,
                             full_flows=False):
        assert isinstance(r, WindowRecord)
        e = r.record
        got[r.window].append((e.key, e.initiator, e.window_pkts, e.terminated, e.features, e.first_ts_us))
    for w in windows:
        ref = [(e.key, e.initiator, e.window_pkts, e.terminated, e.features, e.first_ts_us)
               for e in extract(pk, w, flush, idle_timeout_us=idle)]
        assert _norm(got[w]) == _norm(ref) and ref


def test_early_extract_rearm_rules() -> None:
    pk = [fwd(0, SYN), bwd(10, RST | ACK), fwd(20, SYN), bwd(30, SYN | ACK)]
    # default: one flow for the whole input (original behaviour unchanged)
    assert len(list(extract(pk, 10, True))) == 1
    w10 = list(extract(pk, 10, True, idle_timeout_us=120_000_000))
    assert [(r.first_ts_us, r.terminated, r.window_pkts) for r in w10] == [(0, True, 2), (20, False, 2)]
    # W=1: classified on the SYN by window (not terminated) -> no SYN re-arm, one record only
    assert len(list(extract(pk, 1, True, idle_timeout_us=120_000_000))) == 1
    idle = [Pkt("1.1.1.1", "2.2.2.2", 17, 5, 53, ts_us=0), Pkt("2.2.2.2", "1.1.1.1", 17, 53, 5, ts_us=121_000_001)]
    rs = list(extract(idle, 3, True, idle_timeout_us=120_000_000))
    assert [(r.initiator, r.window_pkts) for r in rs] == [(("1.1.1.1", 5), 1), (("2.2.2.2", 53), 1)]
    assert len(list(extract(idle, 3, True))) == 1
    # exactly the timeout is NOT idle (kernel uses '>')
    edge = [idle[0], Pkt("2.2.2.2", "1.1.1.1", 17, 53, 5, ts_us=120_000_000)]
    assert len(list(extract(edge, 3, True, idle_timeout_us=120_000_000))) == 1


def test_tracker_validation_and_helpers() -> None:
    with pytest.raises(ValueError):
        EarlyWindowTracker(0)
    key = (6, ("1.1.1.1", 5), ("2.2.2.2", 80))
    assert responder_of(key, ("2.2.2.2", 80)) == ("1.1.1.1", 5)
    assert responder_of(key, ("1.1.1.1", 5)) == ("2.2.2.2", 80)
    a = flow_uid("d", "f", ("1.1.1.1", 5), ("2.2.2.2", 80), 6, 10)
    assert a == flow_uid("d", "f", ("1.1.1.1", 5), ("2.2.2.2", 80), 6, 10)
    assert a != flow_uid("d", "f", ("1.1.1.1", 5), ("2.2.2.2", 80), 6, 11)
    assert -(2**63) <= a < 2**63


def _conn(t0: int) -> list[Pkt]:
    """One 8-packet TCP connection on the fixed 5-tuple (C:40000 -> S:80), FIN at packets 7-8."""
    return [fwd(t0, SYN, 64240), bwd(t0 + 10, SYN | ACK, 65160), fwd(t0 + 20, ACK), fwd(t0 + 30, PSH | ACK, payload=50),
            bwd(t0 + 40, ACK), bwd(t0 + 50, PSH | ACK, payload=500), bwd(t0 + 60, FIN | ACK), fwd(t0 + 70, FIN | ACK)]


def test_rearm_any_syn_recovers_reused_5tuple() -> None:
    pk = [p for i in range(3) for p in _conn(i * 1_000_000)]  # three connections, same 5-tuple, 1 s apart
    idle = 120_000_000
    assert len(list(extract(pk, 5, idle_timeout_us=idle))) == 1  # kernel rule: merged after classification at pkt 5
    assert len(list(extract(pk, 10, idle_timeout_us=idle))) == 3  # FIN inside the window: each SYN re-arms
    assert len(list(extract(pk, 5, idle_timeout_us=idle, rearm_any_syn=True))) == 3  # research mitigation
