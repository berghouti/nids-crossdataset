"""Leakage-safe splits, PCAP -> Parquet pipeline (end-to-end on a synthetic capture) and provenance helpers."""

from __future__ import annotations

import calendar
import http.server
import json
import threading
from pathlib import Path

import numpy as np
import pytest

from nids.datasets.labels import US
from nids.datasets.provenance import (
    check_budget,
    download_resumable,
    find_captures,
    load_manifests,
    sha256_file,
)
from nids.datasets.splits import (
    GroupSplit,
    HostHashSplit,
    TemporalSplit,
    capture_day,
    key_overlap,
    splitter_from_config,
    time_order_check,
)
from nids.features.early import SCHEMA, extract
from nids.features.pcap import iter_packets, write_pcap
from nids.testing.packets import ACK, FIN, SYN, Pkt, tcp_handshake

REPO = Path(__file__).resolve().parents[2]


def test_temporal_split_with_gap_per_group() -> None:
    ts = np.arange(0, 1000, dtype=np.int64) * 1_000_000  # one flow per second, 1000 s
    g = np.array(["d1"] * 1000)
    sp = TemporalSplit(train_frac=0.7, val_frac=0.15, gap_us=10_000_000).fit({"capture_day": g, "first_ts_us": ts})
    s = sp.assign({"capture_day": g, "first_ts_us": ts})
    assert (s[:700] == "train").all() and (s[700:710] == "gap").all() and (s[710:850] == "val").all()
    assert (s[850:860] == "gap").all() and (s[860:] == "test").all()
    chk = time_order_check(s, ts, g)
    assert chk["d1"]["train_before_test"]
    # unseen groups at assign time are excluded, not silently put in train
    s2 = sp.assign({"capture_day": np.array(["d2"]), "first_ts_us": np.array([5], dtype=np.int64)})
    assert s2.tolist() == ["exclude"]
    d = sp.to_dict()
    assert d["strategy"] == "temporal" and d["bounds"]["d1"] == [700_000_000, 850_000_000, 10_000_000]
    # short capture (100 s): the gap shrinks to 2% of its duration instead of swallowing val/test
    short = np.arange(0, 100, dtype=np.int64) * 1_000_000
    gs = np.array(["f"] * 100)
    ss = TemporalSplit(train_frac=0.7, val_frac=0.15, gap_us=30_000_000).fit({"capture_day": gs, "first_ts_us": short})
    out = ss.assign({"capture_day": gs, "first_ts_us": short})
    assert (out == "val").sum() >= 10 and (out == "test").sum() >= 10 and (out == "gap").sum() <= 6
    two = TemporalSplit(train_frac=0.5, val_frac=0.0, gap_us=0).fit({"capture_day": g, "first_ts_us": ts})
    assert set(two.assign({"capture_day": g, "first_ts_us": ts}).tolist()) == {"train", "test"}


def test_group_and_host_splits_and_overlap_probe() -> None:
    days = np.array(["mon", "tue", "wed", "thu"])
    gs = splitter_from_config({"strategy": "group", "group_col": "day", "mapping": {"mon": "train", "tue": "val",
                                                                                  "wed": "test"}})
    assert gs.fit({}).assign({"day": days}).tolist() == ["train", "val", "test", "exclude"]
    with pytest.raises(ValueError):
        GroupSplit("day", {"mon": "holdout"}).fit({})
    with pytest.raises(ValueError):
        splitter_from_config({"strategy": "random"})
    hosts = np.array([f"10.0.0.{i % 50}" for i in range(1000)])
    hs = HostHashSplit("host", seed=7).fit({})
    s = hs.assign({"host": hosts})
    for h in np.unique(hosts):
        assert len(set(s[hosts == h].tolist())) == 1  # all flows of a host in one split
    assert set(s.tolist()) <= {"train", "val", "test"}
    assert (HostHashSplit("host", seed=7).assign({"host": hosts}) == s).all()
    keys = np.array(["a", "a", "b", "c", "c"])
    ov = key_overlap(np.array(["train", "test", "train", "val", "gap"]), keys)
    assert ov == {"train&val": 0, "train&test": 1, "val&test": 0, "keys_total": 3}


def test_capture_day() -> None:
    ts = np.array([calendar.timegm((2017, 7, 3, 23, 30, 0, 0, 0, 0)) * US], dtype=np.int64)
    assert capture_day(ts).tolist() == ["2017-07-03"]
    assert capture_day(ts, tz_offset_s=3600).tolist() == ["2017-07-04"]


def synthetic_capture(tmp: Path) -> tuple[Path, list[Pkt], Path]:
    t0 = calendar.timegm((2017, 7, 4, 12, 0, 0, 0, 0, 0)) * US
    pk = tcp_handshake("172.16.0.1", "192.168.10.50", 52000, 21, t0=t0, rtt_us=500)
    pk += [Pkt("172.16.0.1", "192.168.10.50", 6, 52000, 21, FIN | ACK, 502, ts_us=t0 + 2000)]
    pk += [Pkt("192.168.10.3", "192.168.10.9", 17, 53, 40000, payload=40, ts_us=t0 + 3000 + i) for i in range(2)]
    pk += [Pkt("10.0.0.1", "10.0.0.2", 6, 1111, 80, SYN, 1000, ts_us=t0 + 5000)]  # unlabelled flow
    pk += [Pkt("10.0.0.1", "10.0.0.2", 6, 1111, 80, SYN, 1000, ts_us=t0 + 200 * US)]  # idle re-arm
    cap = tmp / "Tuesday-WorkingHours.pcap"
    write_pcap(cap, [(p.ts_us, p.to_bytes()) for p in pk])
    csv = tmp / "labels.csv"
    csv.write_text(" Source IP, Source Port, Destination IP, Destination Port, Protocol, Timestamp, Flow Duration, Label\n"
                   "192.168.10.50,21,172.16.0.1,52000,6,04/07/2017 12:00:00,2000,FTP-Patator\n"
                   "192.168.10.9,40000,192.168.10.3,53,17,04/07/2017 12:00:00,10,BENIGN\n")
    return cap, pk, csv


def test_process_capture_end_to_end(tmp_path: Path) -> None:
    pq = pytest.importorskip("pyarrow.parquet")
    from nids.datasets.cic import build_cic_index
    from nids.datasets.pipeline import capture_id, is_done, process_capture, sample_flows

    cap, pk, csv = synthetic_capture(tmp_path)
    idx = build_cic_index([csv], "cic_ids2017", ampm_ambiguous=False)
    cid = capture_id(cap, tmp_path)
    assert cid == "Tuesday-WorkingHours.pcap" and not is_done(tmp_path / "out", cid)
    assert len(sample_flows(cap)) == 3
    summary = process_capture(cap, tmp_path / "out", "cic_ids2017", cid, idx, (1, 3, 5), rows_per_group=2)
    assert is_done(tmp_path / "out", cid)
    marker = json.loads((tmp_path / "out" / "_done" / f"{cid}.json").read_text())
    assert marker["rows"] == summary["rows"] and marker["capture_stats"]["ok"] == len(pk)
    assert summary["rows"]["flows"] == 4 and summary["rows"]["seq"] == 4  # 3 flows + 1 re-armed flow
    early3 = pq.read_table(tmp_path / "out" / "early_w3" / f"{cid}.parquet").to_pylist()
    ref = list(extract(list(iter_packets(cap)), 3, True, idle_timeout_us=120_000_000))
    assert sorted(tuple(r[n] for n in SCHEMA.names) for r in early3) == sorted(tuple(r.features) for r in ref)
    by_port = {(r["id_resp_port"], r["first_ts_us"]): r for r in early3}
    ftp = next(r for (port, _), r in by_port.items() if port == 21)
    assert ftp["label"] == "bruteforce" and ftp["label_raw"] == "FTP-Patator" and not ftp["terminated"]
    assert ftp["id_init_addr"] == "172.16.0.1" and ftp["window_pkts"] == 3 and ftp["reached_window"]
    dns = next(r for (port, _), r in by_port.items() if port == 40000)  # initiator is the :53 side
    assert dns["label"] == "benign" and dns["window_pkts"] == 2 and not dns["reached_window"]
    unl = [r for (port, _), r in by_port.items() if port == 80]
    assert len(unl) == 2 and all(r["label"] == "unknown" and not r["label_matched"] for r in unl)
    flows = pq.read_table(tmp_path / "out" / "flows" / f"{cid}.parquet")
    seq = pq.read_table(tmp_path / "out" / "seq" / f"{cid}.parquet")
    assert flows.schema.metadata[b"schema_fp"].decode() == SCHEMA.fingerprint
    assert sorted(flows.column("flow_uid").to_pylist()) == sorted(seq.column("flow_uid").to_pylist())
    ftp_seq = next(r for r in seq.to_pylist() if r["id_resp_port"] == 21)
    assert ftp_seq["seq_len"] == [40, -40, 40, 40] and ftp_seq["seq_flags"][0] == SYN
    # flow_uid links the early row and the full flow row of the same occurrence
    ftp_flow = next(r for r in flows.to_pylist() if r["id_resp_port"] == 21)
    assert ftp_flow["flow_uid"] == ftp["flow_uid"] and ftp_flow["fwd_pkts"] == 3
    assert not list((tmp_path / "out").rglob("*.tmp"))


def test_process_capture_failure_leaves_no_partial_outputs(tmp_path: Path) -> None:
    pytest.importorskip("pyarrow")
    from nids.datasets.pipeline import is_done, process_capture

    bad = tmp_path / "bad.pcap"
    bad.write_bytes(b"not a pcap at all")
    with pytest.raises(ValueError):
        process_capture(bad, tmp_path / "out", "x", "bad", None, (1,))
    assert not is_done(tmp_path / "out", "bad")
    assert not [p for p in (tmp_path / "out").rglob("*") if p.is_file()]


def test_provenance_helpers(tmp_path: Path) -> None:
    f = tmp_path / "a" / "x.pcap"
    f.parent.mkdir()
    f.write_bytes(b"abc")
    (tmp_path / "a" / "notes.txt").write_text("x")
    (tmp_path / "a" / "y.pcapng.gz").write_bytes(b"z")
    assert sha256_file(f) == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    assert [p.name for p in find_captures(tmp_path)] == ["x.pcap", "y.pcapng.gz"]
    ok, _ = check_budget(tmp_path / "a", budget_bytes=1 << 20, min_free_bytes=0)
    assert ok
    ok, msg = check_budget(tmp_path / "a", budget_bytes=2, min_free_bytes=0)
    assert not ok and "budget" in msg
    mans = load_manifests(REPO / "kaggle" / "dataset_manifests")
    assert "cic_ids2017" in mans and "kaggle_slugs" in mans["cic_ids2017"]


class _RangeHandler(http.server.BaseHTTPRequestHandler):
    payload = bytes(range(256)) * 40

    def do_GET(self) -> None:  # noqa: N802 - stdlib API
        rng = self.headers.get("Range")
        start = int(rng.split("=")[1].rstrip("-")) if rng else 0
        body = self.payload[start:]
        self.send_response(206 if rng else 200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args: object) -> None:
        pass


def test_download_resumable_against_local_server(tmp_path: Path) -> None:
    srv = http.server.HTTPServer(("127.0.0.1", 0), _RangeHandler)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    try:
        url = f"http://127.0.0.1:{srv.server_address[1]}/file.bin"
        dest = tmp_path / "file.bin"
        (tmp_path / "file.bin.part").write_bytes(_RangeHandler.payload[:1000])  # interrupted earlier
        download_resumable(url, dest, chunk=333)
        assert dest.read_bytes() == _RangeHandler.payload and not (tmp_path / "file.bin.part").exists()
    finally:
        srv.shutdown()


def test_kaggle_input_dirs_handles_both_layouts(tmp_path: Path) -> None:
    from nids.datasets.provenance import kaggle_input_dirs

    for d in ("legacy-ds", "datasets/alice/edge-ds", "datasets/bob/nids-src", "notebooks/carol/prep-nb",
              "competitions/some-comp"):
        (tmp_path / d).mkdir(parents=True)
    m = kaggle_input_dirs(tmp_path)
    assert m["legacy-ds"] == tmp_path / "legacy-ds"
    assert m["edge-ds"] == m["alice/edge-ds"] == tmp_path / "datasets/alice/edge-ds"
    assert m["prep-nb"] == tmp_path / "notebooks/carol/prep-nb"
    assert m["some-comp"] == tmp_path / "competitions/some-comp"
    assert "datasets" not in m and "notebooks" not in m
