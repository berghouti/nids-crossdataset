"""Streaming PCAP / pcapng reader and kernel-parity packet decoder.

Dependency-light (stdlib only; numpy is not needed here). The decoder implements EXACTLY the parsing
rules of ``kernel/headers/parsing.h`` so that packet records built from public-dataset captures in Kaggle
match what the XDP program sees on the wire:

* Ethernet, up to 2 VLAN tags (0x8100 / 0x88A8); a third tag makes the frame "non-IP" (like the kernel).
* IPv4: version 4, ihl >= 5, header within captured bytes, tot_len >= ihl*4. Non-first fragments
  (offset != 0) carry no L4 header: they are flagged and NOT fed to flows (kernel: ST_FRAGMENT, pass).
* IPv6: up to 6 extension headers (HBH / Routing / DestOpts / Fragment / AH); a longer chain is malformed.
* TCP doff >= 5 and the 20-byte header must be captured; UDP needs its 8-byte header; ICMP/ICMPv6/other: ports 0.
* l3_len = IPv4 tot_len or IPv6 payload_len + 40 (from the header, so snaplen-truncated captures still give
  the on-the-wire L3 length). Only the headers up to L4 must be captured.

Additional link types (datasets are not always plain Ethernet): Linux cooked SLL (113) and SLL2 (276),
raw IP (101, 12, 228 = IPv4, 229 = IPv6), BSD loopback NULL (0) / LOOP (108). Their link header is
stripped and the same L3/L4 rules apply. The VLAN walk is applied after SLL as well (SLL frames may keep tags).

Input files may be gzip- or xz-compressed (detected by magic bytes). Nothing is loaded whole: records are
read through a bounded buffer.

``write_pcap`` / ``write_pcapng`` are small writers used by unit tests and notebook smoke tests.
"""

from __future__ import annotations

import gzip
import ipaddress
import lzma
import socket
import struct
from collections.abc import Iterable, Iterator
from dataclasses import asdict, dataclass, field
from enum import IntEnum
from pathlib import Path
from typing import IO, BinaryIO

# ---------------------------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------------------------

LT_NULL = 0
LT_ETHERNET = 1
LT_RAW_ALT = 12  # DLT_RAW on some BSDs, found in old captures
LT_RAW = 101
LT_LOOP = 108
LT_LINUX_SLL = 113
LT_IPV4 = 228
LT_IPV6 = 229
LT_LINUX_SLL2 = 276
SUPPORTED_LINKTYPES = frozenset({LT_NULL, LT_ETHERNET, LT_RAW_ALT, LT_RAW, LT_LOOP, LT_LINUX_SLL, LT_IPV4, LT_IPV6,
                                 LT_LINUX_SLL2})

ETH_P_IP = 0x0800
ETH_P_IPV6 = 0x86DD
ETH_P_8021Q = 0x8100
ETH_P_8021AD = 0x88A8
MAX_VLAN = 2
MAX_V6_EXT = 6

IPPROTO_HOPOPTS = 0
IPPROTO_TCP = 6
IPPROTO_UDP = 17
IPPROTO_ROUTING = 43
IPPROTO_FRAGMENT = 44
IPPROTO_AH = 51
IPPROTO_DSTOPTS = 60
_V6_EXT = frozenset({IPPROTO_HOPOPTS, IPPROTO_ROUTING, IPPROTO_DSTOPTS, IPPROTO_FRAGMENT, IPPROTO_AH})

PCAP_MAGIC_US = 0xA1B2C3D4
PCAP_MAGIC_NS = 0xA1B23C4D
PCAPNG_SHB = 0x0A0D0D0A
PCAPNG_BOM = 0x1A2B3C4D
PCAPNG_IDB = 0x00000001
PCAPNG_OPB = 0x00000002  # obsolete packet block
PCAPNG_SPB = 0x00000003
PCAPNG_EPB = 0x00000006

MAX_RECORD = 256 * 1024  # larger captured lengths are treated as file corruption
_CHUNK = 1 << 20

_U16 = struct.Struct("!H")
_U32 = struct.Struct("!I")
_PORTS = struct.Struct("!HH")


class Status(IntEnum):
    OK = 0
    NON_IP = 1
    MALFORMED = 2
    FRAGMENT = 3  # non-first fragment: parsed, but skipped from flows (kernel semantics)
    UNSUPPORTED_LINKTYPE = 4


@dataclass(slots=True)
class PacketRecord:
    """One decoded packet; satisfies ``nids.features.early.PacketLike``."""

    src: str
    dst: str
    proto: int
    sport: int
    dport: int
    flags: int
    win: int
    ts_us: int
    l3_len: int
    is_v6: bool = False
    tcp_payload: bool = False  # TCP segment carries payload (from IP/TCP length fields; SEC-05)


@dataclass(slots=True)
class Frame:
    linktype: int
    ts_us: int
    caplen: int
    origlen: int
    data: memoryview | bytes


@dataclass
class CaptureStats:
    """Counters for one capture file. ``malformed`` = kernel P_ERR equivalent."""

    format: str = ""
    frames: int = 0
    bytes_captured: int = 0
    ok: int = 0
    non_ip: int = 0
    malformed: int = 0
    fragments: int = 0
    unsupported_linktype: int = 0
    snap_truncated: int = 0  # caplen < origlen (informational; still decoded if headers are present)
    no_timestamp: int = 0  # pcapng simple packet blocks (no ts): previous timestamp reused
    corrupt_records: int = 0  # unparsable record header: reading stops
    truncated_tail: int = 0  # file ended inside a record
    skipped_blocks: int = 0  # pcapng blocks that carry no packets for us
    linktypes: dict[int, int] = field(default_factory=dict)

    def as_dict(self) -> dict[str, object]:
        d = asdict(self)
        d["linktypes"] = {str(k): v for k, v in self.linktypes.items()}
        return d


# ---------------------------------------------------------------------------------------------
# Address formatting (cached: addresses repeat heavily within a capture)
# ---------------------------------------------------------------------------------------------

_ADDR_CACHE: dict[bytes, str] = {}
_ADDR_CACHE_MAX = 1 << 20


def _addr(raw: bytes) -> str:
    s = _ADDR_CACHE.get(raw)
    if s is None:
        if len(raw) == 4:
            s = socket.inet_ntop(socket.AF_INET, raw)
        else:
            # ipaddress (not inet_ntop) so formatting matches normalize_ip() used by the label joiners
            s = str(ipaddress.IPv6Address(raw))
        if len(_ADDR_CACHE) >= _ADDR_CACHE_MAX:
            _ADDR_CACHE.clear()
        _ADDR_CACHE[raw] = s
    return s


def normalize_ip(text: str) -> str:
    """Canonical text form used everywhere: dotted IPv4, compressed lowercase IPv6."""
    return str(ipaddress.ip_address(text.strip()))


# ---------------------------------------------------------------------------------------------
# Decoder (kernel parity)
# ---------------------------------------------------------------------------------------------

_SHORT = "short"  # L4 header not fully present (fragment-aware callers treat this as a fragment)


def _parse_l4(buf: memoryview | bytes, l4: int, end: int, proto: int, l3_len: int,
              l3hdr: int) -> tuple[int, int, int, int, bool] | str | None:
    """Return (sport, dport, flags, win, tcp_payload), _SHORT if the L4 header is cut off, or None if
    malformed (kernel parse_l4)."""
    if proto == IPPROTO_TCP:
        if l4 + 20 > end:
            return _SHORT
        doff = buf[l4 + 12] >> 4
        if doff < 5:
            return None
        sport, dport = _PORTS.unpack_from(buf, l4)
        return sport, dport, buf[l4 + 13], _U16.unpack_from(buf, l4 + 14)[0], l3_len > l3hdr + doff * 4
    if proto == IPPROTO_UDP:
        if l4 + 8 > end:
            return _SHORT
        sport, dport = _PORTS.unpack_from(buf, l4)
        return sport, dport, 0, 0, False
    return 0, 0, 0, 0, False


def _l4_result(l4: tuple[int, int, int, int, bool] | str | None, frag: bool, src: str, dst: str, proto: int,
               ts_us: int, l3_len: int, v6: bool) -> tuple[Status, PacketRecord | None]:
    if l4 is None or (l4 == _SHORT and not frag):
        return Status.MALFORMED, None
    if isinstance(l4, str):  # first fragment whose L4 header is split across fragments (SEC-04)
        return Status.FRAGMENT, PacketRecord(src, dst, proto, 0, 0, 0, 0, ts_us, l3_len, v6)
    return Status.OK, PacketRecord(src, dst, proto, l4[0], l4[1], l4[2], l4[3], ts_us, l3_len, v6, l4[4])


_V4_MAPPED_PREFIX = b"\x00" * 10 + b"\xff\xff"


def _decode_ipv4(buf: memoryview | bytes, off: int, end: int, ts_us: int,
                 wire_end: int) -> tuple[Status, PacketRecord | None]:
    if off + 20 > end:
        return Status.MALFORMED, None
    b0 = buf[off]
    ihl = b0 & 0x0F
    if (b0 >> 4) != 4 or ihl < 5:
        return Status.MALFORMED, None
    ihl_b = ihl * 4
    if off + ihl_b > end:
        return Status.MALFORMED, None
    l3_len = _U16.unpack_from(buf, off + 2)[0]
    if l3_len < ihl_b:
        return Status.MALFORMED, None
    if off + l3_len > wire_end:  # SEC-07: length field larger than the frame on the wire
        return Status.MALFORMED, None
    proto = buf[off + 9]
    src = _addr(bytes(buf[off + 12:off + 16]))
    dst = _addr(bytes(buf[off + 16:off + 20]))
    frag_off = _U16.unpack_from(buf, off + 6)[0]
    if frag_off & 0x1FFF:
        return Status.FRAGMENT, PacketRecord(src, dst, proto, 0, 0, 0, 0, ts_us, l3_len, False)
    l4 = _parse_l4(buf, off + ihl_b, end, proto, l3_len, ihl_b)
    return _l4_result(l4, bool(frag_off & 0x3FFF), src, dst, proto, ts_us, l3_len, False)


def _decode_ipv6(buf: memoryview | bytes, off: int, end: int, ts_us: int,
                 wire_end: int) -> tuple[Status, PacketRecord | None]:
    if off + 40 > end:
        return Status.MALFORMED, None
    if (buf[off] >> 4) != 6:
        return Status.MALFORMED, None
    l3_len = _U16.unpack_from(buf, off + 4)[0] + 40
    if off + l3_len > wire_end:  # SEC-07
        return Status.MALFORMED, None
    raw_src, raw_dst = bytes(buf[off + 8:off + 24]), bytes(buf[off + 24:off + 40])
    if raw_src.startswith(_V4_MAPPED_PREFIX) or raw_dst.startswith(_V4_MAPPED_PREFIX):
        return Status.MALFORMED, None  # SEC-16: v4-mapped addresses are never valid on the wire
    nexthdr = buf[off + 6]
    src = _addr(raw_src)
    dst = _addr(raw_dst)
    cur = off + 40
    hdr = 40
    frag = False
    for _ in range(MAX_V6_EXT):
        if nexthdr in (IPPROTO_HOPOPTS, IPPROTO_ROUTING, IPPROTO_DSTOPTS):
            if cur + 2 > end:
                return Status.MALFORMED, None
            nexthdr, hlen = buf[cur], buf[cur + 1]
            cur += (hlen + 1) * 8
            hdr += (hlen + 1) * 8
        elif nexthdr == IPPROTO_FRAGMENT:
            if cur + 8 > end:
                return Status.MALFORMED, None
            nexthdr = buf[cur]
            frag = True
            cur += 8
            hdr += 8
            if ((buf[cur - 6] << 8) | buf[cur - 5]) & 0xFFF8:
                # SEC-03: a non-first fragment carries data, not headers: stop the walk here.
                return Status.FRAGMENT, PacketRecord(src, dst, nexthdr, 0, 0, 0, 0, ts_us, l3_len, True)
        elif nexthdr == IPPROTO_AH:
            if cur + 2 > end:
                return Status.MALFORMED, None
            nexthdr, hlen = buf[cur], buf[cur + 1]
            cur += (hlen + 2) * 4
            hdr += (hlen + 2) * 4
        else:
            break
    if nexthdr in _V6_EXT:
        return Status.MALFORMED, None
    if cur > end:
        return Status.MALFORMED, None
    l4 = _parse_l4(buf, cur, end, nexthdr, l3_len, hdr)
    return _l4_result(l4, frag, src, dst, nexthdr, ts_us, l3_len, True)


def _decode_l3(buf: memoryview | bytes, off: int, end: int, ethertype: int, ts_us: int,
               wire_end: int) -> tuple[Status, PacketRecord | None]:
    if ethertype == ETH_P_IP:
        return _decode_ipv4(buf, off, end, ts_us, wire_end)
    if ethertype == ETH_P_IPV6:
        return _decode_ipv6(buf, off, end, ts_us, wire_end)
    return Status.NON_IP, None


def _vlan_walk(buf: memoryview | bytes, off: int, end: int, ethertype: int) -> tuple[int, int] | None:
    for _ in range(MAX_VLAN):
        if ethertype not in (ETH_P_8021Q, ETH_P_8021AD):
            break
        if off + 4 > end:
            return None
        ethertype = _U16.unpack_from(buf, off + 2)[0]
        off += 4
    return off, ethertype


def decode(buf: memoryview | bytes, linktype: int, ts_us: int, truncated: int = 0) -> tuple[Status, PacketRecord | None]:
    """Decode one captured frame. Returns (status, record); record is set for OK and FRAGMENT.

    `truncated` = origlen - caplen (snaplen cut): IP length fields are checked against the length the
    frame had on the wire, exactly like the kernel which always sees the whole frame."""
    end = len(buf)
    if linktype == LT_ETHERNET:
        if end < 14:
            return Status.MALFORMED, None
        walked = _vlan_walk(buf, 14, end, _U16.unpack_from(buf, 12)[0])
    elif linktype == LT_LINUX_SLL:
        if end < 16:
            return Status.MALFORMED, None
        walked = _vlan_walk(buf, 16, end, _U16.unpack_from(buf, 14)[0])
    elif linktype == LT_LINUX_SLL2:
        if end < 20:
            return Status.MALFORMED, None
        walked = _vlan_walk(buf, 20, end, _U16.unpack_from(buf, 0)[0])
    elif linktype in (LT_RAW, LT_RAW_ALT, LT_IPV4, LT_IPV6):
        if end < 1:
            return Status.MALFORMED, None
        if linktype == LT_IPV4:
            et = ETH_P_IP
        elif linktype == LT_IPV6:
            et = ETH_P_IPV6
        else:
            ver = buf[0] >> 4
            et = ETH_P_IP if ver == 4 else ETH_P_IPV6 if ver == 6 else 0
        walked = (0, et)
    elif linktype in (LT_NULL, LT_LOOP):
        if end < 4:
            return Status.MALFORMED, None
        fam = struct.unpack_from("<I", buf, 0)[0]
        if linktype == LT_LOOP or fam > 0xFFFF:  # LOOP is always network order; NULL is writer-host order
            fam = struct.unpack_from(">I", buf, 0)[0]
        et = ETH_P_IP if fam == 2 else ETH_P_IPV6 if fam in (10, 24, 28, 30) else 0
        walked = (4, et)
    else:
        return Status.UNSUPPORTED_LINKTYPE, None
    if walked is None:
        return Status.MALFORMED, None
    return _decode_l3(buf, walked[0], end, walked[1], ts_us, end + max(0, truncated))


# ---------------------------------------------------------------------------------------------
# Streaming readers
# ---------------------------------------------------------------------------------------------

def open_maybe_compressed(path: str | Path) -> BinaryIO:
    """Open a capture file, transparently decompressing gzip / xz (detected by magic bytes)."""
    raw = open(path, "rb")  # noqa: SIM115 - returned to caller
    head = raw.read(6)
    raw.seek(0)
    if head[:2] == b"\x1f\x8b":
        raw.close()
        return gzip.open(path, "rb")  # type: ignore[return-value]
    if head[:6] == b"\xfd7zXZ\x00":
        raw.close()
        return lzma.open(path, "rb")  # type: ignore[return-value]
    return raw


class _Buffer:
    """Bounded read-ahead buffer over a binary stream."""

    def __init__(self, f: IO[bytes], chunk: int = _CHUNK) -> None:
        self.f = f
        self.chunk = chunk
        self.buf = b""
        self.mv = memoryview(self.buf)
        self.pos = 0
        self.eof = False

    def need(self, n: int) -> bool:
        if len(self.buf) - self.pos >= n:
            return True
        if self.eof:
            return False
        rest = self.buf[self.pos:]
        parts = [rest]
        have = len(rest)
        while have < n or have < self.chunk:
            data = self.f.read(max(self.chunk, n - have))
            if not data:
                self.eof = True
                break
            parts.append(data)
            have += len(data)
        self.buf = b"".join(parts)
        self.mv = memoryview(self.buf)
        self.pos = 0
        return len(self.buf) >= n

    @property
    def remaining(self) -> int:
        return len(self.buf) - self.pos


def _ts_converter(tsresol: int, tsoffset_s: int) -> tuple[int, int, int]:
    """Return (mode, factor, offset_us). mode 0: raw*factor; 1: raw//factor; 2: (raw*1e6)>>factor."""
    off = tsoffset_s * 1_000_000
    if tsresol & 0x80:
        return 2, tsresol & 0x7F, off
    if tsresol <= 6:
        return 0, 10 ** (6 - tsresol), off
    return 1, 10 ** (tsresol - 6), off


def _conv(conv: tuple[int, int, int], raw: int) -> int:
    mode, factor, off = conv
    if mode == 0:
        return raw * factor + off
    if mode == 1:
        return raw // factor + off
    return ((raw * 1_000_000) >> factor) + off


def _iter_pcap(b: _Buffer, stats: CaptureStats) -> Iterator[Frame]:
    magic_le = struct.unpack_from("<I", b.buf, 0)[0]
    if magic_le in (PCAP_MAGIC_US, PCAP_MAGIC_NS):
        endian = "<"
        magic = magic_le
    else:
        endian = ">"
        magic = struct.unpack_from(">I", b.buf, 0)[0]
    ns = magic == PCAP_MAGIC_NS
    stats.format = f"pcap-{'ns' if ns else 'us'}-{'le' if endian == '<' else 'be'}"
    linktype = struct.unpack_from(endian + "I", b.buf, 20)[0] & 0xFFFF
    b.pos = 24
    hdr = struct.Struct(endian + "IIII")
    while True:
        if not b.need(16):
            if b.remaining:
                stats.truncated_tail += 1
            return
        sec, frac, incl, orig = hdr.unpack_from(b.buf, b.pos)
        if incl > MAX_RECORD:
            stats.corrupt_records += 1
            return
        if not b.need(16 + incl):
            stats.truncated_tail += 1
            return
        start = b.pos + 16
        b.pos = start + incl
        ts_us = sec * 1_000_000 + (frac // 1000 if ns else frac)
        yield Frame(linktype, ts_us, incl, orig, b.mv[start:start + incl])


def _parse_idb_options(buf: bytes | memoryview, start: int, stop: int, endian: str) -> tuple[int, int]:
    tsresol, tsoffset = 6, 0
    opt = struct.Struct(endian + "HH")
    pos = start
    while pos + 4 <= stop:
        code, ln = opt.unpack_from(buf, pos)
        pos += 4
        if code == 0:
            break
        if code == 9 and ln >= 1:
            tsresol = buf[pos]
        elif code == 14 and ln == 8:
            tsoffset = struct.unpack_from(endian + "q", buf, pos)[0]
        pos += (ln + 3) & ~3
    return tsresol, tsoffset


def _iter_pcapng(b: _Buffer, stats: CaptureStats) -> Iterator[Frame]:
    stats.format = "pcapng"
    endian = "<"
    ifaces: list[tuple[int, int, tuple[int, int, int]]] = []  # (linktype, snaplen, ts converter)
    last_ts = 0
    while True:
        if not b.need(12):
            if b.remaining:
                stats.truncated_tail += 1
            return
        btype = struct.unpack_from(endian + "I", b.buf, b.pos)[0]
        if btype == PCAPNG_SHB:
            bom_le = struct.unpack_from("<I", b.buf, b.pos + 8)[0]
            endian = "<" if bom_le == PCAPNG_BOM else ">"
            if struct.unpack_from(endian + "I", b.buf, b.pos + 8)[0] != PCAPNG_BOM:
                stats.corrupt_records += 1
                return
            ifaces = []
        total = struct.unpack_from(endian + "I", b.buf, b.pos + 4)[0]
        if total < 12 or total % 4 or total > MAX_RECORD + 4096:
            stats.corrupt_records += 1
            return
        if not b.need(total):
            stats.truncated_tail += 1
            return
        p = b.pos
        b.pos += total
        buf = b.buf
        if btype == PCAPNG_IDB:
            lt, _res, snap = struct.unpack_from(endian + "HHI", buf, p + 8)
            tsresol, tsoff = _parse_idb_options(buf, p + 16, p + total - 4, endian)
            ifaces.append((lt, snap, _ts_converter(tsresol, tsoff)))
        elif btype in (PCAPNG_EPB, PCAPNG_OPB):
            if btype == PCAPNG_EPB:
                iface, hi, lo, cap, orig = struct.unpack_from(endian + "IIIII", buf, p + 8)
            else:
                iface, _drops, hi, lo, cap, orig = struct.unpack_from(endian + "HHIIII", buf, p + 8)
            if iface >= len(ifaces) or 28 + cap > total - 4:
                stats.corrupt_records += 1
                continue
            lt, _snap, conv = ifaces[iface]
            last_ts = _conv(conv, (hi << 32) | lo)
            yield Frame(lt, last_ts, cap, orig, b.mv[p + 28:p + 28 + cap])
        elif btype == PCAPNG_SPB:
            if not ifaces:
                stats.corrupt_records += 1
                continue
            orig = struct.unpack_from(endian + "I", buf, p + 8)[0]
            lt, snap, _conv_unused = ifaces[0]
            cap = min(orig, total - 16)
            if snap:
                cap = min(cap, snap)
            stats.no_timestamp += 1
            yield Frame(lt, last_ts, cap, orig, b.mv[p + 12:p + 12 + cap])
        elif btype != PCAPNG_SHB:
            stats.skipped_blocks += 1


def iter_frames(path: str | Path, stats: CaptureStats | None = None, chunk: int = _CHUNK) -> Iterator[Frame]:
    """Stream link-layer frames from a pcap / pcapng file (optionally gzip/xz compressed)."""
    st = stats if stats is not None else CaptureStats()
    with open_maybe_compressed(path) as f:
        b = _Buffer(f, chunk)
        if not b.need(4):
            st.format = "empty"
            return
        magic = struct.unpack_from("<I", b.buf, 0)[0]
        if magic == PCAPNG_SHB:
            gen = _iter_pcapng(b, st)
        elif magic in (PCAP_MAGIC_US, PCAP_MAGIC_NS) or struct.unpack_from(">I", b.buf, 0)[0] in (PCAP_MAGIC_US,
                                                                                               PCAP_MAGIC_NS):
            if not b.need(24):
                st.truncated_tail += 1
                return
            gen = _iter_pcap(b, st)
        else:
            raise ValueError(f"{path}: not a pcap/pcapng file (magic {magic:#010x})")
        for fr in gen:
            st.frames += 1
            st.bytes_captured += fr.caplen
            st.linktypes[fr.linktype] = st.linktypes.get(fr.linktype, 0) + 1
            if fr.caplen < fr.origlen:
                st.snap_truncated += 1
            yield fr


def iter_packets(path: str | Path, stats: CaptureStats | None = None, include_fragments: bool = False,
                 chunk: int = _CHUNK) -> Iterator[PacketRecord]:
    """Decode every frame; yield flow-eligible packets (kernel P_OK and not a non-first fragment)."""
    st = stats if stats is not None else CaptureStats()
    for fr in iter_frames(path, st, chunk):
        status, rec = decode(fr.data, fr.linktype, fr.ts_us, fr.origlen - fr.caplen)
        if status is Status.OK:
            st.ok += 1
            assert rec is not None
            yield rec
        elif status is Status.FRAGMENT:
            st.fragments += 1
            if include_fragments and rec is not None:
                yield rec
        elif status is Status.NON_IP:
            st.non_ip += 1
        elif status is Status.MALFORMED:
            st.malformed += 1
        else:
            st.unsupported_linktype += 1


# ---------------------------------------------------------------------------------------------
# Writers (tests / smoke runs)
# ---------------------------------------------------------------------------------------------

def _open_out(path: str | Path, gz: bool) -> BinaryIO:
    if gz:
        return gzip.open(path, "wb")  # type: ignore[return-value]
    return open(path, "wb")  # noqa: SIM115


def write_pcap(path: str | Path, frames: Iterable[tuple[int, bytes]], linktype: int = LT_ETHERNET,
               nanosecond: bool = False, big_endian: bool = False, snaplen: int = 65535, gz: bool = False) -> None:
    """Write classic pcap. ``frames`` = (ts_us, frame bytes); frames longer than snaplen are truncated."""
    e = ">" if big_endian else "<"
    with _open_out(path, gz) as f:
        f.write(struct.pack(e + "IHHiIII", PCAP_MAGIC_NS if nanosecond else PCAP_MAGIC_US, 2, 4, 0, 0, snaplen,
                            linktype))
        for ts_us, data in frames:
            cap = data[:snaplen]
            frac = (ts_us % 1_000_000) * (1000 if nanosecond else 1)
            f.write(struct.pack(e + "IIII", ts_us // 1_000_000, frac, len(cap), len(data)))
            f.write(cap)


def _pad4(b: bytes) -> bytes:
    return b + b"\x00" * (-len(b) % 4)


def write_pcapng(path: str | Path, frames: Iterable[tuple[int, bytes]], linktype: int = LT_ETHERNET,
                 tsresol: int = 6, tsoffset_s: int = 0, big_endian: bool = False, snaplen: int = 0,
                 simple_blocks: bool = False, gz: bool = False) -> None:
    """Write pcapng with one interface. Timestamps are rounded up to the interface resolution so
    that decoding returns ``ts_us`` exactly whenever the resolution is at least 1 us."""
    e = ">" if big_endian else "<"

    def block(btype: int, body: bytes) -> bytes:
        body = _pad4(body)
        tot = 12 + len(body)
        return struct.pack(e + "II", btype, tot) + body + struct.pack(e + "I", tot)

    opts = b""
    if tsresol != 6:
        opts += struct.pack(e + "HH", 9, 1) + _pad4(bytes([tsresol]))
    if tsoffset_s:
        opts += struct.pack(e + "HHq", 14, 8, tsoffset_s)
    if opts:
        opts += struct.pack(e + "HH", 0, 0)
    with _open_out(path, gz) as f:
        f.write(block(PCAPNG_SHB, struct.pack(e + "IHHq", PCAPNG_BOM, 1, 0, -1)))
        f.write(block(PCAPNG_IDB, struct.pack(e + "HHI", linktype, 0, snaplen) + opts))
        for ts_us, data in frames:
            cap = data[:snaplen] if snaplen else data
            if simple_blocks:
                f.write(block(PCAPNG_SPB, struct.pack(e + "I", len(data)) + cap))
                continue
            t = ts_us - tsoffset_s * 1_000_000
            if tsresol & 0x80:
                raw = -(-(t << (tsresol & 0x7F)) // 1_000_000)
            elif tsresol <= 6:
                raw = t // 10 ** (6 - tsresol)
            else:
                raw = t * 10 ** (tsresol - 6)
            f.write(block(PCAPNG_EPB, struct.pack(e + "IIIII", 0, raw >> 32, raw & 0xFFFFFFFF, len(cap), len(data))
                          + cap))
