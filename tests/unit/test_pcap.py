"""PCAP / pcapng reader and kernel-parity decoder tests (synthetic captures only)."""

from __future__ import annotations

import random
import struct
from pathlib import Path

import pytest

from nids.features.early import extract
from nids.features.pcap import (
    LT_ETHERNET,
    LT_IPV4,
    LT_IPV6,
    LT_LINUX_SLL,
    LT_LINUX_SLL2,
    LT_NULL,
    LT_RAW,
    CaptureStats,
    Status,
    decode,
    iter_frames,
    iter_packets,
    write_pcap,
    write_pcapng,
)
from nids.testing.packets import ACK, FIN, PSH, RST, SYN, Pkt, eth, ipv4_header, ipv6_header, tcp_handshake

FIELDS = ("src", "dst", "proto", "sport", "dport", "flags", "win", "ts_us", "l3_len")


def sample_packets() -> list[Pkt]:
    pk = tcp_handshake("10.0.0.1", "10.0.0.2", 40000, 80, t0=1_500_000_000_000_123, rtt_us=1700)
    pk += [
        Pkt("10.0.0.1", "10.0.0.2", 6, 40000, 80, PSH | ACK, 502, payload=300, ts_us=1_500_000_000_010_000),
        Pkt("10.0.0.2", "10.0.0.1", 6, 80, 40000, ACK | FIN, 509, payload=1400, ts_us=1_500_000_000_020_001),
        Pkt("192.168.1.5", "8.8.8.8", 17, 5353, 53, payload=33, ts_us=1_500_000_000_030_000),
        Pkt("192.168.1.5", "8.8.8.8", 1, payload=56, ts_us=1_500_000_000_040_000),
        Pkt("2001:db8::1", "2001:db8:0:0:0:0:0:2", 6, 50000, 443, SYN, 64800, ts_us=1_500_000_000_050_000),
        Pkt("2001:db8::2", "2001:db8::1", 6, 443, 50000, SYN | ACK, 65535, ts_us=1_500_000_000_050_900),
        Pkt("fe80::1", "ff02::1", 58, payload=24, ts_us=1_500_000_000_060_000),
        Pkt("2001:db8::9", "2001:db8::10", 17, 1000, 2000, payload=10, ts_us=1_500_000_000_070_000),
        Pkt("10.1.1.1", "10.2.2.2", 6, 1234, 22, RST, 0, vlans=[100], ts_us=1_500_000_000_080_000),
        Pkt("10.1.1.1", "10.2.2.2", 17, 1234, 161, payload=5, vlans=[100, 200], ts_us=1_500_000_000_090_000),
    ]
    return pk


def frames(pk: list[Pkt]) -> list[tuple[int, bytes]]:
    return [(p.ts_us, p.to_bytes()) for p in pk]


def expected(p: Pkt) -> tuple[object, ...]:
    import ipaddress

    tcp = p.proto == 6
    return (str(ipaddress.ip_address(p.src)), str(ipaddress.ip_address(p.dst)), p.proto,
            p.sport if p.proto in (6, 17) else 0, p.dport if p.proto in (6, 17) else 0,
            p.flags if tcp else 0, p.win if tcp else 0, p.ts_us, p.l3_len)


def got(r: object) -> tuple[object, ...]:
    return tuple(getattr(r, f) for f in FIELDS)


@pytest.mark.parametrize("nanosecond", [False, True])
@pytest.mark.parametrize("big_endian", [False, True])
def test_pcap_parity_every_field(tmp_path: Path, nanosecond: bool, big_endian: bool) -> None:
    pk = sample_packets()
    f = tmp_path / "a.pcap"
    write_pcap(f, frames(pk), nanosecond=nanosecond, big_endian=big_endian)
    st = CaptureStats()
    recs = list(iter_packets(f, st))
    assert [got(r) for r in recs] == [expected(p) for p in pk]
    assert st.ok == len(pk) and st.malformed == st.non_ip == st.fragments == 0
    assert st.format.startswith("pcap-" + ("ns" if nanosecond else "us"))
    assert recs[7].src == "2001:db8::1" and recs[7].dst == "2001:db8::2"  # compressed IPv6


@pytest.mark.parametrize("tsresol", [6, 9, 3 | 0, 0x80 | 20, 0x80 | 30])
@pytest.mark.parametrize("big_endian", [False, True])
def test_pcapng_parity_and_ts_resolution(tmp_path: Path, tsresol: int, big_endian: bool) -> None:
    pk = sample_packets()
    if tsresol == 3:  # millisecond resolution: use ms-aligned times
        for p in pk:
            p.ts_us -= p.ts_us % 1000
    f = tmp_path / "a.pcapng"
    write_pcapng(f, frames(pk), tsresol=tsresol, big_endian=big_endian)
    st = CaptureStats()
    recs = list(iter_packets(f, st))
    assert [got(r) for r in recs] == [expected(p) for p in pk]
    assert st.format == "pcapng"


def test_pcapng_tsoffset_and_simple_blocks(tmp_path: Path) -> None:
    pk = sample_packets()[:3]
    f = tmp_path / "off.pcapng"
    write_pcapng(f, frames(pk), tsoffset_s=1000)
    assert [r.ts_us for r in iter_packets(f)] == [p.ts_us for p in pk]
    g = tmp_path / "spb.pcapng"
    write_pcapng(g, frames(pk), simple_blocks=True)
    st = CaptureStats()
    recs = list(iter_packets(g, st))
    assert len(recs) == 3 and st.no_timestamp == 3 and all(r.ts_us == 0 for r in recs)
    assert [r.l3_len for r in recs] == [p.l3_len for p in pk]


def test_gzip_and_small_read_chunks(tmp_path: Path) -> None:
    pk = sample_packets()
    f = tmp_path / "a.pcap.gz"
    write_pcap(f, frames(pk), gz=True)
    assert [got(r) for r in iter_packets(f, chunk=7)] == [expected(p) for p in pk]
    g = tmp_path / "b.pcapng.gz"
    write_pcapng(g, frames(pk), gz=True)
    assert [got(r) for r in iter_packets(g, chunk=5)] == [expected(p) for p in pk]


def test_vlan_qinq_and_third_tag_is_non_ip() -> None:
    p = Pkt("10.0.0.1", "10.0.0.2", 17, 1, 2, payload=4)
    for v in ([], [5], [5, 6]):
        p.vlans = v
        st, r = decode(p.to_bytes(), LT_ETHERNET, 0)
        assert st is Status.OK and r is not None and r.l3_len == 32
    # three tags: the kernel walks at most 2, the remaining 0x8100 is "non-IP"
    three = bytes.fromhex("020000000002020000000001") + struct.pack("!HHHHHHH", 0x88A8, 1, 0x8100, 2, 0x8100, 3,
                                                                          0x0800)
    st, _ = decode(three + p.to_bytes()[14 + 8:], LT_ETHERNET, 0)
    assert st is Status.NON_IP
    st, _ = decode(eth(0x0806) + b"\x00" * 28, LT_ETHERNET, 0)
    assert st is Status.NON_IP


def tcp_hdr(sport: int = 1, dport: int = 2, flags: int = SYN, win: int = 1000, doff: int = 5) -> bytes:
    return struct.pack("!HHIIHHHH", sport, dport, 0, 0, (doff << 12) | flags, win, 0, 0)


def ext(nxt: int, hlen: int = 0) -> bytes:
    return bytes([nxt, hlen]) + b"\x00" * (6 + hlen * 8)


def v6(chain: bytes, first: int, l4: bytes) -> bytes:
    body = chain + l4
    return eth(0x86DD) + ipv6_header("2001:db8::1", "2001:db8::2", first, len(body)) + body


def test_ipv6_extension_headers() -> None:
    # HBH -> Routing(len 1) -> DestOpts -> AH -> TCP
    chain = ext(43) + ext(60, 1) + ext(51) + bytes([6, 1]) + b"\x00" * 10  # AH: (1+2)*4 = 12 bytes
    st, r = decode(v6(chain, 0, tcp_hdr(5, 6, SYN | ACK, 777)), LT_ETHERNET, 9)
    assert st is Status.OK and r is not None
    assert (r.proto, r.sport, r.dport, r.flags, r.win, r.l3_len) == (6, 5, 6, SYN | ACK, 777, 40 + len(chain) + 20)
    # exactly 6 extension headers is fine, 7 is malformed (kernel NIDS_MAX_V6_EXT)
    six = b"".join(ext(60) for _ in range(5)) + ext(17)
    assert decode(v6(six, 60, struct.pack("!HHHH", 1, 2, 8, 0)), LT_ETHERNET, 0)[0] is Status.OK
    seven = b"".join(ext(60) for _ in range(6)) + ext(17)
    assert decode(v6(seven, 60, struct.pack("!HHHH", 1, 2, 8, 0)), LT_ETHERNET, 0)[0] is Status.MALFORMED
    # extension header pointing past the captured data
    assert decode(v6(bytes([6, 200]) + b"\x00" * 6, 0, b""), LT_ETHERNET, 0)[0] is Status.MALFORMED


def test_ipv6_fragments() -> None:
    first = bytes([6, 0, 0x00, 0x01]) + b"\x00" * 4  # offset 0, M=1 -> has L4 header
    st, r = decode(v6(first, 44, tcp_hdr(7, 8)), LT_ETHERNET, 0)
    assert st is Status.OK and r is not None and r.sport == 7
    later = bytes([6, 0, 0x00, 0xB8]) + b"\x00" * 4  # offset 23*8 -> no L4 header
    st, r = decode(v6(later, 44, b"\x00" * 4), LT_ETHERNET, 0)
    assert st is Status.FRAGMENT and r is not None and (r.sport, r.dport, r.proto) == (0, 0, 6)


def test_ipv4_fragments_and_flows_skip_them(tmp_path: Path) -> None:
    payload = tcp_hdr(1000, 80)
    mf_first = eth(0x0800) + ipv4_header("1.1.1.1", "2.2.2.2", 6, 20 + len(payload), frag_off=0x2000) + payload
    later = eth(0x0800) + ipv4_header("1.1.1.1", "2.2.2.2", 6, 20 + 8, frag_off=0x0003) + b"\x00" * 8
    assert decode(mf_first, LT_ETHERNET, 0)[0] is Status.OK
    st, r = decode(later, LT_ETHERNET, 0)
    assert st is Status.FRAGMENT and r is not None and r.l3_len == 28
    f = tmp_path / "frag.pcap"
    write_pcap(f, [(1, mf_first), (2, later)])
    cs = CaptureStats()
    assert len(list(iter_packets(f, cs))) == 1 and cs.fragments == 1
    assert len(list(iter_packets(f, include_fragments=True))) == 2


@pytest.mark.parametrize("frame,why", [
    (eth(0x0800) + ipv4_header("1.1.1.1", "2.2.2.2", 6, 40, ihl=4) + tcp_hdr(), "ihl<5"),
    (eth(0x0800) + ipv4_header("1.1.1.1", "2.2.2.2", 6, 16) + tcp_hdr(), "tot_len<ihl*4"),
    (eth(0x0800) + ipv4_header("1.1.1.1", "2.2.2.2", 6, 40) + tcp_hdr()[:19], "tcp truncated"),
    (eth(0x0800) + ipv4_header("1.1.1.1", "2.2.2.2", 6, 40) + tcp_hdr(doff=4), "doff<5"),
    (eth(0x0800) + ipv4_header("1.1.1.1", "2.2.2.2", 17, 28) + b"\x00" * 7, "udp truncated"),
    (eth(0x0800) + ipv4_header("1.1.1.1", "2.2.2.2", 6, 64, ihl=8)[:24], "options truncated"),
    (eth(0x0800) + b"\x60" + b"\x00" * 30, "version 6 in v4 ethertype"),
    (eth(0x86DD) + b"\x45" + b"\x00" * 50, "version 4 in v6 ethertype"),
    (b"\x00" * 13, "short ethernet"),
    (eth(0x8100) + b"\x00\x01", "truncated vlan"),
])
def test_malformed_counted(tmp_path: Path, frame: bytes, why: str) -> None:
    assert decode(frame, LT_ETHERNET, 0)[0] is Status.MALFORMED, why
    f = tmp_path / "m.pcap"
    write_pcap(f, [(1, frame)])
    st = CaptureStats()
    assert list(iter_packets(f, st)) == [] and st.malformed == 1


def test_ipv4_options_and_icmp_ports_zero() -> None:
    opts = b"\x01\x01\x01\x00"  # NOP NOP NOP EOL
    l4 = tcp_hdr(3, 4, ACK, 9)
    frame = eth(0x0800) + ipv4_header("1.1.1.1", "2.2.2.2", 6, 20 + len(l4), ihl=6, options=opts) + l4
    st, r = decode(frame, LT_ETHERNET, 0)
    assert st is Status.OK and r is not None and (r.sport, r.dport, r.win, r.l3_len) == (3, 4, 9, 44)
    st, r = decode(Pkt("1.1.1.1", "2.2.2.2", 1, 5, 6, payload=8).to_bytes(), LT_ETHERNET, 0)
    assert st is Status.OK and r is not None and (r.sport, r.dport, r.flags) == (0, 0, 0)


@pytest.mark.parametrize("v6", [False, True])
def test_snaplen_truncation_keeps_true_l3_len(tmp_path: Path, v6: bool) -> None:
    src, dst = ("2001:db8::1", "2001:db8::2") if v6 else ("10.0.0.1", "10.0.0.2")
    p = Pkt(src, dst, 6, 1, 2, ACK, 100, payload=1400, ts_us=5)
    hdr = 14 + (40 if v6 else 20) + 20
    f = tmp_path / "snap.pcap"
    write_pcap(f, [(5, p.to_bytes())], snaplen=hdr)  # headers captured, payload cut
    st = CaptureStats()
    (r,) = list(iter_packets(f, st))
    assert r.l3_len == p.l3_len == (40 if v6 else 20) + 20 + 1400 and st.snap_truncated == 1
    g = tmp_path / "snap2.pcap"
    write_pcap(g, [(5, p.to_bytes())], snaplen=hdr - 1)  # TCP header cut -> kernel P_ERR
    st2 = CaptureStats()
    assert list(iter_packets(g, st2)) == [] and st2.malformed == 1


def test_other_linktypes(tmp_path: Path) -> None:
    p4 = Pkt("10.0.0.1", "10.0.0.2", 6, 1, 2, SYN, 10, payload=3, ts_us=7)
    p6 = Pkt("2001:db8::1", "2001:db8::2", 17, 1, 2, payload=3, ts_us=8)
    ip4, ip6 = p4.to_bytes()[14:], p6.to_bytes()[14:]
    sll = struct.pack("!HHH8sH", 0, 1, 6, b"\x02" * 8, 0x0800) + ip4
    sll_vlan = struct.pack("!HHH8sH", 0, 1, 6, b"\x02" * 8, 0x8100) + struct.pack("!HH", 7, 0x86DD) + ip6
    sll2 = struct.pack("!HHIHBB8s", 0x86DD, 0, 2, 1, 0, 6, b"\x02" * 8) + ip6
    cases = [(LT_LINUX_SLL, sll, p4), (LT_LINUX_SLL, sll_vlan, p6), (LT_LINUX_SLL2, sll2, p6), (LT_RAW, ip4, p4),
             (LT_RAW, ip6, p6), (LT_IPV4, ip4, p4), (LT_IPV6, ip6, p6),
             (LT_NULL, struct.pack("<I", 2) + ip4, p4), (LT_NULL, struct.pack(">I", 30) + ip6, p6)]
    for lt, data, p in cases:
        f = tmp_path / f"lt{lt}.pcap"
        write_pcap(f, [(p.ts_us, data)], linktype=lt)
        (r,) = list(iter_packets(f))
        assert got(r) == expected(p), lt
    assert decode(ip4, 999, 0)[0] is Status.UNSUPPORTED_LINKTYPE


def test_truncated_file_and_corrupt_record(tmp_path: Path) -> None:
    pk = sample_packets()[:4]
    f = tmp_path / "t.pcap"
    write_pcap(f, frames(pk))
    data = f.read_bytes()
    (tmp_path / "cut.pcap").write_bytes(data[:-10])
    st = CaptureStats()
    assert len(list(iter_packets(tmp_path / "cut.pcap", st))) == 3 and st.truncated_tail == 1
    bad = bytearray(data)
    struct.pack_into("<I", bad, 24 + 8, 10_000_000)  # first record incl_len
    (tmp_path / "bad.pcap").write_bytes(bytes(bad))
    st = CaptureStats()
    assert list(iter_frames(tmp_path / "bad.pcap", st)) == [] and st.corrupt_records == 1
    (tmp_path / "x.bin").write_bytes(b"hello world, not a capture")
    with pytest.raises(ValueError):
        list(iter_frames(tmp_path / "x.bin"))


def random_traffic(seed: int, n_flows: int = 60) -> list[Pkt]:
    rng = random.Random(seed)
    out: list[Pkt] = []
    for i in range(n_flows):
        t = rng.randrange(0, 5_000_000)
        v6 = rng.random() < 0.3
        cli = f"2001:db8::{i + 1:x}" if v6 else f"10.0.{i // 200}.{i % 200 + 1}"
        srv = "2001:db8::ffff" if v6 else "192.168.0.10"
        proto = rng.choice([6, 6, 17, 1 if not v6 else 58])
        sport, dport = rng.randrange(1024, 65535), rng.choice([22, 53, 80, 443])
        if proto not in (6, 17):
            sport = dport = 0  # ICMP: the kernel (and decoder) never report ports
        for k in range(rng.randrange(1, 30)):
            fwd = k == 0 or rng.random() < 0.55
            fl = 0
            if proto == 6:
                fl = SYN if k == 0 else rng.choice([ACK, ACK | PSH, ACK, ACK | FIN, RST] if k > 3 else [ACK, ACK | PSH])
            s, d, sp, dp = (cli, srv, sport, dport) if fwd else (srv, cli, dport, sport)
            out.append(Pkt(s, d, proto, sp, dp, fl, rng.randrange(0, 65536), payload=rng.randrange(0, 1400),
                           vlans=rng.choice([[], [], [42]]), ts_us=t))
            t += rng.randrange(0, 300_000)
    out.sort(key=lambda p: p.ts_us)
    return out


@pytest.mark.parametrize("fmt", ["pcap", "pcapng"])
def test_end_to_end_pcap_extract_equals_reference(tmp_path: Path, fmt: str) -> None:
    pk = random_traffic(7)
    f = tmp_path / f"e2e.{fmt}"
    (write_pcap if fmt == "pcap" else write_pcapng)(f, frames(pk))
    decoded = list(iter_packets(f))
    assert len(decoded) == len(pk)
    for w in (1, 3, 5, 10, 20):
        for flush in (False, True):
            a = [(r.key, r.initiator, r.window_pkts, r.terminated, r.features, r.first_ts_us)
                 for r in extract(decoded, w, flush)]
            b = [(r.key, r.initiator, r.window_pkts, r.terminated, r.features, r.first_ts_us)
                 for r in extract(pk, w, flush)]
            assert a == b and len(a) > 0
