"""Minimal, dependency-free packet builder for kernel/parity/adversarial tests.

Produces raw Ethernet frames as bytes. Checksums are not computed (XDP does not validate them).
"""

from __future__ import annotations

import ipaddress
import struct
from dataclasses import dataclass, field

ETH_P_IP = 0x0800
ETH_P_IPV6 = 0x86DD
ETH_P_8021Q = 0x8100
ETH_P_8021AD = 0x88A8

FIN, SYN, RST, PSH, ACK, URG = 0x01, 0x02, 0x04, 0x08, 0x10, 0x20

SRC_MAC = bytes.fromhex("020000000001")
DST_MAC = bytes.fromhex("020000000002")


@dataclass
class Pkt:
    """High-level description of one packet (also the input of the reference extractor)."""

    src: str
    dst: str
    proto: int  # 6 tcp, 17 udp, 1 icmp, 58 icmpv6
    sport: int = 0
    dport: int = 0
    flags: int = 0
    win: int = 0
    payload: int = 0  # payload bytes
    vlans: list[int] = field(default_factory=list)
    ts_us: int = 0  # used by the reference extractor only

    @property
    def is_v6(self) -> bool:
        return ipaddress.ip_address(self.src).version == 6

    def l4(self) -> bytes:
        body = b"\x00" * self.payload
        if self.proto == 6:
            off_flags = (5 << 12) | self.flags
            return struct.pack("!HHIIHHHH", self.sport, self.dport, 1, 0, off_flags, self.win, 0, 0) + body
        if self.proto == 17:
            return struct.pack("!HHHH", self.sport, self.dport, 8 + len(body), 0) + body
        if self.proto in (1, 58):
            return struct.pack("!BBHI", 8 if self.proto == 1 else 128, 0, 0, 0) + body
        return body

    @property
    def tcp_payload(self) -> bool:
        return self.proto == 6 and self.payload > 0

    @property
    def l3_len(self) -> int:
        return (40 if self.is_v6 else 20) + len(self.l4())

    def to_bytes(self) -> bytes:
        l4 = self.l4()
        if self.is_v6:
            l3 = ipv6_header(self.src, self.dst, self.proto, len(l4)) + l4
            ethertype = ETH_P_IPV6
        else:
            l3 = ipv4_header(self.src, self.dst, self.proto, 20 + len(l4)) + l4
            ethertype = ETH_P_IP
        return eth(ethertype, self.vlans) + l3


def eth(ethertype: int, vlans: list[int] | None = None) -> bytes:
    vlans = vlans or []
    out = DST_MAC + SRC_MAC
    for i, vid in enumerate(vlans):
        tpid = ETH_P_8021AD if (i == 0 and len(vlans) > 1) else ETH_P_8021Q
        out += struct.pack("!H", tpid) + struct.pack("!H", vid & 0x0FFF)
        # encapsulated proto is written by the next element; fix up below
    if not vlans:
        return out + struct.pack("!H", ethertype)
    # rebuild with correct encapsulated protocol chain
    out = DST_MAC + SRC_MAC
    tpids = [ETH_P_8021AD if (i == 0 and len(vlans) > 1) else ETH_P_8021Q for i in range(len(vlans))]
    out += struct.pack("!H", tpids[0])
    for i, vid in enumerate(vlans):
        nxt = tpids[i + 1] if i + 1 < len(vlans) else ethertype
        out += struct.pack("!HH", vid & 0x0FFF, nxt)
    return out


def ipv4_header(src: str, dst: str, proto: int, total_len: int, frag_off: int = 0, ihl: int = 5,
                options: bytes = b"") -> bytes:
    return struct.pack(
        "!BBHHHBBH4s4s",
        (4 << 4) | ihl,
        0,
        total_len + len(options),
        0x1234,
        frag_off,
        64,
        proto,
        0,
        ipaddress.IPv4Address(src).packed,
        ipaddress.IPv4Address(dst).packed,
    ) + options


def ipv6_header(src: str, dst: str, nexthdr: int, payload_len: int) -> bytes:
    return struct.pack(
        "!IHBB16s16s",
        6 << 28,
        payload_len,
        nexthdr,
        64,
        ipaddress.IPv6Address(src).packed,
        ipaddress.IPv6Address(dst).packed,
    )


def tcp_handshake(cli: str, srv: str, sport: int, dport: int, t0: int = 0, rtt_us: int = 1000) -> list[Pkt]:
    return [
        Pkt(cli, srv, 6, sport, dport, SYN, 64240, ts_us=t0),
        Pkt(srv, cli, 6, dport, sport, SYN | ACK, 65160, ts_us=t0 + rtt_us),
        Pkt(cli, srv, 6, sport, dport, ACK, 502, ts_us=t0 + rtt_us + 50),
    ]
