import pytest

from nids.features.early import F, extract
from nids.testing.packets import ACK, FIN, PSH, SYN, Pkt, tcp_handshake


def test_handshake_features() -> None:
    pk = tcp_handshake("10.0.0.1", "10.0.0.2", 40000, 80, t0=1000, rtt_us=2000)
    (rec,) = list(extract(pk, window=3))
    f = rec.features
    assert f[F["fwd_pkts"]] == 2 and f[F["bwd_pkts"]] == 1
    assert f[F["syn_cnt"]] == 2 and f[F["ack_cnt"]] == 2
    assert f[F["win_init_fwd"]] == 64240 and f[F["win_init_bwd"]] == 65160
    assert f[F["iat_min_us"]] == 50 and f[F["iat_max_us"]] == 2000 and f[F["duration_us"]] == 2050
    assert f[F["flags_first"]] == SYN and f[F["resp_port"]] == 80 and f[F["len_first"]] == 40


def test_fin_terminates_early_and_only_once() -> None:
    pk = [Pkt("1.1.1.1", "2.2.2.2", 6, 1, 2, SYN, ts_us=0), Pkt("1.1.1.1", "2.2.2.2", 6, 1, 2, FIN | ACK, ts_us=5),
          Pkt("1.1.1.1", "2.2.2.2", 6, 1, 2, PSH, ts_us=9)]
    recs = list(extract(pk, window=10))
    assert len(recs) == 1 and recs[0].terminated and recs[0].window_pkts == 2


def test_incomplete_flush_and_window_validation() -> None:
    pk = [Pkt("1.1.1.1", "2.2.2.2", 17, 1, 53, payload=10)]
    assert list(extract(pk, window=2)) == []
    assert len(list(extract(pk, window=2, flush_incomplete=True))) == 1
    with pytest.raises(ValueError):
        list(extract(pk, window=0))


def test_non_tcp_has_zero_tcp_features() -> None:
    (rec,) = list(extract([Pkt("1.1.1.1", "2.2.2.2", 17, 1, 53, payload=10)], window=1))
    for n in ("syn_cnt", "ack_cnt", "win_init_fwd", "flags_first"):
        assert rec.features[F[n]] == 0
