"""CNS2022 (Liu, Engelen et al.) corrected CSE-CIC-IDS2018 labelling applied to our feature tables."""

from __future__ import annotations

import json
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from nids.datasets import cse2018_cns2022 as cns

SSH_T = 1518631400 * 10**6  # Wed 14-02 inside the SSH window (us)
FRI_T = 1518790400 * 10**6  # Fri 16-02 inside the scheduled "SlowHTTPTest" window = failed FTP-Patator
HULK_T = 1518803200 * 10**6

# (uid, src, sport, dst, dport, proto, ts, fwd_len_max, bwd_len_max, fwd_pkts, rst, old label)
FLOWS = [
    (1, "13.58.98.64", 50000, "172.31.69.25", 22, 6, SSH_T, 300, 400, 30, 0, "bruteforce"),  # real SSH brute force
    (2, "13.58.98.64", 50001, "172.31.69.25", 22, 6, SSH_T + 1, 60, 60, 3, 0, "bruteforce"),  # handshake only
    (3, "13.59.126.31", 50002, "172.31.69.25", 21, 6, FRI_T, 70, 90, 5, 0, "dos"),  # schedule said SlowHTTPTest
    (4, "18.219.193.20", 50003, "172.31.69.25", 80, 6, HULK_T, 500, 1500, 4, 0, "dos"),  # Hulk
    (5, "172.31.64.10", 50004, "8.8.8.8", 53, 17, SSH_T, 70, 120, 1, 0, "benign"),  # unrelated
]


def _write(d: Path, table: str, rows: list[dict[str, object]]) -> None:
    (d / table).mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.Table.from_pylist(rows), d / table / "cap1.parquet")


def _dataset(tmp: Path) -> Path:
    d = tmp / "in"
    flows, early = [], []
    for uid, s, sp, r, rp, pr, ts, fl, bl, fp, rst, old in FLOWS:
        ident = {"flow_uid": uid, "id_proto": pr, "id_init_addr": s, "id_init_port": sp, "id_resp_addr": r,
                 "id_resp_port": rp, "first_ts_us": ts, "label_raw": old, "label": old, "label_source": None,
                 "label_matched": True}
        flows.append({**ident, "duration_us": 1000, "fwd_pkts": fp, "bwd_pkts": 3, "fwd_len_max": fl,
                      "bwd_len_max": bl, "rst_cnt": rst})
        early.append({**ident, "reached_window": True, "f0": 1})
    # an early row inside the Hulk window with no full-flow counterpart -> unresolved
    early.append({**early[3], "flow_uid": 99, "first_ts_us": HULK_T + 5})
    _write(d, "flows", flows)
    _write(d, "early_w5", early)
    (d / "_done").mkdir()
    (d / "_done" / "cap1.json").write_text(json.dumps({"capture": "cap1"}))
    return d


def test_cns2022_relabel(tmp_path: Path) -> None:
    out = tmp_path / "out"
    rep = cns.relabel(_dataset(tmp_path), out, tables=["early_w5", "flows"], log=lambda s: None)
    f = pq.read_table(out / "flows" / "cap1.parquet").to_pandas().set_index("flow_uid")
    assert f.loc[1, "label"] == "bruteforce" and f.loc[1, "label_raw"] == "SSH-BruteForce"
    assert f.loc[2, "label"] == "unknown" and f.loc[2, "label_raw"] == "SSH-BruteForce - Attempted"  # no payload
    assert f.loc[3, "label"] == "unknown" and f.loc[3, "label_raw"] == "FTP-BruteForce - Attempted"  # not DoS
    assert f.loc[4, "label"] == "dos" and f.loc[5, "label"] == "benign"
    e = pq.read_table(out / "early_w5" / "cap1.parquet").to_pandas().set_index("flow_uid")
    assert (e.loc[[1, 2, 3, 4, 5], "label"] == f.loc[[1, 2, 3, 4, 5], "label"]).all()  # inherited via flow_uid
    assert e.loc[99, "label"] == "unknown" and not e.loc[99, "label_matched"]
    assert rep["changes"]["flows"]["dos->unknown"] == 1
    assert json.loads((out / "_done" / "cap1.json").read_text())["label_counts"]["flows"]["unknown"] == 2


def test_cns2022_refuses_in_place(tmp_path: Path) -> None:
    d = _dataset(tmp_path)
    with pytest.raises(SystemExit):
        cns.relabel(d, d, log=lambda s: None)


def test_rules_transcribed_completely() -> None:
    assert len(cns.RULES) == 70  # label_flows calls in the CNS2022 notebook
    assert all(r.start_ns <= r.end_ns for r in cns.RULES)


def test_audit_flags_flows_that_depend_on_the_approximations(tmp_path: Path) -> None:
    d = _dataset(tmp_path)
    gold_t = 1518701300 * 10**6  # Thu 15-02 inside the GoldenEye window
    t = pq.read_table(d / "flows" / "cap1.parquet").to_pylist()
    t.append({**t[3], "flow_uid": 7, "id_init_addr": "18.219.211.138", "id_init_port": 50010, "first_ts_us": gold_t,
              "fwd_len_max": 400, "bwd_len_max": 1500, "rst_cnt": 1, "duration_us": 1_000_000})
    pq.write_table(pa.Table.from_pylist(t), d / "flows" / "cap1.parquet")
    rep = cns.audit(d, tmp_path / "audit", sample_per_rule=5, log=lambda s: None)
    by = rep["by_default_label"]
    # flow 2 (SSH, largest packet 60 B): no payload only if headers are > 40 B -> ambiguous; flow 1 (300 B) is not
    # flow 7 (GoldenEye, one RST): attempted if the initiator sent it, a real attack if the responder did
    assert by["unknown"]["ambiguous"] == 2 and by["bruteforce"]["ambiguous"] == 0
    assert rep["transitions"]["hdr40_rstfwd"]["unknown->bruteforce"] == 1
    assert rep["transitions"]["hdr80_rstbwd"]["unknown->dos"] == 1
    import pandas as pd

    s = pd.read_csv(tmp_path / "audit" / "audit_sample.csv")
    assert set(s.loc[s.ambiguous, "flow_uid"]) == {2, 7}


def test_pcap_check_uses_exact_payload_and_rst_direction(tmp_path: Path) -> None:
    import pandas as pd

    from nids.features.pcap import write_pcap
    from nids.testing.packets import ACK, PSH, RST, SYN, Pkt

    bot, vic = cns.DDOS_BOTS[0], "172.31.69.25"
    t_loic = 1519136100 * 10**6
    gold, t_gold = "18.219.211.138", 1518701300 * 10**6

    def pk(src: str, dst: str, sp: int, dp: int, fl: int, pay: int, t: int) -> tuple[int, bytes]:
        return t, Pkt(src, dst, 6, sp, dp, fl, 1000, pay).to_bytes()

    frames = [  # flow A: LOIC-HTTP, no request ever sent (header-only) -> attempted, as the approximation says
        pk(bot, vic, 40000, 80, SYN, 0, t_gold - 10), pk(bot, vic, 40000, 80, SYN, 0, t_loic),
        pk(vic, bot, 80, 40000, SYN | ACK, 0, t_loic + 1), pk(bot, vic, 40000, 80, ACK, 0, t_loic + 2),
        pk(vic, bot, 80, 40000, PSH | ACK, 900, t_loic + 3),
        # flow B: LOIC-HTTP with an 8-byte request in a 48-byte packet -> the approximation says no payload
        pk(bot, vic, 40001, 80, SYN, 0, t_loic + 10), pk(bot, vic, 40001, 80, PSH | ACK, 8, t_loic + 11),
        # flow C: one RST sent by the server: the check must attribute it to the responder
        pk(gold, vic, 40002, 80, PSH | ACK, 300, t_loic + 20), pk(vic, gold, 80, 40002, RST, 0, t_loic + 21)]
    frames = sorted(frames)
    cap = tmp_path / "pcaps" / "Tuesday-20-02-2018" / "pcap" / "UCAP172.31.69.25"
    cap.parent.mkdir(parents=True)
    write_pcap(cap, frames)
    base = {"id_proto": 6, "id_resp_addr": vic, "id_resp_port": 80, "bwd_len_max": 0, "rst_cnt": 0,
            "capture": "Tuesday-20-02-2018__pcap__UCAP172.31.69.25", "ambiguous": True}
    smp = pd.DataFrame([
        {**base, "flow_uid": 1, "id_init_addr": bot, "id_init_port": 40000, "first_ts_us": t_loic, "duration_us": 3,
         "fwd_pkts": 2, "bwd_pkts": 2, "fwd_len_max": 40, "rule": "DDoS-LOIC-HTTP - Attempted",
         "label_cns2022": "unknown"},
        {**base, "flow_uid": 2, "id_init_addr": bot, "id_init_port": 40001, "first_ts_us": t_loic + 10,
         "duration_us": 1, "fwd_pkts": 2, "bwd_pkts": 0, "fwd_len_max": 48, "rule": "DDoS-LOIC-HTTP - Attempted",
         "label_cns2022": "unknown"},
        {**base, "flow_uid": 3, "id_init_addr": gold, "id_init_port": 40002, "first_ts_us": t_loic + 20,
         "duration_us": 1, "fwd_pkts": 1, "bwd_pkts": 1, "fwd_len_max": 340, "rst_cnt": 1,
         "rule": "DoS GoldenEye - Attempted", "label_cns2022": "unknown"}])
    smp.to_csv(tmp_path / "s.csv", index=False)
    rep = cns.pcap_check(tmp_path / "s.csv", tmp_path / "pcaps", tmp_path / "out", log=lambda s: None)
    r = pd.read_csv(tmp_path / "out" / "pcap_check.csv").set_index("flow_uid")
    assert rep["flows_checked"] == 3 and r.packets_match.all()
    assert r.loc[1, "label_exact"] == "unknown" and r.loc[1, "agree"]
    assert r.loc[2, "label_exact"] == "ddos" and not r.loc[2, "agree"]  # the 8-byte request was real payload
    assert r.loc[3, "pcap_fwd_rst"] == 0 and r.loc[3, "pcap_bwd_rst"] == 1


def test_label_variants_separate_removals_from_additions(tmp_path: Path) -> None:
    sched = _dataset(tmp_path)
    corr = tmp_path / "corr"
    cns.relabel(sched, corr, tables=["early_w5", "flows"], log=lambda s: None)
    # make flow 5 a newly identified attack in the corrected labels (benign under the schedule)
    f = pq.read_table(corr / "flows" / "cap1.parquet").to_pandas()
    f.loc[f.flow_uid == 5, "label"] = "infiltration"
    # flow 4: unlabelled (unknown) under the schedule, an attack after correction (like the infiltration scans)
    f.loc[f.flow_uid == 4, "label"] = "botnet_c2"
    pq.write_table(pa.Table.from_pandas(f, preserve_index=False), corr / "flows" / "cap1.parquet")
    s = pq.read_table(sched / "flows" / "cap1.parquet").to_pandas()
    s.loc[s.flow_uid == 4, "label"] = "unknown"
    pq.write_table(pa.Table.from_pandas(s, preserve_index=False), sched / "flows" / "cap1.parquet")
    drop = tmp_path / "drop"
    rep = cns.label_variant(sched, corr, drop, "drop_attempted", tables=["flows"], log=lambda s: None)
    d = pq.read_table(drop / "flows" / "cap1.parquet").to_pandas().set_index("flow_uid")
    assert d.loc[2, "label"] == "unknown" and d.loc[3, "label"] == "unknown"  # attempted removed
    assert d.loc[1, "label"] == "bruteforce" and d.loc[5, "label"] == "benign"  # no additions
    assert d.loc[4, "label"] == "unknown"  # no additions from unknown either
    assert rep["changes_vs_schedule"] == {"flows:bruteforce->unknown": 1, "flows:dos->unknown": 1}
    add = tmp_path / "add"
    cns.label_variant(sched, corr, add, "add_new", tables=["flows"], log=lambda s: None)
    a = pq.read_table(add / "flows" / "cap1.parquet").to_pandas().set_index("flow_uid")
    assert a.loc[5, "label"] == "infiltration" and a.loc[2, "label"] == "bruteforce"  # additions only
    assert a.loc[4, "label"] == "botnet_c2"  # unknown under the schedule -> added
    counts = json.loads((add / "_done" / "cap1.json").read_text())["label_counts"]["flows"]
    assert counts["infiltration"] == 1 and counts["bruteforce"] == 2 and counts["botnet_c2"] == 1
    both = tmp_path / "both"
    cns.label_variant(sched, corr, both, "both", tables=["flows"], log=lambda s: None)
    bo = pq.read_table(both / "flows" / "cap1.parquet").to_pandas().set_index("flow_uid")
    for u in bo.index:  # exactly the union of the two variants' changes
        exp = d.loc[u, "label"] if d.loc[u, "label"] != s.set_index("flow_uid").loc[u, "label"] else a.loc[u, "label"]
        assert bo.loc[u, "label"] == exp
    assert bo.loc[2, "label"] == "unknown" and bo.loc[5, "label"] == "infiltration" and bo.loc[4, "label"] == "botnet_c2"
    with pytest.raises(SystemExit):
        cns.label_variant(sched, corr, corr, "add_new")
