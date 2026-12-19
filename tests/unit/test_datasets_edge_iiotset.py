from __future__ import annotations

from pathlib import Path

from nids.datasets.edge_iiotset import attack_name, build_indexes, csv_hosts, matching_csv
from nids.datasets.taxonomy import Taxonomy

HDR = "frame.time,ip.src_host,ip.dst_host,arp.opcode,Attack_label,Attack_type\n"


def mk(root: Path) -> dict[str, Path]:
    n = root / "Edge-IIoTset dataset" / "Normal traffic" / "Flame_Sensor"
    a = root / "Edge-IIoTset dataset" / "Attack traffic"
    n.mkdir(parents=True)
    a.mkdir(parents=True)
    (n / "Flame_Sensor.pcap").write_bytes(b"")
    (n / "Flame_Sensor.csv").write_text(HDR + " 2021 10:00:00.1 ,192.168.0.101,192.168.0.128,0,0,Normal\n"
                                        " 2021 10:00:00.2 ,192.168.0.128,192.168.0.101,0,0,Normal\n")
    (a / "XSS attacks.pcap").write_bytes(b"")
    (a / "XSS_attack.csv").write_text(HDR + " 2021 11:00:00.1 ,192.168.0.170,192.168.0.128,0,1,XSS\n"
                                      " 2021 11:00:00.2 ,192.168.0.101,192.168.0.128,0,1,XSS\n"
                                      " 2021 11:00:00.3 ,192.168.0.170,224.0.0.251,0,1,XSS\n"
                                      "garbage-row-with-shifted,columns\n")
    (a / "MITM (ARP spoofing + DNS) Attack.pcap").write_bytes(b"")
    (a / "MITM_attack.csv").write_text(HDR + " 2021 12:00:00.1 ,192.168.0.66,192.168.0.101,2,1,MITM\n")
    (a / "Ransomware attack.pcap").write_bytes(b"")  # no csv
    return {"normal": n / "Flame_Sensor.pcap", "xss": a / "XSS attacks.pcap",
            "mitm": a / "MITM (ARP spoofing + DNS) Attack.pcap", "ransom": a / "Ransomware attack.pcap"}


def key(a: str, b: str, proto: int = 6) -> tuple[object, ...]:
    return (proto, (a, 1000), (b, 80))


def test_csv_pairing_and_names(tmp_path: Path) -> None:
    c = mk(tmp_path)
    assert matching_csv(c["xss"]).name == "XSS_attack.csv"  # type: ignore[union-attr]
    assert matching_csv(c["mitm"]).name == "MITM_attack.csv"  # type: ignore[union-attr]
    assert matching_csv(c["ransom"]) is None
    assert attack_name(c["mitm"]) == "MITM (ARP spoofing + DNS) Attack"
    assert csv_hosts(matching_csv(c["xss"])) == {"192.168.0.170", "192.168.0.101", "192.168.0.128"}  # type: ignore[arg-type]


def test_weak_labels(tmp_path: Path) -> None:
    c = mk(tmp_path)
    idx, rep = build_indexes(c.values(), Taxonomy.load())
    assert idx[str(c["normal"])].lookup(key("192.168.0.101", "192.168.0.128"), 0).attack_category == "benign"  # type: ignore[union-attr]
    xss = idx[str(c["xss"])]
    hit = xss.lookup(key("192.168.0.170", "192.168.0.128"), 0)
    assert hit is not None and hit.attack_category == "web_attack" and hit.label == "XSS attacks"
    assert xss.lookup(key("192.168.0.101", "192.168.0.128"), 0) is None  # background sensor traffic -> unknown
    assert rep["attack_files"]["XSS attacks.pcap"]["attackers"] == ["192.168.0.170"]  # type: ignore[index]
    assert idx[str(c["mitm"])].lookup(key("192.168.0.66", "192.168.0.101"), 0).attack_category == "infiltration"  # type: ignore[union-attr]
    assert idx[str(c["ransom"])].lookup(key("192.168.0.170", "192.168.0.128"), 0) is None  # no csv -> unknown


def test_overrides_and_taxonomy_for_all_names(tmp_path: Path) -> None:
    c = mk(tmp_path)
    idx, _ = build_indexes(c.values(), Taxonomy.load(), overrides={"Ransomware attack.pcap": ["192.168.0.99"]})
    assert idx[str(c["ransom"])].lookup(key("192.168.0.99", "192.168.0.128"), 0).attack_category == "malware_other"  # type: ignore[union-attr]
    tax = Taxonomy.load()
    expect = {"DDoS ICMP Flood attack": "ddos", "DDoS_HTTP_Flood_attack": "ddos", "DDoS UDP Flood attack": "ddos",
              "DDoS TCP SYN Flood attack": "ddos", "Port Scanning attack": "portscan", "OS Fingerprinting attack": "portscan",
              "Vulnerability scanner attack": "portscan", "Password attacks": "bruteforce", "SQL injection attack": "web_attack",
              "XSS attacks": "web_attack", "Uploading attack": "web_attack", "Backdoor attack": "botnet_c2",
              "Ransomware attack": "malware_other", "MITM (ARP spoofing + DNS) Attack": "infiltration"}
    for raw, cat in expect.items():
        assert tax.category("edge_iiotset", raw) == cat, raw
