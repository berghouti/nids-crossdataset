from __future__ import annotations

import json
from pathlib import Path

import pytest

pa = pytest.importorskip("pyarrow")
pq = pytest.importorskip("pyarrow.parquet")

from nids.datasets.cic_relabel import relabel  # noqa: E402

T0 = 1499430600 * 1_000_000  # 2017-07-07 12:30:00 UTC
HDR = "Flow ID,Src IP,Src Port,Dst IP,Dst Port,Protocol,Timestamp,Flow Duration,Label,Attempted Category\n"
FLOWS = [  # (init, iport, resp, rport, t_offset_s, old label)
    ("172.16.0.1", 40000, "192.168.10.50", 80, 0, "DDoS"),
    ("172.16.0.1", 40001, "192.168.10.50", 80, 10, "DDoS"),
    ("192.168.10.5", 50000, "8.8.8.8", 53, 20, "BENIGN"),
    ("192.168.10.9", 50001, "1.1.1.1", 443, 30, None),
]


def _table(n: int, extra: str) -> object:
    rows = FLOWS[:n]
    return pa.table({
        "flow_uid": pa.array([f"u{i}" for i in range(n)]),
        "id_proto": pa.array([6] * n, pa.int64()),
        "id_init_addr": [r[0] for r in rows], "id_init_port": pa.array([r[1] for r in rows], pa.int64()),
        "id_resp_addr": [r[2] for r in rows], "id_resp_port": pa.array([r[3] for r in rows], pa.int64()),
        "first_ts_us": pa.array([T0 + r[4] * 1_000_000 for r in rows], pa.int64()),
        "label_raw": pa.array([r[5] for r in rows], pa.string()),
        "label": pa.array(["ddos" if r[5] == "DDoS" else "benign" if r[5] else "unknown" for r in rows]),
        "label_source": pa.array([None] * n, pa.string()), "label_matched": pa.array([r[5] is not None for r in rows]),
        extra: pa.array(list(range(n)), pa.int64()),
    })


def test_relabel_writes_copy_with_corrected_labels(tmp_path: Path) -> None:
    feat = tmp_path / "orig" / "cic_ids2017"
    for t in ("flows", "early_w5"):
        (feat / t).mkdir(parents=True)
        pq.write_table(_table(4, "fwd_pkts"), feat / t / "Friday.parquet")
    (feat / "_done").mkdir()
    (feat / "_done" / "Friday.json").write_text(json.dumps({"capture_file": "Friday.pcap", "label_counts": {}}))
    lab = tmp_path / "labels"
    lab.mkdir()
    # CSV local time = UTC - 3 h; second DDoS flow is an attempted attack; third flow becomes benign.
    (lab / "friday.csv").write_text(HDR
        + "a,172.16.0.1,40000,192.168.10.50,80,6,2017-07-07 09:30:00.000000,1000,DDoS,-1\n"
        + "b,172.16.0.1,40001,192.168.10.50,80,6,2017-07-07 09:30:10.000000,1000,DDoS,3\n"
        + "c,192.168.10.5,50000,8.8.8.8,53,6,2017-07-07 09:30:20.000000,1000,BENIGN,-1\n")
    out = tmp_path / "new" / "cic_ids2017"
    rep = relabel(feat, lab, out, tables=["flows", "early_w5"], log=lambda s: None)

    assert rep["captures"]["Friday"]["offset_h"] == 3
    for t in ("flows", "early_w5"):
        new = pq.read_table(out / t / "Friday.parquet")
        assert new.column("label_raw").to_pylist() == ["DDoS", "DDoS - Attempted", "BENIGN", None]
        assert new.column("label").to_pylist() == ["ddos", "unknown", "benign", "unknown"]
        assert new.column("flow_uid").to_pylist() == ["u0", "u1", "u2", "u3"]  # features/ids untouched
        assert new.column("fwd_pkts").to_pylist() == [0, 1, 2, 3]
    old = pq.read_table(feat / "flows" / "Friday.parquet")
    assert old.column("label_raw").to_pylist()[1] == "DDoS"  # original never modified
    m = json.loads((out / "_done" / "Friday.json").read_text())
    assert m["label_counts"]["early_w5"] == {"ddos": 1, "unknown": 2, "benign": 1}


def test_relabel_refuses_in_place(tmp_path: Path) -> None:
    feat = tmp_path / "cic_ids2017"
    (feat / "flows").mkdir(parents=True)
    with pytest.raises(SystemExit):
        relabel(feat, tmp_path, feat, tables=["flows"], log=lambda s: None)
