from __future__ import annotations

import datetime as dt
from pathlib import Path

import numpy as np

from nids.datasets import cse2018_labels as cl

H = 3600 * 1_000_000


def utc(day: str, hhmm: str, offset_h: float = 5.0) -> int:
    """UTC microseconds of a LOCAL schedule time, with utc = local + offset."""
    d = dt.date.fromisoformat(day)
    h, m = (int(x) for x in hhmm.split(":"))
    return int(dt.datetime(d.year, d.month, d.day, h, m, tzinfo=dt.UTC).timestamp()) * 1_000_000 + int(offset_h * H)


def labeller(offset_h: float = 5.0) -> cl.ScheduleLabeller:
    return cl.ScheduleLabeller(cl.load_schedule(), offset_us=int(offset_h * H))


def key(a: str, b: str) -> tuple[object, ...]:
    return (6, (a, 40000), (b, 21))


def test_schedule_loads_and_maps_every_row() -> None:
    s = cl.load_schedule()
    assert len(s) == 22 and {a.category for a in s} == {"bruteforce", "dos", "ddos", "web_attack", "infiltration", "botnet_c2"}
    ftp = s[0]
    assert ftp.label == "FTP-BruteForce" and {"172.31.70.4", "18.221.219.4"} <= ftp.attackers
    assert {"18.217.21.148", "172.31.69.25"} == ftp.victims


def test_rules_attack_unknown_benign() -> None:
    lab = labeller()
    inside = utc("2018-02-14", "11:00")
    assert lab.lookup(key("172.31.70.4", "172.31.69.25"), inside).label == "FTP-BruteForce"  # type: ignore[union-attr]
    assert lab.lookup(key("172.31.69.25", "18.221.219.4"), inside).attack_category == "bruteforce"  # type: ignore[union-attr]
    assert lab.lookup(key("172.31.70.4", "172.31.69.25"), utc("2018-02-14", "08:00")) is None  # attacker outside window
    assert lab.lookup(key("172.31.64.31", "172.31.69.25"), inside).attack_category == "benign"  # type: ignore[union-attr]
    # infiltration: internal traffic of the compromised host during the window -> unknown; outside -> benign
    assert lab.lookup(key("172.31.69.24", "172.31.64.10"), utc("2018-02-28", "11:00")) is None
    assert lab.lookup(key("172.31.69.24", "172.31.64.10"), utc("2018-02-28", "08:00")).attack_category == "benign"  # type: ignore[union-attr]
    assert lab.lookup(key("13.58.225.34", "172.31.69.24"), utc("2018-02-28", "11:00")).label == "Infilteration"  # type: ignore[union-attr]
    # same attacker (18.219.211.138) on two different days with different roles
    assert lab.lookup(key("18.219.211.138", "172.31.69.25"), utc("2018-02-15", "09:30")).label == "DoS attacks-GoldenEye"  # type: ignore[union-attr]
    assert lab.lookup(key("18.219.211.138", "172.31.69.23"), utc("2018-03-02", "10:30")).label == "Bot"  # type: ignore[union-attr]


def test_vectorised_equals_scalar() -> None:
    lab = labeller()
    rng = np.random.default_rng(0)
    hosts = ["172.31.70.4", "18.221.219.4", "172.31.69.25", "172.31.64.31", "18.218.115.60", "172.31.69.28",
             "13.58.225.34", "172.31.69.24", "172.31.64.10", "18.219.211.138", "172.31.69.23", "8.8.8.8"]
    days = ["2018-02-14", "2018-02-21", "2018-02-22", "2018-02-28", "2018-03-02"]
    n = 4000
    x = rng.choice(hosts, n)
    y = rng.choice(hosts, n)
    t = np.array([utc(rng.choice(days), f"{rng.integers(7, 18):02d}:{rng.integers(0, 60):02d}") for _ in range(n)])
    raw, cat, src, matched = lab.label_arrays(x, y, t)
    for i in range(n):
        m = lab.lookup(key(x[i], y[i]), int(t[i]))
        assert (m.label if m else None) == raw[i] and (m.attack_category if m else "unknown") == cat[i], (x[i], y[i], t[i])
        assert matched[i] == (m is not None)
    assert {"benign", "unknown"} < set(cat)


def test_calibrate_offset_recovers_hidden_shift() -> None:
    truth = labeller(5.0)
    rng = np.random.default_rng(1)
    xs, ys, ts = [], [], []
    for a in truth.attacks[:12]:
        att, vic = sorted(a.attackers)[0], sorted(a.victims)[0]
        for _ in range(50):
            xs.append(att)
            ys.append(vic)
            ts.append(a.start_local_us + truth.offset_us + int(rng.integers(0, a.end_local_us - a.start_local_us)))
    lab = labeller(0.0)
    best, counts = cl.calibrate_offset(lab, [(np.array(xs), np.array(ys), np.array(ts))])
    assert best == 5 * H and counts[5] == 600 and counts[0] < 600
    assert "*" in cl.summarize_offsets(counts)


def test_relabel_extracted_tables(tmp_path: Path) -> None:
    import pyarrow.parquet as pq

    from nids.datasets.pipeline import process_capture
    from nids.features.pcap import write_pcap
    from nids.testing.packets import ACK, SYN, Pkt

    t0 = utc("2018-02-14", "11:00")
    pk, t = [], t0
    for i in range(20):  # FTP brute force inside the window
        att, vic = "172.31.70.4", "172.31.69.25"
        for p in (Pkt(att, vic, 6, 50000 + i, 21, SYN, 1000), Pkt(vic, att, 6, 21, 50000 + i, SYN | ACK, 1000)):
            pk.append((t, p.to_bytes()))
            t += 1000
    for i in range(10):  # benign internal traffic
        pk.append((t, Pkt("172.31.64.31", "172.31.69.25", 6, 51000 + i, 80, SYN, 1000).to_bytes()))
        t += 1000
    cap = tmp_path / "cap.pcap"
    write_pcap(cap, pk)
    ds = tmp_path / "features" / "cse_cic_ids2018"
    process_capture(cap, ds, "cse_cic_ids2018", "Wednesday-14-02-2018__pcap__cap", None)
    before = pq.read_table(ds / "flows" / "Wednesday-14-02-2018__pcap__cap.parquet")
    assert set(before.column("label").to_pylist()) == {"unknown"}
    rep = cl.relabel_dataset(ds, labeller(5.0))
    after = pq.read_table(ds / "flows" / "Wednesday-14-02-2018__pcap__cap.parquet")
    assert rep["tables"]["flows"] == {"bruteforce": 20, "benign": 10}
    assert after.schema == before.schema.with_metadata(after.schema.metadata) and after.num_rows == before.num_rows
    assert set(after.column("label_raw").to_pylist()) == {"FTP-BruteForce", "Benign"}
    import json

    m = json.loads((ds / "_done" / "Wednesday-14-02-2018__pcap__cap.json").read_text())
    assert m["label_lookups"] == {"matched": 30, "unmatched": 0} and m["labels"]["offset_hours"] == 5.0


def _extracted(tmp_path: Path, names: list[str]) -> Path:
    from nids.datasets.pipeline import process_capture
    from nids.features.pcap import write_pcap
    from nids.testing.packets import ACK, SYN, Pkt

    pk = []
    for i in range(10):  # spread over the FTP window (10:32-12:09 local) so only the true offset fits all flows
        t = utc("2018-02-14", "10:40" if i < 5 else "12:00") + i * 1000
        for p in (Pkt("172.31.70.4", "172.31.69.25", 6, 50000 + i, 21, SYN, 1000),
                  Pkt("172.31.69.25", "172.31.70.4", 6, 21, 50000 + i, SYN | ACK, 1000)):
            pk.append((t, p.to_bytes()))
            t += 1000
    cap = tmp_path / "cap.pcap"
    write_pcap(cap, pk)
    ds = tmp_path / "features" / "cse_cic_ids2018"
    for n in names:
        process_capture(cap, ds, "cse_cic_ids2018", n, None, (5,))
    return ds


def test_relabel_resumable_local_copy_and_retry(tmp_path: Path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    import pyarrow.parquet as pq

    ds = _extracted(tmp_path, ["Wednesday-14-02-2018__pcap__UCAP172.31.69.25",
                               "Wednesday-14-02-2018__pcap__capPC1-172.31.64.31"])
    monkeypatch.setattr(cl.time, "sleep", lambda s: None)
    real = pq.read_schema
    fails = {"n": 0}

    def flaky(p, *a, **k):  # type: ignore[no-untyped-def]
        if fails["n"] < 2:
            fails["n"] += 1
            raise OSError("error stat()ing file")  # what Colab's Drive mount reports
        return real(p, *a, **k)

    monkeypatch.setattr(pq, "read_schema", flaky)
    lab = labeller(5.0)
    r1 = cl.relabel_dataset(ds, lab, local_tmp=tmp_path / "local", log=lambda s: None)
    assert fails["n"] == 2 and r1["files"] == 6 and r1["already_labelled"] == 0  # 3 tables x 2 captures
    assert r1["tables"]["flows"] == {"bruteforce": 20}
    assert not list((tmp_path / "local").iterdir())  # local scratch cleaned
    r2 = cl.relabel_dataset(ds, lab, log=lambda s: None)  # resumable: nothing rewritten, counts identical
    assert r2["files"] == 0 and r2["already_labelled"] == 6 and r2["tables"] == r1["tables"]
    r3 = cl.relabel_dataset(ds, labeller(4.0), log=lambda s: None)  # different offset -> relabelled again
    assert r3["files"] == 6


def test_calibration_files_pick_victim_captures(tmp_path: Path) -> None:
    ds = _extracted(tmp_path, ["Wednesday-14-02-2018__pcap__UCAP172.31.69.25-part1.pcap",
                               "Wednesday-14-02-2018__pcap__capPC1-172.31.64.31",
                               "Wednesday-14-02-2018__pcap__UCAP172.31.69.2"])
    names = [f.name for f in cl.calibration_files(ds, labeller(0.0))]
    assert names == ["Wednesday-14-02-2018__pcap__UCAP172.31.69.25-part1.pcap.parquet"]
    lab0 = labeller(0.0)
    off, counts = cl.calibrate_offset(lab0, cl.iter_flow_batches(ds, files=cl.calibration_files(ds, lab0)))
    assert off == 5 * H and counts[5] == 10
