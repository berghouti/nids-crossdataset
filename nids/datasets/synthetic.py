"""Synthetic CIC-style dataset for SMOKE TESTS of notebooks 03-05 (no detection value whatsoever).

Writes two capture "days" (pcap) plus a CICFlowMeter-style label CSV whose timestamps are local time
(UTC - ``tz_hours``) with 24 h clock, so the clock-offset calibration path is exercised. Traffic: benign HTTP/DNS
clients, one attacker doing a SYN port scan and FTP brute force.
"""

from __future__ import annotations

import calendar
import random
import time
from pathlib import Path

from nids.features.pcap import write_pcap
from nids.testing.packets import ACK, FIN, PSH, RST, SYN, Pkt

US = 1_000_000


def _tcp_session(cli: str, srv: str, sport: int, dport: int, t: int, rng: random.Random, n_data: int) -> list[Pkt]:
    pk = [Pkt(cli, srv, 6, sport, dport, SYN, 64240, ts_us=t), Pkt(srv, cli, 6, dport, sport, SYN | ACK, 65160,
                                                                     ts_us=t + 800),
          Pkt(cli, srv, 6, sport, dport, ACK, 502, ts_us=t + 900)]
    t += 900
    for _ in range(n_data):
        t += rng.randrange(200, 50_000)
        if rng.random() < 0.5:
            pk.append(Pkt(cli, srv, 6, sport, dport, PSH | ACK, 502, payload=rng.randrange(50, 600), ts_us=t))
        else:
            pk.append(Pkt(srv, cli, 6, dport, sport, ACK, 509, payload=rng.randrange(200, 1400), ts_us=t))
    pk.append(Pkt(cli, srv, 6, sport, dport, FIN | ACK, 502, ts_us=t + 1000))
    pk.append(Pkt(srv, cli, 6, dport, sport, FIN | ACK, 509, ts_us=t + 1500))
    return pk


def make_synthetic_dataset(root: str | Path, seed: int = 1337, tz_hours: int = 3, flows_per_day: int = 300,
                           days: tuple[tuple[int, int, int], ...] = ((2017, 7, 4), (2017, 7, 5))) -> dict[str, object]:
    rng = random.Random(seed)
    root = Path(root)
    (root / "pcap").mkdir(parents=True, exist_ok=True)
    (root / "labels").mkdir(parents=True, exist_ok=True)
    rows: list[str] = []
    caps = []
    for y, m, d in days:
        t_day = calendar.timegm((y, m, d, 12, 0, 0, 0, 0, 0)) * US
        flows: list[tuple[list[Pkt], str]] = []
        for i in range(flows_per_day):
            t = t_day + rng.randrange(0, 3600 * US)
            kind = rng.random()
            cli = f"192.168.10.{rng.randrange(2, 60)}"
            if kind < 0.55:
                flows.append((_tcp_session(cli, "10.20.0.80", rng.randrange(32768, 61000), 80, t, rng,
                                           rng.randrange(1, 15)), "BENIGN"))
            elif kind < 0.75:
                sp = rng.randrange(32768, 61000)
                flows.append(([Pkt(cli, "10.20.0.53", 17, sp, 53, payload=30, ts_us=t),
                               Pkt("10.20.0.53", cli, 17, 53, sp, payload=90, ts_us=t + 300)], "BENIGN"))
            elif kind < 0.9:
                port = rng.randrange(1, 1024)
                sp = rng.randrange(40000, 41000)
                flows.append(([Pkt("172.16.0.1", "192.168.10.50", 6, sp, port, SYN, 1024, ts_us=t),
                               Pkt("192.168.10.50", "172.16.0.1", 6, port, sp, RST | ACK, 0, ts_us=t + 150)],
                              "PortScan"))
            else:
                flows.append((_tcp_session("172.16.0.1", "192.168.10.50", 50000 + i, 21, t, rng, 4), "FTP-Patator"))
        pkts = sorted((p for f, _ in flows for p in f), key=lambda p: p.ts_us)
        cap = root / "pcap" / f"{y:04d}-{m:02d}-{d:02d}.pcap"
        write_pcap(cap, [(p.ts_us, p.to_bytes()) for p in pkts])
        caps.append(str(cap))
        for f, label in flows:
            p0 = f[0]
            local = (p0.ts_us - tz_hours * 3600 * US) // US
            ts = time.strftime("%d/%m/%Y %H:%M:%S", time.gmtime(local))
            dur = f[-1].ts_us - p0.ts_us
            # CSV written from the responder side for half of the rows (direction swap)
            if rng.random() < 0.5:
                rows.append(f"{p0.dst},{p0.dport},{p0.src},{p0.sport},{p0.proto},{ts},{dur},{label}")
            else:
                rows.append(f"{p0.src},{p0.sport},{p0.dst},{p0.dport},{p0.proto},{ts},{dur},{label}")
    csv = root / "labels" / "synthetic_flows.csv"
    csv.write_text(" Source IP, Source Port, Destination IP, Destination Port, Protocol, Timestamp, Flow Duration, Label\n"
                   + "\n".join(rows) + "\n")
    return {"captures": caps, "labels": [str(csv)], "tz_hours": tz_hours, "rows": len(rows)}
