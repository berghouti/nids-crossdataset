"""Demonstration of 5-tuple (source-port) reuse with REAL Linux TCP connections on the loopback interface.

Run as root (it captures with an AF_PACKET socket on ``lo``; no interface is modified):

    python -m nids.research.port_reuse_demo --out docs/research/results/port_reuse

Scenario: a client binds one fixed source port and opens a first, benign-looking connection that exchanges a
request and a multi-segment response and is then closed by the server (FIN after packet 5, before packet 10). It
then opens ``--reuse`` further connections from the SAME source port to the same server port within a few seconds
(the server-side TIME_WAIT accepts a new SYN with a higher ISN, as Linux does). The capture is written as PCAP and
replayed through the kernel-equivalent extractor at several windows, with the kernel re-arm rule and with the
research mitigation (re-arm on every SYN without ACK after classification).
"""

from __future__ import annotations

import argparse
import json
import socket
import struct
import threading
import time
from pathlib import Path
from typing import Any

from nids.features.early import extract
from nids.features.pcap import iter_packets

SERVER_PORT = 18080
CLIENT_PORT = 40404
IDLE_US = 120_000_000


def _capture(stop: threading.Event, frames: list[tuple[float, bytes]]) -> None:
    s = socket.socket(socket.AF_PACKET, socket.SOCK_RAW, socket.ntohs(0x0003))
    s.bind(("lo", 0))
    s.settimeout(0.2)
    while not stop.is_set():
        try:
            data, addr = s.recvfrom(65535)
        except TimeoutError:
            continue
        if addr[2] == socket.PACKET_OUTGOING:  # loopback frames are seen twice (out + in): keep one copy
            continue
        frames.append((time.time(), data))
    s.close()


def _server(ready: threading.Event, n_conn: int) -> None:
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", SERVER_PORT))
    srv.listen(8)
    ready.set()
    for _ in range(n_conn):
        c, _ = srv.accept()
        c.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        c.recv(4096)
        for part in (b"HTTP/1.1 200 OK\r\n", b"Content-Length: 12\r\n\r\n", b"hello world\n"):
            c.sendall(part)
            time.sleep(0.02)  # separate segments
        c.close()  # server closes first -> server side holds TIME_WAIT, client port stays reusable
    srv.close()


def _client(n_reuse: int, gap_s: float) -> int:
    done = 0
    for i in range(1 + n_reuse):
        c = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        c.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        c.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        c.bind(("127.0.0.1", CLIENT_PORT))
        c.connect(("127.0.0.1", SERVER_PORT))
        req = b"GET / HTTP/1.1\r\n\r\n" if i == 0 else b"POST /login HTTP/1.1\r\n\r\nuser=admin&pass=guess%d" % i
        c.sendall(req)
        while c.recv(4096):
            pass
        c.close()
        done += 1
        time.sleep(gap_s)
    return done


def _write_pcap(path: Path, frames: list[tuple[float, bytes]]) -> None:
    with open(path, "wb") as fh:
        fh.write(struct.pack("<IHHiIII", 0xA1B2C3D4, 2, 4, 0, 0, 65535, 1))  # LINKTYPE_ETHERNET
        for ts, data in frames:
            sec = int(ts)
            fh.write(struct.pack("<IIII", sec, int((ts - sec) * 1e6), len(data), len(data)))
            fh.write(data)


def analyse(pcap: Path, windows: tuple[int, ...] = (5, 10, 20)) -> dict[str, Any]:
    pkts = [p for p in iter_packets(pcap) if SERVER_PORT in (p.sport, p.dport)]
    syns = sum(1 for p in pkts if p.proto == 6 and (p.flags & 0x12) == 0x02)
    out: dict[str, Any] = {"packets": len(pkts), "tcp_connections_syn": syns, "windows": {}}
    for w in windows:
        for mode, any_syn in (("kernel_rule", False), ("rearm_any_syn", True)):
            recs = list(extract(pkts, w, idle_timeout_us=IDLE_US, rearm_any_syn=any_syn))
            out["windows"][f"W{w}_{mode}"] = {"classified_flows": len(recs),
                                              "terminated": sum(r.terminated for r in recs),
                                              "packets_per_flow": [r.window_pkts for r in recs]}
    return out


def count_capture(pcap: Path, windows: tuple[int, ...] = (5, 10), sweep_every: int = 200_000) -> dict[str, Any]:
    """Cost/benefit of the mitigation on a real capture, in ONE pass: per window, flows classified under the kernel
    rule and under re-arm-on-SYN, plus the number of TCP SYN-without-ACK packets that start no classified flow."""
    from nids.features.early import flow_key
    from nids.features.flows import EarlyWindowTracker

    trackers = {(w, m): EarlyWindowTracker(w, IDLE_US, rearm_any_syn=m) for w in windows for m in (False, True)}
    counts = {k: {"classified": 0, "terminated": 0} for k in trackers}
    syns = pkts = 0
    out: list[Any] = []
    t_last = 0
    for i, p in enumerate(iter_packets(pcap)):
        pkts += 1
        syns += p.proto == 6 and (p.flags & 0x12) == 0x02
        k = flow_key(p)
        for key, tr in trackers.items():
            out.clear()
            tr.push(p, k, out)
            counts[key]["classified"] += len(out)
            counts[key]["terminated"] += sum(r.terminated for r in out)
        t_last = p.ts_us
        if i % sweep_every == 0:
            for tr in trackers.values():
                tr.sweep(t_last, [])
    res: dict[str, Any] = {"pcap": pcap.name, "packets": pkts, "tcp_syn_no_ack": syns, "windows": {}}
    for (w, m), c in counts.items():
        res["windows"][f"W{w}_{'rearm_any_syn' if m else 'kernel_rule'}"] = c
    for w in windows:
        base, mit = counts[(w, False)]["classified"], counts[(w, True)]["classified"]
        res["windows"][f"W{w}_extra_flows_with_mitigation"] = mit - base
        res["windows"][f"W{w}_extra_share"] = round((mit - base) / max(base, 1), 4)
    return res


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m nids.research.port_reuse_demo", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--reuse", type=int, default=5, help="connections reusing the source port after the first")
    ap.add_argument("--gap-s", type=float, default=1.0, help="pause between connections (well below the 120 s idle)")
    ap.add_argument("--count-pcap", type=Path, nargs="*",
                    help="instead of the demo: measure the mitigation on these real captures (no root needed)")
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    if a.count_pcap:
        allres = []
        for pc in a.count_pcap:
            r = count_capture(pc)
            allres.append(r)
            print(json.dumps(r), flush=True)
        (a.out / "mitigation_cost.json").write_text(json.dumps(allres, indent=1))
        return 0
    frames: list[tuple[float, bytes]] = []
    stop, ready = threading.Event(), threading.Event()
    cap = threading.Thread(target=_capture, args=(stop, frames), daemon=True)
    cap.start()
    time.sleep(0.3)
    srv = threading.Thread(target=_server, args=(ready, 1 + a.reuse), daemon=True)
    srv.start()
    ready.wait(5)
    n = _client(a.reuse, a.gap_s)
    srv.join(10)
    time.sleep(0.5)
    stop.set()
    cap.join(2)
    pcap = a.out / "port_reuse.pcap"
    _write_pcap(pcap, frames)
    res = {"client_connections": n, "client_port": CLIENT_PORT, "server_port": SERVER_PORT, "gap_s": a.gap_s,
           **analyse(pcap)}
    (a.out / "port_reuse.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
