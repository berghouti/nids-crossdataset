# ruff: noqa: E501
"""Label taxonomy, timestamp parsing and label joiners (CIC CSV, UNSW GT/Argus, Zeek, attack windows)."""

from __future__ import annotations

import calendar
from pathlib import Path

import pytest

from nids.datasets.cic import build_cic_index
from nids.datasets.labels import (
    US,
    IntervalLabelIndex,
    calibrate_offset,
    make_key,
    parse_port,
    parse_proto,
    parse_timestamp,
)
from nids.datasets.taxonomy import CATEGORIES, Taxonomy
from nids.datasets.unsw import build_unsw_index
from nids.datasets.windows import AttackWindowIndex
from nids.datasets.zeek import build_zeek_index

TAX = Taxonomy.load()


def epoch(y: int, mo: int, d: int, h: int, mi: int, s: int = 0) -> int:
    return calendar.timegm((y, mo, d, h, mi, s, 0, 0, 0)) * US


@pytest.mark.parametrize("dataset,raw,cat", [
    ("cic_ids2017", "BENIGN", "benign"),
    ("cic_ids2017", "Web Attack – Brute Force", "web_attack"),
    ("cic_ids2017", "Web Attack � Sql Injection", "web_attack"),
    ("cic_ids2017", "DoS Hulk", "dos"),
    ("cic_ids2017", "DDoS", "ddos"),
    ("cic_ids2017", "FTP-Patator", "bruteforce"),
    ("cic_ids2017", "Heartbleed", "exploit"),
    ("cic_ids2017", "Bot", "botnet_c2"),
    ("cic_ids2017", "PortScan", "portscan"),
    ("cic_ids2017", "DoS Hulk - Attempted", "unknown"),
    ("distrinet_cic_ids2017", "Infiltration - Portscan", "infiltration"),
    ("cse_cic_ids2018", "DDOS attack-HOIC", "ddos"),
    ("cse_cic_ids2018", "Infilteration", "infiltration"),
    ("cse_cic_ids2018", "Brute Force -XSS", "web_attack"),
    ("cic_ddos2019", "DrDoS_DNS", "ddos"),
    ("cic_ddos2019", "Portmap", "ddos"),
    ("unsw_nb15", "Exploits", "exploit"),
    ("unsw_nb15", " Fuzzers ", "exploit"),
    ("unsw_nb15", "Reconnaissance", "portscan"),
    ("unsw_nb15", "Backdoors", "botnet_c2"),
    ("unsw_nb15", "normal", "benign"),
    ("iot_23", "PartOfAHorizontalPortScan", "portscan"),
    ("iot_23", "C&C-HeartBeat", "botnet_c2"),
    ("iot_23", "Benign", "benign"),
    ("iot_23", "Okiru", "malware_other"),
    ("some_new_dataset", "DoS slowloris", "dos"),
    ("some_new_dataset", "totally novel thing", "unknown"),
])
def test_taxonomy(dataset: str, raw: str, cat: str) -> None:
    assert TAX.category(dataset, raw) == cat
    assert cat in CATEGORIES


def test_taxonomy_attempted_policy_and_validation() -> None:
    import yaml

    from nids.datasets.taxonomy import TAXONOMY_PATH

    raw = yaml.safe_load(TAXONOMY_PATH.read_text())
    raw["attempted_policy"] = "category"
    assert Taxonomy(raw).category("cic_ids2017", "DoS Hulk - Attempted") == "dos"
    raw["attempted_policy"] = "benign"
    assert Taxonomy(raw).category("cic_ids2017", "DoS Hulk - Attempted") == "benign"
    raw["datasets"]["x"] = {"exact": {"a": "not_a_category"}}
    with pytest.raises(ValueError):
        Taxonomy(raw)
    assert TAX.category("cic_ids2017", None) == "unknown" and TAX.is_attack("unknown") is None


def test_parse_timestamp_formats() -> None:
    p = parse_timestamp("3/7/2017 8:55")
    assert p is not None and p.us == epoch(2017, 7, 3, 8, 55) and p.resolution_us == 60 * US and p.ampm_ambiguous
    p = parse_timestamp("03/07/2017 08:55:58")
    assert p is not None and p.us == epoch(2017, 7, 3, 8, 55, 58) and p.resolution_us == US
    p = parse_timestamp("7/3/2017 1:05:00 PM", dayfirst=False)
    assert p is not None and p.us == epoch(2017, 7, 3, 13, 5) and not p.ampm_ambiguous
    p = parse_timestamp("2017-07-03 11:55:58.598966")
    assert p is not None and p.us == epoch(2017, 7, 3, 11, 55, 58) + 598966 and p.resolution_us == 1
    p = parse_timestamp("2017-07-03T11:55:58-03:00")
    assert p is not None and p.us == epoch(2017, 7, 3, 14, 55, 58)
    p = parse_timestamp("1424242424.25")
    assert p is not None and p.us == 1424242424_250000
    q = parse_timestamp("1424242424000")
    assert q is not None and q.us == 1424242424 * US and q.resolution_us == 1000
    assert parse_timestamp("Timestamp") is None and parse_timestamp("") is None
    assert parse_timestamp("31/13/2017 10:00") is None
    p = parse_timestamp("14/02/2018 20:31:01")
    assert p is not None and not p.ampm_ambiguous


def test_parse_proto_and_port() -> None:
    assert (parse_proto("6"), parse_proto("tcp"), parse_proto("UDP"), parse_proto("ipv6-icmp"), parse_proto("x")) == (
        6, 6, 17, 58, -1)
    assert (parse_port("80"), parse_port("0x000b"), parse_port("-"), parse_port("443.0"), parse_port("70000")) == (
        80, 11, -1, 443, -1)


CIC_HEADER = ("Flow ID, Source IP, Source Port, Destination IP, Destination Port, Protocol, Timestamp, Flow Duration,"
              " Total Fwd Packets, Label")


def write_cic(tmp: Path, rows: list[str], name: str = "Tuesday.pcap_ISCX.csv") -> Path:
    p = tmp / name
    p.write_text("\n".join([CIC_HEADER, *rows]) + "\n", encoding="utf-8")
    return p


def test_cic_join_direction_swap_tolerance_and_minute_resolution(tmp_path: Path) -> None:
    f = write_cic(tmp_path, [
        "x,192.168.10.50,21,172.16.0.1,52000,6,04/07/2017 09:20:30,5000000,3,FTP-Patator",
        "x,192.168.10.3,53,192.168.10.9,40000,17,04/07/2017 09:21,100,1,BENIGN",
        CIC_HEADER,  # repeated header line inside the file (seen in CIC CSVs)
        "x,10.0.0.1,0,10.0.0.2,0,1,04/07/2017 09:22:00,0,1,BENIGN",
        "x,not-an-ip,1,10.0.0.2,2,6,04/07/2017 09:22:00,0,1,BENIGN",
    ])
    idx = build_cic_index([f], "cic_ids2017", TAX, tolerance_us=2 * US, ampm_ambiguous=False)
    assert idx.stats.rows_added == 3 and idx.stats.rows_skipped == 2
    # default: 12-hour-clock rows without AM/PM are indexed twice (t and t+12 h)
    assert build_cic_index([f], "cic_ids2017", TAX).stats.rows_added == 6
    # our flow initiator is the attacker 172.16.0.1 (CSV row is written from the server side): swap handled
    key = make_key(6, "172.16.0.1", 52000, "192.168.10.50", 21)
    t0 = epoch(2017, 7, 4, 9, 20, 30)
    m = idx.lookup(key, t0 + 300_000)
    assert m is not None and m.attack_category == "bruteforce" and m.label == "FTP-Patator"
    assert m.source_row == "Tuesday.pcap_ISCX.csv:0"
    assert idx.lookup(key, t0 + 4 * US) is not None  # inside the flow duration
    assert idx.lookup(key, t0 - 1 * US) is not None  # inside tolerance before start
    assert idx.lookup(key, t0 - 3 * US) is None  # outside tolerance
    assert idx.lookup(key, t0 + 7_900_000) is not None  # end widened by the 1 s timestamp resolution
    assert idx.lookup(key, t0 + 8_100_000) is None  # after end + resolution + tolerance
    # minute-resolution timestamp: flow starting 45 s into the minute still matches
    k2 = make_key(17, "192.168.10.9", 40000, "192.168.10.3", 53)
    m2 = idx.lookup(k2, epoch(2017, 7, 4, 9, 21, 45))
    assert m2 is not None and m2.attack_category == "benign"
    # ICMP rows: ports normalised to 0 like the kernel key
    assert idx.lookup(make_key(1, "10.0.0.2", 8, "10.0.0.1", 0), epoch(2017, 7, 4, 9, 22)) is not None
    assert idx.lookup(make_key(6, "1.2.3.4", 1, "5.6.7.8", 2), t0) is None


def test_cic_ampm_ambiguity_and_offset_calibration(tmp_path: Path) -> None:
    # afternoon attack written without AM/PM ("3:30" = 15:30 local), local = UTC-3
    f = write_cic(tmp_path, [
        "x,205.174.165.73,8080,192.168.10.8,50001,6,07/07/2017 3:30:10,1000,1,Bot",
        "x,192.168.10.8,50002,205.174.165.73,8080,6,07/07/2017 10:01:00,1000,1,BENIGN",
        "x,192.168.10.8,50003,205.174.165.73,8080,6,07/07/2017 10:05:00,1000,1,BENIGN",
    ], "Friday.csv")
    idx = build_cic_index([f], "cic_ids2017", TAX)
    pcap_utc_bot = epoch(2017, 7, 7, 18, 30, 10)
    samples = [
        (make_key(6, "192.168.10.8", 50001, "205.174.165.73", 8080), pcap_utc_bot),
        (make_key(6, "192.168.10.8", 50002, "205.174.165.73", 8080), epoch(2017, 7, 7, 13, 1)),
        (make_key(6, "192.168.10.8", 50003, "205.174.165.73", 8080), epoch(2017, 7, 7, 13, 5)),
    ]
    best, counts = calibrate_offset(idx, samples, [h * 3600 * US for h in range(-5, 6)])
    assert best == 3 * 3600 * US and counts[best] == 3 and counts[0] == 0
    m = idx.lookup(samples[0][0], pcap_utc_bot)
    assert m is not None and m.attack_category == "botnet_c2"
    idx_strict = build_cic_index([f], "cic_ids2017", TAX, offset_us=3 * 3600 * US, ampm_ambiguous=False)
    assert idx_strict.lookup(samples[0][0], pcap_utc_bot) is None  # 3:30 taken literally


def test_distrinet_style_columns_and_attempted(tmp_path: Path) -> None:
    p = tmp_path / "distrinet.csv"
    p.write_text("id,Src IP,Src Port,Dst IP,Dst Port,Protocol,Timestamp,Flow Duration,Label,Attempted Category\n"
                 "1,10.0.0.1,1000,10.0.0.2,80,6,2017-07-05 13:00:00.250000,10,DoS Hulk,-1\n"
                 "2,10.0.0.1,1001,10.0.0.2,80,6,2017-07-05 13:00:01.000000,10,DoS Hulk,3\n")
    idx = build_cic_index([p], "distrinet_cic_ids2017", TAX, tolerance_us=10_000)
    m1 = idx.lookup(make_key(6, "10.0.0.1", 1000, "10.0.0.2", 80), epoch(2017, 7, 5, 13, 0) + 250_000)
    m2 = idx.lookup(make_key(6, "10.0.0.1", 1001, "10.0.0.2", 80), epoch(2017, 7, 5, 13, 0, 1))
    assert m1 is not None and m1.attack_category == "dos"
    assert m2 is not None and m2.label == "DoS Hulk - Attempted" and m2.attack_category == "unknown"


def test_interval_index_prefers_containing_row_and_counts_conflicts() -> None:
    idx = IntervalLabelIndex(tolerance_us=5 * US)
    k = make_key(17, "1.1.1.1", 5, "2.2.2.2", 53)
    idx.add(k, 100 * US, 110 * US, "BENIGN", "benign", "f", 0)
    idx.add(k, 112 * US, 120 * US, "DDoS", "ddos", "f", 1)
    idx.finalize()
    m = idx.lookup(k, 111 * US)  # within tolerance of both; neither contains -> nearest start (row 1 at 112)
    assert m is not None and m.source_row == "f:1"
    m = idx.lookup(k, 109 * US)  # contained in row 0 -> row 0 even though row 1 start is within tolerance
    assert m is not None and m.label == "BENIGN"
    assert idx.stats.conflicts == 2 and len(idx) == 2
    with pytest.raises(RuntimeError):
        idx.add(k, 0, 0, "x", "unknown", "f", 2)


def test_unsw_gt_then_argus(tmp_path: Path) -> None:
    gt = tmp_path / "UNSW-NB15_GT.csv"
    gt.write_text("Start time,Last time,Attack category,Attack subcategory,Protocol,Source IP,Source Port,"
                  "Destination IP,Destination Port,Attack Name,Attack Reference,.\n"
                  "1421927414,1421927416,Exploits,Unix 'r' Service,tcp,175.45.176.0,13284,149.171.126.16,80,x,y,\n"
                  "1421927420,1421927420,Reconnaissance,ICMP,icmp,175.45.176.1,0,149.171.126.17,0,x,y,\n")
    argus = tmp_path / "UNSW-NB15_1.csv"
    cols = ["0"] * 49
    cols[0:5] = ["59.166.0.0", "0x0400", "149.171.126.6", "53", "udp"]
    cols[28], cols[29], cols[47], cols[48] = "1421927500", "1421927501", "", "0"
    argus.write_text(",".join(cols) + "\n")
    idx = build_unsw_index([gt], [argus], TAX)
    m = idx.lookup(make_key(6, "149.171.126.16", 80, "175.45.176.0", 13284), 1421927415 * US)
    assert m is not None and m.attack_category == "exploit" and m.source_row == "UNSW-NB15_GT.csv:0"
    m = idx.lookup(make_key(1, "175.45.176.1", 0, "149.171.126.17", 0), 1421927420 * US + 900_000)
    assert m is not None and m.attack_category == "portscan"
    m = idx.lookup(make_key(17, "59.166.0.0", 1024, "149.171.126.6", 53), 1421927500 * US + 10)
    assert m is not None and m.attack_category == "benign" and m.source_row.startswith("UNSW-NB15_1.csv")
    assert idx.lookup(make_key(17, "59.166.0.0", 1025, "149.171.126.6", 53), 1421927500 * US) is None


ZEEK = """#separator \\x09
#set_separator\t,
#fields\tts\tuid\tid.orig_h\tid.orig_p\tid.resp_h\tid.resp_p\tproto\tservice\tduration\torig_bytes\tresp_bytes\tconn_state\tlocal_orig\tlocal_resp\tmissed_bytes\thistory\torig_pkts\torig_ip_bytes\tresp_pkts\tresp_ip_bytes\ttunnel_parents   label   detailed-label
#types\ttime\tstring\taddr\tport\taddr\tport\tenum\tstring\tinterval\tcount\tcount\tstring\tbool\tbool\tcount\tstring\tcount\tcount\tcount\tcount\tset[string]   string   string
1525879831.015811\tCUmrqr4svHuSXJy5z7\t192.168.100.103\t51524\t65.127.233.163\t23\ttcp\t-\t2.999051\t0\t0\tS0\t-\t-\t0\tS\t3\t180\t0\t0\t-   Malicious   PartOfAHorizontalPortScan
1525879832.000000\tCabc\t192.168.100.103\t8\t8.8.8.8\t0\ticmp\t-\t-\t-\t-\tOTH\t-\t-\t0\t-\t1\t84\t0\t0\t-   Benign   -
1525879833.500000\tCv6\tfe80::1\t135\tfe80::2\t0\ticmp\t-\t0.1\t-\t-\tOTH\t-\t-\t0\t-\t1\t84\t0\t0\t-   Malicious   C&C-HeartBeat
#close\t2018-05-09-15-00-00
"""


def test_zeek_conn_log_labeled(tmp_path: Path) -> None:
    p = tmp_path / "conn.log.labeled"
    p.write_text(ZEEK)
    idx = build_zeek_index([p], "iot_23", TAX, keep_uids=True)
    m = idx.lookup(make_key(6, "65.127.233.163", 23, "192.168.100.103", 51524), 1525879831_015811 + 2_000_000)
    assert m is not None and m.attack_category == "portscan" and m.label == "PartOfAHorizontalPortScan"
    assert idx.lookup(make_key(6, "65.127.233.163", 23, "192.168.100.103", 51524), 1525879831_015811 + 5 * US) is None
    m = idx.lookup(make_key(1, "192.168.100.103", 0, "8.8.8.8", 0), 1525879832_000000)  # ICMP type 8 dropped
    assert m is not None and m.attack_category == "benign" and m.label == "Benign"
    m = idx.lookup(make_key(58, "fe80::2", 0, "fe80::1", 0), 1525879833_550000)  # icmp + IPv6 -> 58
    assert m is not None and m.attack_category == "botnet_c2"
    u = idx.lookup_uid("CUmrqr4svHuSXJy5z7")
    assert u is not None and u.source_row == "conn.log.labeled:0"


def test_attack_window_rules() -> None:
    rules = [{"label": "DDoS attacks-LOIC-HTTP", "attackers": ["18.218.115.60/32"], "victims": ["172.31.69.25"],
              "start": "2018-02-20 10:12:00", "end": "2018-02-20 11:17:00", "proto": "tcp", "resp_ports": [80]}]
    idx = AttackWindowIndex(rules, "cse_cic_ids2018", TAX)
    k = make_key(6, "172.31.69.25", 80, "18.218.115.60", 40000)
    m = idx.lookup(k, epoch(2018, 2, 20, 10, 30))
    assert m is not None and m.attack_category == "ddos" and m.source_row == "rules:0"
    assert idx.lookup(k, epoch(2018, 2, 20, 12, 0)) is None
    assert idx.lookup(make_key(6, "172.31.69.25", 443, "18.218.115.60", 40000), epoch(2018, 2, 20, 10, 30)) is None
    assert idx.lookup(make_key(6, "172.31.69.26", 80, "18.218.115.60", 40000), epoch(2018, 2, 20, 10, 30)) is None
    benign = AttackWindowIndex(rules, "cse_cic_ids2018", TAX, benign_otherwise=True)
    m = benign.lookup(make_key(6, "1.1.1.1", 1, "2.2.2.2", 2), 0)
    assert m is not None and m.attack_category == "benign"
