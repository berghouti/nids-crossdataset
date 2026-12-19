from __future__ import annotations

import json
from pathlib import Path

import pyarrow.parquet as pq

from nids.datasets.extract_local import find_pcaps, main
from nids.datasets.synthetic import make_synthetic_dataset


def test_cic2017_style_local_extraction_end_to_end(tmp_path: Path, capsys) -> None:  # type: ignore[no-untyped-def]
    info = make_synthetic_dataset(tmp_path / "raw", seed=7, tz_hours=3)
    # extensionless capture next to the normal ones must also be found (detected by magic bytes)
    first = Path(info["captures"][0])  # type: ignore[index]
    (tmp_path / "raw" / "pcap" / "nested").mkdir()
    (tmp_path / "raw" / "pcap" / "nested" / "capNoExt").write_bytes(first.read_bytes())
    (tmp_path / "raw" / "pcap" / "notes.txt").write_text("not a capture")
    assert len(find_pcaps(tmp_path / "raw" / "pcap")) == len(info["captures"]) + 1  # type: ignore[arg-type]

    out = tmp_path / "features"
    rc = main(["--pcaps", str(tmp_path / "raw" / "pcap"), "--labels", str(tmp_path / "raw" / "labels"),
               "--out", str(out), "--workers", "2", "--keep-tables", "early_w5,flows"])
    assert rc == 0
    summ = json.loads((out / "extraction_summary.json").read_text())
    agg = summ["aggregate"]["cic_ids2017"]
    assert agg["files"] == len(info["captures"]) + 1  # type: ignore[arg-type]
    assert agg["matched"] / (agg["matched"] + agg["unmatched"]) > 0.95
    assert set(agg["rows"]) == {"early_w5", "flows"}
    cal = summ["calibration"]
    assert cal and all(v["best_offset_h"] == 3 for v in cal.values())  # hidden CSV clock offset measured
    assert summ["config"]["datasets"]["cic_ids2017"]["labels"]["kind"] == "cic"
    ds = out / "cic_ids2017"
    assert sorted(p.name for p in ds.iterdir()) == ["_done", "early_w5", "flows"]
    labels = set()
    for f in (ds / "flows").glob("*.parquet"):
        labels |= set(pq.read_table(f, columns=["label"]).column(0).to_pylist())
    assert {"benign"} < labels
    # resume: nothing left to do
    capsys.readouterr()
    assert main(["--pcaps", str(tmp_path / "raw" / "pcap"), "--labels", str(tmp_path / "raw" / "labels"),
                 "--out", str(out), "--workers", "2"]) == 0
    assert "0 tasks to process" in capsys.readouterr().out


def test_no_labels_and_trial_mode(tmp_path: Path) -> None:
    info = make_synthetic_dataset(tmp_path / "raw", seed=3)
    out = tmp_path / "f"
    assert main(["--pcaps", str(tmp_path / "raw" / "pcap"), "--out", str(out), "--workers", "1",
                 "--max-packets", "50", "--dataset", "my_lab"]) == 0
    agg = json.loads((out / "extraction_summary.json").read_text())["aggregate"]["my_lab"]
    assert agg["files"] == len(info["captures"]) and agg["matched"] == 0  # type: ignore[arg-type]
    assert agg["frames"] <= 51 * len(info["captures"])  # limit + the one frame read before stopping  # type: ignore[arg-type]


def test_windows_spawn_start_method(tmp_path: Path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    """Windows has no fork: workers are spawned and receive the label index through the pool initializer."""
    import nids.datasets.extract_local as el

    monkeypatch.setattr(el.platform, "system", lambda: "Windows")
    make_synthetic_dataset(tmp_path / "raw", seed=5, tz_hours=3, flows_per_day=60)
    out = tmp_path / "f"
    assert el.main(["--pcaps", str(tmp_path / "raw" / "pcap"), "--labels", str(tmp_path / "raw" / "labels"),
                    "--out", str(out), "--workers", "2"]) == 0
    agg = json.loads((out / "extraction_summary.json").read_text())["aggregate"]["cic_ids2017"]
    assert agg["files"] == 2 and agg["matched"] / (agg["matched"] + agg["unmatched"]) > 0.95


def _zeek_line(ts: float, src: str, sp: int, dst: str, dp: int, label: str, detail: str) -> str:
    return (f"{ts:.6f}\tC{sp}\t{src}\t{sp}\t{dst}\t{dp}\ttcp\t-\t0.5\t0\t0\tS0\t-\t-\t0\tS\t1\t60\t0\t0"
            f"\t-   {label}   {detail}")  # IoT-23 quirk: last columns separated by spaces


ZEEK_HDR = ("#separator \\x09\n#fields\tts\tuid\tid.orig_h\tid.orig_p\tid.resp_h\tid.resp_p\tproto\tservice\tduration"
            "\torig_bytes\tresp_bytes\tconn_state\tlocal_orig\tlocal_resp\tmissed_bytes\thistory\torig_pkts\torig_ip_bytes"
            "\tresp_pkts\tresp_ip_bytes\ttunnel_parents   label   detailed-label\n")


def test_iot23_layout_per_scenario_zeek_labels(tmp_path: Path) -> None:
    """IoT-23: <scenario>/<capture>.pcap + <scenario>/bro/conn.log.labeled; each capture labelled from its own log."""
    from nids.features.pcap import write_pcap
    from nids.testing.packets import SYN, Pkt

    root = tmp_path / "IoTScenarios"
    t0 = 1525879831.0
    for n, (label, detail, port) in enumerate([("Malicious", "PartOfAHorizontalPortScan", 23), ("Benign", "-", 443)], 1):
        sc = root / f"CTU-IoT-Malware-Capture-{n}-1"
        (sc / "bro").mkdir(parents=True)
        pk, lines = [], []
        for i in range(40):
            ts = t0 + n * 1000 + i
            pk.append((int(ts * 1_000_000), Pkt("192.168.100.103", f"65.127.{n}.{i}", 6, 40000 + i, port, SYN, 1000).to_bytes()))
            lines.append(_zeek_line(ts, "192.168.100.103", 40000 + i, f"65.127.{n}.{i}", port, label, detail))
        write_pcap(sc / f"2018-05-0{n}-192.168.100.103.pcap", pk)
        (sc / "bro" / "conn.log.labeled").write_text(ZEEK_HDR + "\n".join(lines) + "\n")
    out = tmp_path / "f"
    assert main(["--pcaps", str(root), "--labels-kind", "zeek", "--dataset", "iot_23", "--out", str(out),
                 "--workers", "2"]) == 0
    summ = json.loads((out / "extraction_summary.json").read_text())
    assert summ["config"]["datasets"]["iot_23"]["labels"]["captures_with_labels"] == 2
    agg = summ["aggregate"]["iot_23"]
    assert agg["files"] == 2 and agg["matched"] == 80 and agg["unmatched"] == 0
    labels: dict[str, int] = {}
    for f in (out / "iot_23" / "flows").glob("*.parquet"):
        for v in pq.read_table(f, columns=["label"]).column(0).to_pylist():
            labels[v] = labels.get(v, 0) + 1
    assert labels == {"portscan": 40, "benign": 40}


def _iot23_layout(root: Path, flows_per_scenario: int = 300) -> None:
    from nids.features.pcap import write_pcap
    from nids.testing.packets import ACK, SYN, Pkt

    t0 = 1525879831.0
    for n, (label, detail, port) in enumerate([("Malicious", "PartOfAHorizontalPortScan", 23), ("Benign", "-", 443)], 1):
        sc = root / f"CTU-IoT-Malware-Capture-{n}-1"
        (sc / "bro").mkdir(parents=True)
        pk, lines = [], []
        for i in range(flows_per_scenario):
            ts = t0 + n * 10_000 + i * 0.5
            dst = f"65.{n}.{i // 250}.{i % 250}"
            pk.append((int(ts * 1_000_000), Pkt("192.168.100.103", dst, 6, 40000 + i, port, SYN, 1000).to_bytes()))
            pk.append((int(ts * 1_000_000) + 900, Pkt(dst, "192.168.100.103", 6, port, 40000 + i, SYN | ACK, 900).to_bytes()))
            pk.append((int(ts * 1_000_000) + 1900, Pkt("192.168.100.103", dst, 6, 40000 + i, port, ACK, 1000).to_bytes()))
            lines.append(_zeek_line(ts, "192.168.100.103", 40000 + i, dst, port, label, detail))
        write_pcap(sc / f"2018-05-0{n}-192.168.100.103.pcap", pk)
        (sc / "bro" / "conn.log.labeled").write_text(ZEEK_HDR + "\n".join(lines) + "\n")


def _rows(out: Path, table: str) -> list[tuple[object, ...]]:
    import pyarrow.dataset as pads

    t = pads.dataset(str(out / "iot_23" / table)).to_table().to_pandas()
    t = t.drop(columns=[c for c in t.columns if t[c].map(lambda v: hasattr(v, "__len__") and not isinstance(v, str)).any()])
    return sorted(t.astype(str).itertuples(index=False, name=None))


def test_sharded_extraction_is_identical_to_unsharded(tmp_path: Path) -> None:
    root = tmp_path / "IoTScenarios"
    _iot23_layout(root)
    common = ["--pcaps", str(root), "--labels-kind", "zeek", "--dataset", "iot_23", "--workers", "4"]
    assert main([*common, "--out", str(tmp_path / "plain")]) == 0
    assert main([*common, "--out", str(tmp_path / "sharded"), "--shards", "4", "--shard-min-gb", "0"]) == 0
    sharded_markers = list((tmp_path / "sharded" / "iot_23" / "_done").glob("*__s0*of04.json"))
    assert len(sharded_markers) == 8  # 2 captures x 4 shards
    for table in ("early_w5", "flows"):
        assert _rows(tmp_path / "plain", table) == _rows(tmp_path / "sharded", table), table
    a = json.loads((tmp_path / "plain" / "extraction_summary.json").read_text())["aggregate"]["iot_23"]
    b = json.loads((tmp_path / "sharded" / "extraction_summary.json").read_text())["aggregate"]["iot_23"]
    for k in ("files", "frames", "ok", "matched", "unmatched", "rows"):
        assert a[k] == b[k], k
    assert a["files"] == 2 and a["unmatched"] == 0
    # resume: all shards done -> nothing to do
    assert main([*common, "--out", str(tmp_path / "sharded"), "--shards", "4", "--shard-min-gb", "0"]) == 0


def test_only_matches_scenario_folder(tmp_path: Path) -> None:
    root = tmp_path / "IoTScenarios"
    _iot23_layout(root, 20)
    out = tmp_path / "o"
    assert main(["--pcaps", str(root), "--labels-kind", "zeek", "--dataset", "iot_23", "--out", str(out),
                 "--workers", "1", "--only", "Capture-2-1"]) == 0
    done = [p.name for p in (out / "iot_23" / "_done").glob("*.json")]
    assert len(done) == 1 and done[0].startswith("CTU-IoT-Malware-Capture-2-1")
