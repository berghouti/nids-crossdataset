"""Re-label already-extracted CSE-CIC-IDS2018 feature tables with the CORRECTED labelling rules of Liu, Engelen et al.
(IEEE CNS 2022, "Error Prevalence in NIDS datasets: A Case Study on CIC-IDS-2017 and CSE-CIC-IDS-2018").

The rules below are transcribed from the authors' labelling notebook (``CICIDS2018_labelling_fixed_CICFlowMeter``,
https://github.com/GintsEngelen/CNS2022_Code). They are predicates on a flow: start-time window (absolute UTC, so no
clock calibration is needed), initiator/responder address lists, responder port, and a few per-flow quantities.
They are applied IN ORDER, later rules overwriting earlier ones, exactly as in the notebook; flows no rule matches are
benign. Labels ending in ``- Attempted`` follow the taxonomy's ``attempted_policy`` (default: unknown = excluded).

Per-flow quantities and how they map to our ``flows`` table (CICFlowMeter name -> ours):

* Flow Duration, Total Fwd Packet, Protocol, Src/Dst Port -> ``duration_us``, ``fwd_pkts``, ``id_proto``,
  ``id_init_port``/``id_resp_port``: exact equivalents.
* Total Length of Fwd/Bwd Packet == 0 (no payload in that direction) -> APPROXIMATED: no packet in that direction, or
  its largest packet is header-only (``fwd_len_max``/``bwd_len_max`` <= IP + maximal L4 header: TCP 20+60 is
  possible but Linux/Windows stacks send <= 60 B header-only packets, the default ``tcp_hdr_max``; UDP/ICMP 20+8).
  Exact when the table has ``fwd_payload_bytes``/``bwd_payload_bytes`` columns.
* Fwd/Bwd RST Flags -> APPROXIMATED by ``rst_cnt`` (our table does not split RST by direction).

Only the label columns change; features, ``flow_uid`` and row order are kept. Early-window tables take the label of
the full flow with the same ``flow_uid``; an early row that matches a rule's time/address/port condition but has no
full-flow counterpart is labelled unknown. The input directory is never modified.

    python -m nids.datasets.cse2018_cns2022 --features D:/cse2018/features/cse_cic_ids2018 \\
        --out D:/cse2018/features_cns2022/cse_cic_ids2018
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import numpy.typing as npt

from nids.datasets.taxonomy import Taxonomy

REPO = Path(__file__).resolve().parents[2]
DATASET = "cse_cic_ids2018"
DEFAULT_TABLES = ("early_w1", "early_w5", "early_w10", "flows")
LABEL_COLS = ("label_raw", "label", "label_source", "label_matched")
FLOW_COLS = ["flow_uid", "id_proto", "id_init_addr", "id_init_port", "id_resp_addr", "id_resp_port", "first_ts_us",
             "duration_us", "fwd_pkts", "bwd_pkts", "fwd_len_max", "bwd_len_max", "rst_cnt", "label"]
EARLY_COLS = ["flow_uid", "id_proto", "id_init_addr", "id_init_port", "id_resp_addr", "id_resp_port", "first_ts_us",
              "label"]
S = 10**9  # ns per second

Cols = dict[str, npt.NDArray[Any]]
Pred = Callable[[Cols], npt.NDArray[np.bool_]]

DDOS_BOTS = ["18.218.115.60", "18.219.9.1", "18.219.32.43", "18.218.55.126", "52.14.136.135", "18.219.5.43",
             "18.216.200.189", "18.218.229.235", "18.218.11.51", "18.216.24.42"]
V25, V28 = ["172.31.69.25"], ["172.31.69.28"]
ARES = "18.219.211.138"
DROPBOX_28 = ["162.125.3.1", "162.125.3.5", "162.125.3.6", "162.125.248.1", "162.125.18.133"]
ARTEFACT_28 = ["104.16.100.29", "104.16.99.29", "52.84.128.3", "52.85.101.236", "52.85.131.81", "52.85.95.206"]
DROPBOX_01 = ["162.125.3.1", "162.125.3.6", "162.125.248.1", "162.125.18.133"]
ARTEFACT_01 = ["104.16.100.29", "13.32.168.125", "52.85.112.72"]
NMAP_28 = ["172.31.69.1", "172.31.69.10", "172.31.69.11", "172.31.69.12", "172.31.69.13", "172.31.69.14",
           "172.31.69.16", "172.31.69.17", "172.31.69.19", "172.31.69.20", "172.31.69.23", "172.31.69.4",
           "172.31.69.5", "172.31.69.6", "172.31.69.8", "172.31.69.9", "172.31.69.7", "172.31.69.22",
           "172.31.69.15", "172.31.69.21", "172.31.69.18"]
NMAP_01 = ["172.31.69.1", "172.31.69.11", "172.31.69.12", "172.31.69.16", "172.31.69.8", "172.31.69.9",
           "172.31.69.10", "172.31.69.14", "172.31.69.4", "172.31.69.5", "172.31.69.6", "172.31.69.17",
           "172.31.69.20", "172.31.69.23", "172.31.69.24", "172.31.69.19", "172.31.69.7", "172.31.69.15",
           "172.31.69.18", "172.31.69.22", "172.31.69.21"]


@dataclass(frozen=True)
class Rule:
    label: str  # CNS2022 label string
    category: str  # our taxonomy category of the attack (attempted handled by policy)
    start_ns: int
    end_ns: int
    src: tuple[str, ...] | None = None  # initiator addresses
    dst: tuple[str, ...] | None = None  # responder addresses
    dports: tuple[int, ...] | None = None
    payload: bool = False  # notebook payload_filter: Total Length of Fwd Packet == 0
    where: Pred | None = field(default=None, compare=False)  # feature-dependent filter (notebook additional_filters)
    base: Pred | None = field(default=None, compare=False)  # address filter not expressible by src/dst lists

    @property
    def attempted(self) -> bool:
        return self.label.endswith("- Attempted")


def _r(label: str, cat: str, start: int, end: int, src: list[str] | None = None, dst: list[str] | None = None,
       dports: list[int] | None = None, payload: bool = False, where: Pred | None = None,
       base: Pred | None = None) -> Rule:
    return Rule(label, cat, start, end, tuple(src) if src else None, tuple(dst) if dst else None,
                tuple(dports) if dports else None, payload, where, base)


def _ares(c: Cols) -> npt.NDArray[np.bool_]:
    return np.asarray((c["src"] == ARES) | (c["dst"] == ARES))


# Order = notebook order (later rules overwrite earlier ones). Times: notebook values, ns since the epoch (UTC).
RULES: list[Rule] = [
    # Wednesday 14-02-2018
    _r("FTP-BruteForce - Attempted", "bruteforce", 1518618806 * S, 1518624631 * S, ["18.221.219.4"], V25),
    _r("FTP-BruteForce - Attempted", "bruteforce", 1518631281199541000, 1518631281502585000, ["13.58.98.64"], V25,
       [21]),
    _r("SSH-BruteForce", "bruteforce", 1518631310 * S, 1518636750 * S, ["13.58.98.64"], V25, [22]),
    _r("SSH-BruteForce - Attempted", "bruteforce", 1518631310 * S, 1518636750 * S, ["13.58.98.64"], V25, [22],
       payload=True),
    # Thursday 15-02-2018
    _r("DoS GoldenEye", "dos", 1518701262 * S, 1518703905 * S, ["18.219.211.138"], V25,
       where=lambda c: (c["fwd_rst"] == 0) | (c["dur"] >= 5050000)),
    _r("DoS GoldenEye - Attempted", "dos", 1518701262 * S, 1518703905 * S, ["18.219.211.138"], V25,
       where=lambda c: (c["fwd_rst"] > 0) & (c["dur"] < 5050000)),
    _r("DoS GoldenEye - Attempted", "dos", 1518701262 * S, 1518703905 * S, ["18.219.211.138"], V25,
       where=lambda c: (c["bwd_rst"] == 1) & c["bwd_pay0"] & (c["dur"] > 100000000)),
    _r("DoS GoldenEye - Attempted", "dos", 1518701262 * S, 1518703905 * S, ["18.219.211.138"], V25, payload=True),
    _r("DoS Slowloris", "dos", 1518706812 * S, 1518709321 * S, ["18.217.165.70"], V25),
    _r("DoS Slowloris - Attempted", "dos", 1518706812 * S, 1518709321 * S, ["18.217.165.70"], V25, payload=True),
    # Friday 16-02-2018 (the scheduled "DoS-SlowHTTPTest" window contains only failed FTP-Patator traffic)
    _r("FTP-BruteForce - Attempted", "bruteforce", 1518790334 * S, 1518793513 * S, ["13.59.126.31"], V25),
    _r("DoS Hulk", "dos", 1518803127 * S, 1518803903 * S, ["18.219.193.20"], V25),
    _r("DoS Hulk - Attempted", "dos", 1518803127 * S, 1518803903 * S, ["18.219.193.20"], V25, payload=True),
    # Tuesday 20-02-2018
    _r("DDoS-LOIC-HTTP", "ddos", 1519136034 * S, 1519139809 * S, DDOS_BOTS, V25, where=lambda c: c["proto"] == 6),
    _r("DDoS-LOIC-HTTP - Attempted", "ddos", 1519136034 * S, 1519139809 * S, DDOS_BOTS, V25, payload=True,
       where=lambda c: c["proto"] == 6),
    _r("DDoS-LOIC-UDP", "ddos", 1519146857 * S, 1519147756 * S, DDOS_BOTS, V25, where=lambda c: c["proto"] == 17),
    _r("DDoS-LOIC-UDP - Attempted", "ddos", 1519146857 * S, 1519147756 * S, DDOS_BOTS, V25, payload=True,
       where=lambda c: c["proto"] == 17),
    _r("DDoS-LOIC-UDP - Attempted", "ddos", 1519146857 * S, 1519147756 * S, V25, DDOS_BOTS,
       where=lambda c: c["proto"] == 1),
    # Wednesday 21-02-2018
    _r("DDoS-LOIC-UDP", "ddos", 1519222131 * S, 1519224219 * S, DDOS_BOTS, V28, where=lambda c: c["proto"] == 17),
    _r("DDoS-LOIC-UDP - Attempted", "ddos", 1519222131 * S, 1519224219 * S, DDOS_BOTS, V28, payload=True,
       where=lambda c: c["proto"] == 17),
    _r("DDoS-LOIC-UDP - Attempted", "ddos", 1519222131 * S, 1519224219 * S, V28, DDOS_BOTS,
       where=lambda c: c["proto"] == 1),
    _r("DDoS-HOIC", "ddos", 1519236668 * S, 1519239955 * S, DDOS_BOTS, V28, where=lambda c: c["proto"] == 6),
    _r("DDoS-HOIC - Attempted", "ddos", 1519236668 * S, 1519239955 * S, DDOS_BOTS, V28, payload=True,
       where=lambda c: c["proto"] == 6),
    # Thursday 22-02-2018
    _r("Web Attack - SQL", "web_attack", 1519330590418906000, 1519331276022793000, ["18.218.115.60"], V28,
       where=lambda c: ~c["fwd_pay0"] & ~c["bwd_pay0"]),
    _r("Web Attack - SQL - Attempted", "web_attack", 1519330470169342000, 1519330498599986000, ["18.218.115.60"],
       V28),
    _r("Web Attack - SQL - Attempted", "web_attack", 1519330590418906000, 1519331276022793000, ["18.218.115.60"],
       V28, payload=True),
    _r("Web Attack - XSS", "web_attack", 1519321899783923000, 1519324181827037000, ["18.218.115.60"], V28,
       where=lambda c: ~np.isin(c["sport"], [63782, 64144])),
    _r("Web Attack - XSS - Attempted", "web_attack", 1519321899783923000, 1519324181827037000, ["18.218.115.60"],
       V28, where=lambda c: c["sport"] == 63782),
    _r("Web Attack - XSS - Attempted", "web_attack", 1519321899783923000, 1519324181827037000, ["18.218.115.60"],
       V28, where=lambda c: c["sport"] == 64144),
    _r("Web Attack - XSS - Attempted", "web_attack", 1519321899783923000, 1519324181827037000, ["18.218.115.60"],
       V28, payload=True, where=lambda c: ~np.isin(c["sport"], [63782, 64144])),
    _r("Web Attack - Brute Force", "web_attack", 1519309071336902000, 1519313039858533000, ["18.218.115.60"], V28,
       where=lambda c: c["fwd_pkts"] > 20),
    _r("Web Attack - Brute Force - Attempted", "web_attack", 1519309071336902000, 1519313039858533000,
       ["18.218.115.60"], V28, where=lambda c: (c["fwd_pkts"] <= 20) & ~c["fwd_pay0"]),
    _r("Web Attack - Brute Force - Attempted", "web_attack", 1519308824965705000, 1519308947920399000,
       ["18.218.115.60"], V28),
    _r("Web Attack - Brute Force - Attempted", "web_attack", 1519309071336902000, 1519313039858533000,
       ["18.218.115.60"], V28, payload=True),
    # Friday 23-02-2018
    _r("Web Attack - SQL", "web_attack", 1519412792126122000, 1519413444947957000, ["18.218.115.60"], V28,
       where=lambda c: ~c["fwd_pay0"] & ~c["bwd_pay0"]),
    _r("Web Attack - SQL - Attempted", "web_attack", 1519412722675686000, 1519412787879296000, ["18.218.115.60"],
       V28),
    _r("Web Attack - SQL - Attempted", "web_attack", 1519412792126122000, 1519413444947957000, ["18.218.115.60"],
       V28, payload=True),
    _r("Web Attack - XSS", "web_attack", 1519405264559707000, 1519409428237472000, ["18.218.115.60"], V28,
       where=lambda c: c["sport"] != 59173),
    _r("Web Attack - XSS - Attempted", "web_attack", 1519405264559707000, 1519409428237472000, ["18.218.115.60"],
       V28, where=lambda c: c["sport"] == 59173),
    _r("Web Attack - XSS - Attempted", "web_attack", 1519405264559707000, 1519409428237472000, ["18.218.115.60"],
       V28, payload=True),
    _r("Web Attack - Brute Force", "web_attack", 1519394670193975000, 1519398186406294000, ["18.218.115.60"], V28,
       where=lambda c: c["fwd_pkts"] > 20),
    _r("Web Attack - Brute Force - Attempted", "web_attack", 1519394670193975000, 1519398186406294000,
       ["18.218.115.60"], V28, where=lambda c: (c["fwd_pkts"] <= 20) & ~c["fwd_pay0"]),
    _r("Web Attack - Brute Force - Attempted", "web_attack", 1519394670193975000, 1519398186406294000,
       ["18.218.115.60"], V28, payload=True),
    # Wednesday 28-02-2018
    _r("Infiltration - Dropbox Download", "infiltration", 1519828404 * S, 1519829172 * S, ["172.31.69.24"],
       DROPBOX_28),
    _r("Infiltration - Dropbox Download", "infiltration", 1519839771 * S, 1519839824 * S, ["172.31.69.24"],
       DROPBOX_28),
    _r("Infiltration - Dropbox Download - Attempted", "infiltration", 1519828404 * S, 1519829172 * S,
       ["172.31.69.24"], DROPBOX_28, payload=True),
    _r("Infiltration - Dropbox Download - Attempted", "infiltration", 1519839771 * S, 1519839824 * S,
       ["172.31.69.24"], DROPBOX_28, payload=True),
    _r("Infiltration - Dropbox Download - Attempted", "infiltration", 1519828404 * S, 1519829172 * S,
       ["172.31.69.24"], ARTEFACT_28),
    _r("Infiltration - Dropbox Download - Attempted", "infiltration", 1519839771 * S, 1519839824 * S,
       ["172.31.69.24"], ARTEFACT_28),
    _r("Infiltration - Communication Victim Attacker", "infiltration", 1519829140 * S, 1519834135 * S,
       ["172.31.69.24"], ["13.58.225.34"]),
    _r("Infiltration - Communication Victim Attacker", "infiltration", 1519839839 * S, 1519843200 * S,
       ["172.31.69.24"], ["13.58.225.34"]),
    _r("Infiltration - Communication Victim Attacker - Attempted", "infiltration", 1519829140 * S, 1519834135 * S,
       ["172.31.69.24"], ["13.58.225.34"], payload=True),
    _r("Infiltration - Communication Victim Attacker - Attempted", "infiltration", 1519839839 * S, 1519843200 * S,
       ["172.31.69.24"], ["13.58.225.34"], payload=True),
    _r("Infiltration - NMAP Portscan", "infiltration", 1519829182 * S, 1519843140746247000, ["172.31.69.24"],
       NMAP_28, where=lambda c: c["sport"] != 68),
    # Thursday 01-03-2018
    _r("Infiltration - Dropbox Download", "infiltration", 1519912390 * S, 1519912760 * S, ["172.31.69.13"],
       DROPBOX_01),
    _r("Infiltration - Dropbox Download", "infiltration", 1519913032 * S, 1519918454 * S, ["172.31.69.13"],
       DROPBOX_01),
    _r("Infiltration - Dropbox Download - Attempted", "infiltration", 1519912390 * S, 1519912760 * S,
       ["172.31.69.13"], DROPBOX_01, payload=True),
    _r("Infiltration - Dropbox Download - Attempted", "infiltration", 1519913032 * S, 1519918454 * S,
       ["172.31.69.13"], DROPBOX_01, payload=True),
    _r("Infiltration - Dropbox Download - Attempted", "infiltration", 1519912390 * S, 1519912760 * S,
       ["172.31.69.13"], ARTEFACT_01),
    _r("Infiltration - Dropbox Download - Attempted", "infiltration", 1519913032 * S, 1519918454 * S,
       ["172.31.69.13"], ARTEFACT_01),
    _r("Infiltration - Communication Victim Attacker", "infiltration", 1519912674 * S, 1519912745 * S,
       ["172.31.69.13"], ["13.58.225.34"]),
    _r("Infiltration - Communication Victim Attacker", "infiltration", 1519913075 * S, 1519928245 * S,
       ["172.31.69.13"], ["13.58.225.34"]),
    _r("Infiltration - Communication Victim Attacker", "infiltration", 1519928295 * S, 1519933041 * S,
       ["172.31.69.13"], ["13.58.225.34"]),
    _r("Infiltration - Communication Victim Attacker - Attempted", "infiltration", 1519912674 * S, 1519912745 * S,
       ["172.31.69.13"], ["13.58.225.34"], payload=True),
    _r("Infiltration - Communication Victim Attacker - Attempted", "infiltration", 1519913075 * S, 1519928245 * S,
       ["172.31.69.13"], ["13.58.225.34"], payload=True),
    _r("Infiltration - Communication Victim Attacker - Attempted", "infiltration", 1519928295 * S, 1519933041 * S,
       ["172.31.69.13"], ["13.58.225.34"], payload=True),
    _r("Infiltration - NMAP Portscan", "infiltration", 1519913388354333000, 1519933092182726000, ["172.31.69.13"],
       NMAP_01, where=lambda c: c["sport"] != 68),
    # Friday 02-03-2018
    _r("Botnet Ares", "botnet_c2", 1520000008 * S, 1520020492 * S, base=_ares),
    _r("Botnet Ares - Attempted", "botnet_c2", 1520020424 * S, 1520020492 * S,
       base=lambda c: np.asarray(c["dst"] == ARES), where=lambda c: ~c["fwd_pay0"] & (c["bwd_rst"] > 0)),
    _r("Botnet Ares - Attempted", "botnet_c2", 1520000008 * S, 1520020492 * S, base=_ares,
       where=lambda c: c["fwd_pay0"] & c["bwd_pay0"]),
]


def _base_mask(rule: Rule, c: Cols) -> npt.NDArray[np.bool_]:
    """Time / address / port condition of a rule (no feature-dependent filter)."""
    ts_ns = c["ts_us"].astype(np.int64) * 1000
    m = (ts_ns >= rule.start_ns) & (ts_ns <= rule.end_ns)
    if not m.any():
        return m
    if rule.src is not None:
        m &= np.isin(c["src"], rule.src)
    if rule.dst is not None:
        m &= np.isin(c["dst"], rule.dst)
    if rule.dports is not None:
        m &= np.isin(c["dport"], rule.dports)
    if rule.base is not None:
        m &= rule.base(c)
    return m


def _hdr_bound(proto: npt.NDArray[Any], src: npt.NDArray[Any], tcp_hdr_max: int) -> npt.NDArray[np.int64]:
    v6 = np.char.find(src.astype(str), ":") >= 0
    ip = np.where(v6, 40, 20)
    return np.asarray(ip + np.where(proto == 6, tcp_hdr_max - 20, 8), dtype=np.int64)


def flow_cols(t: Any, tcp_hdr_max: int = 60, rst_mode: str = "both") -> Cols:
    """Rule inputs from a ``flows`` record batch/table. ``rst_mode`` attributes the undirected ``rst_cnt`` to both
    directions (default), only to the initiator (``fwd``) or only to the responder (``bwd``); used by ``audit``."""
    g = {n: t.column(n).to_numpy(zero_copy_only=False) for n in t.schema.names}
    c: Cols = {"src": g["id_init_addr"].astype(object), "dst": g["id_resp_addr"].astype(object),
               "sport": g["id_init_port"], "dport": g["id_resp_port"], "proto": g["id_proto"],
               "ts_us": g["first_ts_us"]}
    if "duration_us" in g:
        hdr = _hdr_bound(g["id_proto"], g["id_init_addr"], tcp_hdr_max)
        c["dur"] = g["duration_us"]
        c["fwd_pkts"] = g["fwd_pkts"]
        if "fwd_payload_bytes" in g:  # exact, when the extractor provides it
            c["fwd_pay0"] = g["fwd_payload_bytes"] == 0
            c["bwd_pay0"] = g["bwd_payload_bytes"] == 0
        else:
            c["fwd_pay0"] = (g["fwd_pkts"] == 0) | (g["fwd_len_max"] <= hdr)
            c["bwd_pay0"] = (g["bwd_pkts"] == 0) | (g["bwd_len_max"] <= hdr)
        zero = np.zeros_like(g["rst_cnt"])
        c["fwd_rst"] = g.get("fwd_rst_cnt", zero if rst_mode == "bwd" else g["rst_cnt"])
        c["bwd_rst"] = g.get("bwd_rst_cnt", zero if rst_mode == "fwd" else g["rst_cnt"])
    return c


def label_flows(c: Cols, rules: Sequence[Rule] = RULES) -> tuple[npt.NDArray[np.int32], npt.NDArray[np.bool_]]:
    """Index of the last matching rule per flow (-1 = benign) and whether any rule's time/address/port condition
    matched (used to decide 'unresolved' for early rows)."""
    n = len(c["ts_us"])
    idx = np.full(n, -1, dtype=np.int32)
    any_base = np.zeros(n, dtype=bool)
    full = "dur" in c
    for i, r in enumerate(rules):
        m = _base_mask(r, c)
        if not m.any():
            continue
        any_base |= m
        if not full:
            continue
        if r.payload:
            m &= c["fwd_pay0"]
        if r.where is not None:
            m &= r.where(c)
        idx[m] = i
    return idx, any_base


def _category(rule: Rule | None, tax: Taxonomy) -> str:
    if rule is None:
        return "benign"
    if rule.attempted:
        return {"unknown": "unknown", "benign": "benign"}.get(tax.attempted_policy, rule.category)
    return rule.category


def _write(src: Path, dst: Path, fn: Callable[[Any], tuple[list[str | None], list[str], list[str | None],
                                                         list[bool]]]) -> None:
    import pyarrow as pa
    import pyarrow.parquet as pq

    pf = pq.ParquetFile(src)
    schema = pf.schema_arrow
    meta = {**(schema.metadata or {}), b"label_status": b"cse2018_cns2022"}
    types = {"label_raw": pa.string(), "label": pa.string(), "label_source": pa.string(), "label_matched": pa.bool_()}
    for col, typ in types.items():
        schema = schema.set(schema.get_field_index(col), pa.field(col, typ))
    schema = schema.with_metadata(meta)
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_suffix(".parquet.part")
    rg = pf.metadata.row_group(0).num_rows if pf.metadata.num_row_groups else 1_000_000
    with pq.ParquetWriter(tmp, schema, compression="zstd") as w:
        for b in pf.iter_batches(batch_size=rg):
            raw, cat, srcrow, matched = fn(b)
            new = {"label_raw": pa.array(raw, pa.string()), "label": pa.array(cat, pa.string()),
                   "label_source": pa.array(srcrow, pa.string()), "label_matched": pa.array(matched, pa.bool_())}
            t = pa.Table.from_batches([b])
            for col in LABEL_COLS:
                i = t.schema.get_field_index(col)
                t = t.set_column(i, pa.field(col, types[col]), new[col])
            w.write_table(t.cast(schema))
    tmp.replace(dst)


def relabel(features: Path, out: Path, tables: Sequence[str] = DEFAULT_TABLES, tcp_hdr_max: int = 60,
            log: Callable[[str], None] = print) -> dict[str, Any]:
    if out.resolve() == features.resolve():
        raise SystemExit("--out must differ from --features (the original tables are never overwritten)")
    if not (features / "flows").is_dir():
        raise SystemExit(f"'flows' table not found under {features} (labels are decided on full flows)")
    tables = ["flows", *[t for t in tables if t != "flows"]]  # flows first: early rows inherit its labels
    tax = Taxonomy.load(REPO / "configs" / "labels" / "taxonomy.yaml")
    report: dict[str, Any] = {"source": "Liu et al., IEEE CNS 2022 (CNS2022_Code labelling notebook)",
                              "tcp_hdr_max": tcp_hdr_max, "attempted_policy": tax.attempted_policy,
                              "rule_hits_flows": {}, "tables": {}, "changes": {}}
    per_capture: dict[str, dict[str, dict[str, int]]] = {}
    # lookup arrays indexed by rule index + 1 (0 = benign)
    cat_of = np.array(["benign", *[_category(r, tax) for r in RULES]], dtype=object)
    raw_of = np.array(["BENIGN", *[r.label for r in RULES]], dtype=object)
    src_of = np.array(["cns2022:benign", *[f"cns2022:{i}" for i in range(len(RULES))]], dtype=object)
    for cap in sorted(p.stem for p in (features / "flows").glob("*.parquet")):
        uid_label: dict[int, int] = {}  # flow_uid -> rule index (-1 benign) for flows whose base condition matched
        for t in tables:
            src = features / t / f"{cap}.parquet"
            if not src.exists():
                continue
            counts: dict[str, int] = {}
            changes: dict[str, int] = report["changes"].setdefault(t, {})
            t0 = time.time()

            def fn(b: Any, t: str = t, counts: dict[str, int] = counts, changes: dict[str, int] = changes,
                   uid_label: dict[int, int] = uid_label) -> tuple[list[str | None], list[str], list[str | None], list[bool]]:
                is_flows = t == "flows"
                c = flow_cols(b.select([n for n in (FLOW_COLS if is_flows else EARLY_COLS) if n in b.schema.names]),
                              tcp_hdr_max)
                if not is_flows:
                    c = {k: c[k] for k in ("src", "dst", "sport", "dport", "proto", "ts_us")}
                idx, any_base = label_flows(c)
                uids = b.column("flow_uid").to_numpy()
                unresolved = np.zeros(len(idx), dtype=bool)
                hit = np.flatnonzero(any_base)
                if is_flows:
                    uid_label.update(zip(uids[hit].tolist(), [int(v) for v in idx[hit]], strict=True))
                    for i, n in zip(*np.unique(idx[hit], return_counts=True), strict=True):
                        key = f"{i}:{RULES[i].label}" if i >= 0 else "-1:BENIGN (no rule after filters)"
                        hits = report["rule_hits_flows"]
                        hits[key] = hits.get(key, 0) + int(n)
                else:
                    got = np.array([uid_label.get(u, -2) for u in uids[hit].tolist()], dtype=np.int32)
                    idx[hit] = np.maximum(got, -1)
                    unresolved[hit] = got == -2
                cat = cat_of[idx + 1].astype(object)
                raw = raw_of[idx + 1].astype(object)
                srcrow = src_of[idx + 1].astype(object)
                cat[unresolved] = "unknown"
                raw[unresolved] = None
                srcrow[unresolved] = None
                old = np.asarray(b.column("label").to_pandas().fillna("null"), dtype=object)
                for k2, v in zip(*np.unique(cat.astype(str), return_counts=True), strict=True):
                    counts[str(k2)] = counts.get(str(k2), 0) + int(v)
                pairs = np.char.add(np.char.add(old.astype(str), "->"), cat.astype(str))
                for k2, v in zip(*np.unique(pairs, return_counts=True), strict=True):
                    changes[str(k2)] = changes.get(str(k2), 0) + int(v)
                return list(raw), list(cat), list(srcrow), [bool(v) for v in ~unresolved]

            _write(src, out / t / f"{cap}.parquet", fn)
            per_capture.setdefault(cap, {})[t] = counts
            tc = report["tables"].setdefault(t, {})
            for k2, v in counts.items():
                tc[k2] = tc.get(k2, 0) + v
            log(f"{cap} {t}: {sum(counts.values()):,} rows in {time.time() - t0:.0f}s {dict(sorted(counts.items()))}")
    (out / "_done").mkdir(parents=True, exist_ok=True)
    for marker in sorted((features / "_done").glob("*.json")):
        m = json.loads(marker.read_text())
        cap_counts = per_capture.get(marker.stem)
        if cap_counts is None:
            continue
        m["label_counts"] = cap_counts
        fl = cap_counts.get("flows", {})
        m["label_lookups"] = {"matched": int(sum(v for k, v in fl.items() if k != "unknown")),
                              "unmatched": int(fl.get("unknown", 0))}
        m["labels"] = {"kind": "cse2018_cns2022", "tcp_hdr_max": tcp_hdr_max}
        (out / "_done" / marker.name).write_text(json.dumps(m, indent=1, default=str))
    if (features / "extraction_summary.json").exists():
        shutil.copyfile(features / "extraction_summary.json", out / "extraction_summary.json")
    report["changes"] = {t: dict(sorted(v.items(), key=lambda kv: -int(kv[1]))) for t, v in report["changes"].items()}
    (out / "relabel_report.json").write_text(json.dumps(report, indent=1))
    log(f"done -> {out} (report: relabel_report.json)")
    return report



LABEL_VARIANTS = ("drop_attempted", "add_new", "both")


def label_variant(schedule: Path, corrected: Path, out: Path, variant: str,
                  tables: Sequence[str] = DEFAULT_TABLES, log: Callable[[str], None] = print) -> dict[str, Any]:
    """Intermediate label policies between the schedule labels and the CNS2022 correction, to separate the effect of
    re-labelling from the change of attack composition (revision issue 7). Rows are matched on ``flow_uid``.

    * ``drop_attempted``: schedule labels, but flows that the schedule calls attacks and the correction does not
      (attempted/unknown, or benign) get the corrected label (only removals from the attack set).
    * ``add_new``: schedule labels, but flows that the schedule does NOT call attacks (benign or unknown/unlabelled)
      and the correction calls attacks get the corrected label (only additions: internal infiltration scans and the
      reverse botnet direction, which the schedule left unknown, plus a few benign flows).
    * ``both``: exactly the union of the two changes above (revision E17), and nothing else: unlike the full
      correction it keeps the schedule label of flows that change between benign and unknown (e.g. the 8,064
      unknown -> benign flows), so A - B - C + both isolates the interaction of removals and additions.

    Flows that are not an attack under either policy (e.g. unknown -> benign) keep the schedule label in both
    variants, and attack -> other-attack relabels (none in CNS2022) as well.

    Writes a NEW dataset dir (copy of ``corrected`` with the label column replaced) with updated ``_done`` counts."""
    import pyarrow as pa
    import pyarrow.parquet as pq

    if variant not in LABEL_VARIANTS:
        raise SystemExit(f"unknown variant {variant}; known: {LABEL_VARIANTS}")
    if out.resolve() in (schedule.resolve(), corrected.resolve()):
        raise SystemExit("--out must be a new folder")
    per_capture: dict[str, dict[str, dict[str, int]]] = {}
    changes: dict[str, int] = {}
    for t in tables:
        corr_files = sorted((corrected / t).glob("*.parquet"))
        written, missing = 0, []
        for dst_src in corr_files:
            old_f = schedule / t / dst_src.name
            if not old_f.exists():
                missing.append(dst_src.name)
                continue
            old = pq.read_table(old_f, columns=["flow_uid", "label"]).to_pandas()
            old_map = dict(zip(old["flow_uid"].tolist(), old["label"].astype(str).tolist(), strict=True))
            new = pq.read_table(dst_src)
            uid = new.column("flow_uid").to_pylist()
            corr = [str(x) for x in new.column("label").to_pylist()]
            sch = [old_map.get(u, "unknown") for u in uid]
            nonatk = ("benign", "unknown")
            if variant == "drop_attempted":
                lab = [c0 if (s0 not in nonatk and c0 in nonatk) else s0 for s0, c0 in zip(sch, corr, strict=True)]
            elif variant == "both":
                lab = [c0 if ((s0 not in nonatk) != (c0 not in nonatk)) else s0
                       for s0, c0 in zip(sch, corr, strict=True)]
            else:
                lab = [c0 if (s0 in nonatk and c0 not in nonatk) else s0 for s0, c0 in zip(sch, corr, strict=True)]
            for s0, l0 in zip(sch, lab, strict=True):
                if s0 != l0:
                    changes[f"{t}:{s0}->{l0}"] = changes.get(f"{t}:{s0}->{l0}", 0) + 1
            i = new.schema.get_field_index("label")
            new = new.set_column(i, pa.field("label", pa.string()), pa.array(lab, pa.string()))
            (out / t).mkdir(parents=True, exist_ok=True)
            pq.write_table(new, out / t / dst_src.name, compression="zstd")
            cnt: dict[str, int] = {}
            for l0 in lab:
                cnt[l0] = cnt.get(l0, 0) + 1
            per_capture.setdefault(dst_src.stem, {})[t] = cnt
            written += 1
        if not written:
            sched_files = sorted(p.name for p in (schedule / t).glob("*.parquet"))[:3]
            raise SystemExit(
                f"{variant} {t}: no file written. {len(corr_files)} parquet files directly in {corrected / t} "
                f"(first: {[f.name for f in corr_files[:3]]}); first files directly in {schedule / t}: {sched_files}. "
                "Both folders must hold <capture>.parquet files with the same names directly inside each table folder.")
        log(f"{variant} {t}: {written} files written"
            + (f", {len(missing)} without a schedule counterpart (skipped, e.g. {missing[:3]})" if missing else ""))
    (out / "_done").mkdir(parents=True, exist_ok=True)
    for marker in sorted((corrected / "_done").glob("*.json")):
        m = json.loads(marker.read_text())
        if marker.stem in per_capture:
            m["label_counts"] = per_capture[marker.stem]
        m["labels"] = {"kind": f"cse2018_variant_{variant}"}
        (out / "_done" / marker.name).write_text(json.dumps(m, indent=1, default=str))
    report = {"variant": variant, "changes_vs_schedule": dict(sorted(changes.items(), key=lambda kv: -kv[1]))}
    (out / "variant_report.json").write_text(json.dumps(report, indent=1))
    return report

# Extremes of the two approximations. For IPv4 a header-only TCP packet is 40..80 B (20 B IP + 20..60 B TCP), so a
# largest packet <= 40 B certainly carries no payload and one > 80 B certainly does; the undirected RST count can
# belong to either side. A flow whose label is the same under every combination does not depend on the
# approximations; the others are "ambiguous".
AUDIT_VARIANTS = {"hdr40_rstfwd": (40, "fwd"), "hdr40_rstbwd": (40, "bwd"), "hdr80_rstfwd": (80, "fwd"),
                  "hdr80_rstbwd": (80, "bwd")}


def audit(features: Path, out: Path, sample_per_rule: int = 20, seed: int = 0,
          log: Callable[[str], None] = print) -> dict[str, Any]:
    """Sensitivity of the CNS2022 labels to the payload and RST approximations (reads the ``flows`` table only,
    writes nothing but ``out``): per default label, how many flows are ambiguous; label transitions per variant;
    and a stratified sample of flow keys per decided rule (and ambiguous flows) for packet-level inspection."""
    import pandas as pd

    if not (features / "flows").is_dir():
        raise SystemExit(f"'flows' table not found under {features}")
    tax = Taxonomy.load(REPO / "configs" / "labels" / "taxonomy.yaml")
    cat_of = np.array(["benign", *[_category(r, tax) for r in RULES]], dtype=object)
    raw_of = np.array(["BENIGN", *[r.label for r in RULES]], dtype=object)
    rng = np.random.default_rng(seed)
    rep_: dict[str, Any] = {"variants": {k: {"tcp_hdr_max": h, "rst": m} for k, (h, m) in AUDIT_VARIANTS.items()},
                            "default": {"tcp_hdr_max": 60, "rst": "both"}, "flows_in_rule_windows": 0,
                            "by_default_label": {}, "ambiguous_by_rule": {}, "transitions": {}}
    samples: list[pd.DataFrame] = []
    import pyarrow.parquet as pq

    for f in sorted((features / "flows").glob("*.parquet")):
        t = pq.read_table(f, columns=[n for n in FLOW_COLS if n in pq.read_schema(f).names])
        c0 = flow_cols(t)
        idx0, base = label_flows(c0)
        hit = np.flatnonzero(base)
        if not len(hit):
            continue
        rep_["flows_in_rule_windows"] += len(hit)
        sub = t.take(pa_indices(hit))
        cats = {"default": cat_of[idx0[hit] + 1]}
        raws = {"default": raw_of[idx0[hit] + 1]}
        for name, (h, m) in AUDIT_VARIANTS.items():
            idx, _ = label_flows(flow_cols(sub, h, m))
            cats[name], raws[name] = cat_of[idx + 1], raw_of[idx + 1]
            pairs = np.char.add(np.char.add(cats["default"].astype(str), "->"), cats[name].astype(str))
            tr = rep_["transitions"].setdefault(name, {})
            for k, v in zip(*np.unique(pairs[cats["default"] != cats[name]], return_counts=True), strict=True):
                tr[str(k)] = tr.get(str(k), 0) + int(v)
        amb = np.zeros(len(hit), dtype=bool)
        for name in AUDIT_VARIANTS:
            amb |= cats[name] != cats["default"]
        for lab in np.unique(cats["default"].astype(str)):
            mask = np.asarray(cats["default"] == lab, dtype=bool)
            cnt = rep_["by_default_label"].setdefault(str(lab), {"flows": 0, "ambiguous": 0})
            cnt["flows"] += int(mask.sum())
            cnt["ambiguous"] += int((mask & amb).sum())
        for raw in np.unique(raws["default"][amb].astype(str)):
            rep_["ambiguous_by_rule"][str(raw)] = rep_["ambiguous_by_rule"].get(str(raw), 0) + int(
                (raws["default"][amb] == raw).sum())
        df = sub.select([n for n in FLOW_COLS if n not in ("label",)]).to_pandas()
        df["capture"], df["rule"], df["label_cns2022"] = f.stem, raws["default"], cats["default"]
        df["ambiguous"] = amb
        for name in AUDIT_VARIANTS:
            df[f"label_{name}"] = cats[name]
        df = df.iloc[rng.permutation(len(df))]  # per file; trimmed again after the loop
        samples.append(df.groupby(["rule", "ambiguous"]).head(sample_per_rule))
        log(f"{f.stem}: {len(hit):,} flows in rule windows, {int(amb.sum()):,} ambiguous")
    out.mkdir(parents=True, exist_ok=True)
    if samples:
        s = pd.concat(samples, ignore_index=True)
        s = s.sample(frac=1.0, random_state=seed).groupby(["rule", "ambiguous"]).head(sample_per_rule)
        s["first_ts_utc"] = pd.to_datetime(s["first_ts_us"], unit="us", utc=True)
        s.to_csv(out / "audit_sample.csv", index=False)
    for d in rep_["by_default_label"].values():
        d["ambiguous_share"] = round(d["ambiguous"] / d["flows"], 6) if d["flows"] else 0.0
    (out / "audit_report.json").write_text(json.dumps(rep_, indent=1))
    log(json.dumps(rep_["by_default_label"], indent=1))
    log(f"done -> {out / 'audit_report.json'}, {out / 'audit_sample.csv'}")
    return rep_


def pa_indices(idx: npt.NDArray[Any]) -> Any:
    import pyarrow as pa

    return pa.array(idx, type=pa.int64())


def pcap_check(sample_csv: Path, pcaps: Path, out: Path, only_ambiguous: bool = False,
               log: Callable[[str], None] = print) -> dict[str, Any]:
    """Packet-level check of the audit sample: for every sampled flow, read its packets from the PCAP (same 5-tuple,
    inside [first_ts, first_ts + duration]), take the EXACT per-direction payload presence and RST counts, relabel it
    with the same rules and compare with the label that the approximations gave (``label_cns2022``).

    Capture ids are PCAP paths relative to a folder, joined with '__' (e.g. ``Friday-02-03-2018__pcap__capXYZ``); a
    PCAP under ``pcaps`` matches when the id equals the tail of its path."""
    import re

    import pandas as pd

    from nids.datasets.extract_local import find_pcaps
    from nids.features.pcap import Status, decode, iter_frames

    tax = Taxonomy.load(REPO / "configs" / "labels" / "taxonomy.yaml")
    cat_of = np.array(["benign", *[_category(r, tax) for r in RULES]], dtype=object)
    raw_of = np.array(["BENIGN", *[r.label for r in RULES]], dtype=object)
    smp = pd.read_csv(sample_csv)
    if only_ambiguous:
        smp = smp[smp["ambiguous"]]
    files: dict[str, Path] = {}
    for f in find_pcaps(pcaps):
        parts = f.relative_to(pcaps).parts
        for k in range(len(parts)):
            files.setdefault(re.sub(r"[^A-Za-z0-9._-]+", "_", "__".join(parts[k:])), f)
    rows = []
    for cap, g in smp.groupby("capture"):
        pc = files.get(str(cap))
        if pc is None:
            log(f"{cap}: PCAP not found under {pcaps} - skipped ({len(g)} flows)")
            continue
        t0 = time.time()
        want: dict[tuple[int, frozenset[tuple[str, int]]], list[Any]] = {}
        for r in g.itertuples(index=False):
            key = (int(r.id_proto), frozenset({(r.id_init_addr, int(r.id_init_port)),
                                               (r.id_resp_addr, int(r.id_resp_port))}))
            want.setdefault(key, []).append(r)
        acc = {id(r): {"pkts": 0, "fwd_pay": 0, "bwd_pay": 0, "fwd_rst": 0, "bwd_rst": 0} for rs in want.values()
               for r in rs}
        lo = int(g.first_ts_us.min())
        hi = int((g.first_ts_us + g.duration_us).max()) + 5_000_000  # slack for slightly unordered captures
        for fr in iter_frames(pc):
            if fr.ts_us < lo:
                continue
            if fr.ts_us > hi:
                break
            st, rec = decode(fr.data, fr.linktype, fr.ts_us, fr.origlen - fr.caplen)
            if st is not Status.OK or rec is None:
                continue
            key = (rec.proto, frozenset({(rec.src, rec.sport), (rec.dst, rec.dport)}))
            for r in want.get(key, ()):
                if not r.first_ts_us <= rec.ts_us <= r.first_ts_us + r.duration_us:
                    continue
                a = acc[id(r)]
                fwd = rec.src == r.id_init_addr and rec.sport == int(r.id_init_port)
                a["pkts"] += 1
                a["fwd_pay" if fwd else "bwd_pay"] += int(rec.tcp_payload)
                a["fwd_rst" if fwd else "bwd_rst"] += int(rec.proto == 6 and bool(rec.flags & 0x04))
        for rs in want.values():
            for r in rs:
                a = acc[id(r)]
                c: Cols = {"src": np.array([r.id_init_addr], dtype=object), "dst": np.array([r.id_resp_addr], dtype=object),
                           "sport": np.array([r.id_init_port]), "dport": np.array([r.id_resp_port]),
                           "proto": np.array([r.id_proto]), "ts_us": np.array([r.first_ts_us], dtype=np.int64),
                           "dur": np.array([r.duration_us]), "fwd_pkts": np.array([r.fwd_pkts]),
                           "fwd_pay0": np.array([a["fwd_pay"] == 0]), "bwd_pay0": np.array([a["bwd_pay"] == 0]),
                           "fwd_rst": np.array([a["fwd_rst"]]), "bwd_rst": np.array([a["bwd_rst"]])}
                idx, _ = label_flows(c)
                rows.append({**r._asdict(), "pcap_pkts": a["pkts"], "pcap_fwd_payload_pkts": a["fwd_pay"],
                             "pcap_bwd_payload_pkts": a["bwd_pay"], "pcap_fwd_rst": a["fwd_rst"],
                             "pcap_bwd_rst": a["bwd_rst"], "rule_exact": raw_of[idx[0] + 1],
                             "label_exact": cat_of[idx[0] + 1]})
        log(f"{cap}: {len(g)} flows checked in {time.time() - t0:.0f}s")
    out.mkdir(parents=True, exist_ok=True)
    res = pd.DataFrame(rows)
    summary: dict[str, Any] = {"flows_in_sample": int(len(smp)), "flows_checked": int(len(res))}
    if len(res):
        res["packets_match"] = res.pcap_pkts == res.fwd_pkts + res.bwd_pkts
        res["agree"] = res.label_exact == res.label_cns2022
        res.to_csv(out / "pcap_check.csv", index=False)
        per = res.groupby(["rule", "ambiguous"]).agg(n=("agree", "size"), agree=("agree", "sum"),
                                                      packets_match=("packets_match", "sum"))
        summary["agreement"] = float(res.agree.mean())
        summary["packets_match"] = float(res.packets_match.mean())
        summary["per_rule"] = {f"{k[0]} | ambiguous={k[1]}": {kk: int(vv) for kk, vv in v.items()}
                               for k, v in per.to_dict("index").items()}
        dis = res[~res.agree]
        summary["disagreements"] = {f"{a} -> {b}": int(n) for (a, b), n in
                                    dis.groupby(["rule", "rule_exact"]).size().items()}
    (out / "pcap_check.json").write_text(json.dumps(summary, indent=1))
    log(json.dumps(summary, indent=1))
    return summary


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--features", type=Path, help="dataset dir holding flows/, early_w*/, _done/")
    ap.add_argument("--out", type=Path, required=True, help="NEW dataset dir (never the input)")
    ap.add_argument("--tables", default=",".join(DEFAULT_TABLES))
    ap.add_argument("--tcp-hdr-max", type=int, default=60,
                    help="largest header-only TCP packet (IP+TCP bytes) for the no-payload approximation")
    ap.add_argument("--audit", action="store_true",
                    help="only audit the payload/RST approximations (reads flows, writes the report to --out)")
    ap.add_argument("--sample-per-rule", type=int, default=20)
    ap.add_argument("--pcap-check", type=Path, metavar="AUDIT_SAMPLE_CSV",
                    help="check the audit sample against the packets (needs --pcaps; writes to --out)")
    ap.add_argument("--pcaps", type=Path, help="folder holding the CSE-CIC-IDS2018 PCAPs (searched recursively)")
    ap.add_argument("--only-ambiguous", action="store_true")
    ap.add_argument("--variant", choices=LABEL_VARIANTS,
                    help="write an intermediate label policy: needs --schedule (original labels) and --features "
                    "(the CNS2022-relabelled folder)")
    ap.add_argument("--schedule", type=Path, help="dataset dir with the ORIGINAL (schedule) labels, for --variant")
    a = ap.parse_args(argv)
    if a.pcap_check:
        if a.pcaps is None:
            ap.error("--pcap-check needs --pcaps")
        pcap_check(a.pcap_check, a.pcaps, a.out, a.only_ambiguous)
        return 0
    if a.features is None:
        ap.error("--features is required")
    if a.audit:
        audit(a.features, a.out, a.sample_per_rule)
        return 0
    if a.variant:
        if a.schedule is None:
            ap.error("--variant needs --schedule")
        label_variant(a.schedule, a.features, a.out, a.variant, [t for t in a.tables.split(",") if t])
        return 0
    relabel(a.features, a.out, [t for t in a.tables.split(",") if t], a.tcp_hdr_max)
    return 0


if __name__ == "__main__":
    sys.exit(main())
