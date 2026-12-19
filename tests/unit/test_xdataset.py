from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

pytest.importorskip("lightgbm")

from nids.datasets.extract_local import main as extract  # noqa: E402
from nids.datasets.synthetic import make_synthetic_dataset  # noqa: E402
from nids.research import xdataset as xd  # noqa: E402


def _dataset(tmp: Path, seed: int) -> Path:
    raw = tmp / f"raw{seed}"
    make_synthetic_dataset(raw, seed=seed, tz_hours=3, flows_per_day=600)
    out = tmp / f"features{seed}"
    with contextlib.redirect_stdout(io.StringIO()):
        assert extract(["--pcaps", str(raw / "pcap"), "--labels", str(raw / "labels"), "--out", str(out),
                        "--workers", "2"]) == 0
    return out


def test_prepare_is_deterministic_and_split_temporally(tmp_path: Path) -> None:
    feats = _dataset(tmp_path, 3)
    a = xd.prepare(feats, "cic_ids2017", "early_w5", tmp_path / "a.parquet", benign_cap=300, attack_cap=100,
                   log=lambda s: None)
    b = xd.prepare(feats, "cic_ids2017", "early_w5", tmp_path / "b.parquet", benign_cap=300, attack_cap=100,
                   log=lambda s: None)
    da, db = pd.read_parquet(tmp_path / "a.parquet"), pd.read_parquet(tmp_path / "b.parquet")
    assert a["rows"] == b["rows"] and da.equals(db)  # hash sampling: same input -> same sample
    assert set(da["split"]) == {"train", "test"} and "unknown" not in set(da["label"])
    for _, g in da.groupby(["capture_file", "label"]):  # temporal: every train flow precedes every test flow
        tr, te = g[g["split"] == "train"], g[g["split"] == "test"]
        if len(tr) and len(te):
            assert tr["first_ts_us"].max() <= te["first_ts_us"].min()
    assert json.loads((tmp_path / "a.json").read_text())["rows"] == len(da)


def test_run_full_battery(tmp_path: Path) -> None:
    ins = []
    for seed, name in ((3, "dsA"), (11, "dsB")):
        feats = _dataset(tmp_path, seed)
        p = tmp_path / f"{name}.parquet"
        xd.prepare(feats, "cic_ids2017", "early_w5", p, benign_cap=400, attack_cap=200, name=name, log=lambda s: None)
        ins.append(p)
    out = tmp_path / "res"
    xd.run(ins, out, "early_w5", models=("lgbm",), seeds=(1,), max_train=2000, max_test=2000, log=lambda s: None)
    res = pd.read_csv(out / "results.csv")
    assert set(res["experiment"]) == {"E1_matrix", "E2_lodo", "E6_ablation", "E7_da"}
    e1 = res[res["experiment"] == "E1_matrix"]
    assert len(e1) == 4 and e1["pr_auc"].between(0, 1 + 1e-9).all()  # 2 train x 2 test
    assert set(res[res["experiment"] == "E7_da"]["method"].dropna()) == {
        "benign_quantile_norm", "drop_domain_predictive", "importance_weighting"}
    for f in ("E3_importance.csv", "E3_importance_rank_corr.csv", "E4_dataset_identifiability.csv", "E5_shift_ks.csv"):
        assert (out / f).stat().st_size > 0
    rep = (out / "report.md").read_text()
    for h in ("E1 lgbm - roc_auc", "E2 leave-one-dataset-out", "E3 feature attribution", "E4 dataset identifiability",
              "E6 ablation", "E7 label-free domain adaptation"):
        assert h in rep


def test_run_drop_groups(tmp_path: Path) -> None:
    ins = []
    for seed, name in ((3, "dsA"), (11, "dsB")):
        feats = _dataset(tmp_path, seed)
        p = tmp_path / f"{name}.parquet"
        xd.prepare(feats, "cic_ids2017", "early_w5", p, benign_cap=400, attack_cap=200, name=name, log=lambda s: None)
        ins.append(p)
    out = tmp_path / "res"
    xd.run(ins, out, "early_w5", models=("lgbm",), seeds=(1,), max_train=2000, max_test=2000,
           drop_groups=("os_fingerprint",), log=lambda s: None)
    imp = pd.read_csv(out / "E3_importance.csv", index_col=0)
    assert not {"win_init_fwd", "win_init_bwd", "flags_first"} & set(imp.index)
    res = pd.read_csv(out / "results.csv")
    assert "-os_fingerprint" not in set(res["features"])  # nothing left to ablate in that group
    with pytest.raises(SystemExit):
        xd.run(ins, out, "early_w5", drop_groups=("nope",), log=lambda s: None)


def test_prepare_fixed_population_same_flows(tmp_path: Path) -> None:
    feats = _dataset(tmp_path, 3)
    got = {}
    pop = "early_w1,early_w5,early_w10,flows"
    for table in ("early_w1", "early_w5", "early_w10", "flows"):
        o = tmp_path / f"{table}.parquet"
        info = xd.prepare(feats, "cic_ids2017", table, o, benign_cap=300, attack_cap=100, population=pop,
                          log=lambda s: None)
        assert info["population"] == pop.split(",")
        d = pd.read_parquet(o)
        got[table] = set(zip(d["capture_file"], d["first_ts_us"], d["label"], strict=True))
    assert got["early_w1"] == got["early_w5"] == got["early_w10"] == got["flows"]  # identical flows everywhere
    caches = list(tmp_path.glob("_population_*.parquet"))
    assert len(caches) == 1  # intersection computed once, reused by the other tables


def test_flow_boundaries_depend_on_window() -> None:
    """Why the population must be an intersection: 5-tuple reuse after a FIN at packets 6-10 starts a new flow at
    W=10 (FIN inside the window) but not at W=5 (flow already classified, not terminated)."""
    from dataclasses import dataclass

    from nids.features.flows import WindowRecord, extract_capture

    @dataclass
    class P:
        ts_us: int
        src: str
        dst: str
        sport: int
        dport: int
        proto: int
        flags: int
        l3_len: int = 60
        tcp_payload: bool = False
        win: int = 1000

    c, sv = ("10.0.0.1", 40000), ("10.0.0.2", 80)
    seq = [(c, sv, 0x02), (sv, c, 0x12), (c, sv, 0x10), (c, sv, 0x18), (sv, c, 0x18), (sv, c, 0x10),
           (c, sv, 0x11), (sv, c, 0x11), (c, sv, 0x10)]
    pkts = [P(t0 + i * 1000, a[0], b[0], a[1], b[1], 6, f, tcp_payload=f == 0x18)
            for t0 in (0, 1_000_000, 2_000_000) for i, (a, b, f) in enumerate(seq)]
    n = {5: 0, 10: 0}
    for r in extract_capture(pkts, (5, 10)):
        if isinstance(r, WindowRecord):
            n[r.window] += 1
    assert n == {5: 1, 10: 3}


def test_explain_indicative_values(tmp_path: Path) -> None:
    ins = []
    for seed, name in ((3, "dsA"), (11, "dsB")):
        feats = _dataset(tmp_path, seed)
        p = tmp_path / f"{name}.parquet"
        xd.prepare(feats, "cic_ids2017", "early_w5", p, benign_cap=400, attack_cap=200, name=name, log=lambda s: None)
        ins.append(p)
    res = xd.explain(ins, tmp_path / "ex", min_count=5, log=lambda s: None)
    assert set(res["source"]) == {"dsA", "dsB"} and (tmp_path / "ex" / "explain.md").exists()
    assert res["target_benign_on_values"].between(0, 1).all()


def test_popcheck_reports_population_coverage(tmp_path: Path) -> None:
    feats = _dataset(tmp_path, 3)
    res = xd.popcheck(feats, "cic_ids2017", "early_w5", "early_w10", log=lambda s: None)
    assert res["population"].sum() > 0 and (res["missing"] >= 0).all()


def test_interact_mechanism_report(tmp_path: Path) -> None:
    pytest.importorskip("shap")
    pop = "early_w5,early_w10"
    d = tmp_path / "in"
    for seed, name in ((3, "dsA"), (11, "dsB")):
        feats = _dataset(tmp_path / name, seed)
        for t in ("early_w5", "early_w10"):
            xd.prepare(feats, "cic_ids2017", t, d / f"{name}_{t}.parquet", benign_cap=400, attack_cap=200,
                       name=name, population=pop, log=lambda s: None)
    res = xd.interact(d, tmp_path / "out", "dsA", "dsB", seeds=[1, 2], n_shap=50, n_interact=40, log=lambda s: None)
    assert set(res["perf"]["table"]) == {"early_w5", "early_w10"}
    assert set(res["perf"]["len_group"]) >= {"all"}
    assert not res["pairs"].empty and (tmp_path / "out" / "interact.md").exists()


def test_eligibility_counts_are_nested(tmp_path: Path) -> None:
    feats = _dataset(tmp_path, 4)
    tables = ["early_w1", "early_w5", "early_w10", "flows"]
    df = xd.eligibility(feats, "cic_ids2017", tables, tmp_path / "elig", log=lambda s: None)
    assert (tmp_path / "elig" / "eligibility_cic_ids2017.csv").exists()
    row = df.loc["ALL (excl. unknown)"]
    assert row["all_flows"] > 0
    # the population is an intersection, so it can never exceed any window's eligible count
    for t in ("early_w1", "early_w5", "early_w10"):
        assert row["population"] <= row[f"eligible_{t}"]
    assert row["eligible_early_w10"] <= row["eligible_early_w1"]  # a flow reaching 10 packets reached 1
    assert 0 < row["population_share"] <= 1.0


def test_compare_ablates_with_each_model_and_resumes(tmp_path: Path) -> None:
    ins = []
    for seed in (3, 4):
        feats = _dataset(tmp_path, seed)
        o = tmp_path / f"p{seed}.parquet"
        xd.prepare(feats, "cic_ids2017", "early_w5", o, benign_cap=300, attack_cap=100, log=lambda s: None,
                   name=f"ds{seed}")
        ins.append(o)
    out = tmp_path / "cmp"
    models = ["rf_kernel", "et_kernel", "logreg"]  # mlp/ftt need PyTorch (Kaggle only)
    d = xd.compare(ins, out, "early_w5", models, [1], groups=["os_fingerprint"], log=lambda s: None)
    assert set(d["model"]) == set(models)
    ab = d[d.experiment == "E6_ablation"]
    assert set(ab["model"]) == set(models) and set(ab["features"]) == {"-os_fingerprint"}  # not LightGBM
    assert {"E1_matrix", "E2_lodo"} <= set(d.experiment)
    n = len(d)
    assert len(xd.compare(ins, out, "early_w5", models, [1], groups=["os_fingerprint"], log=lambda s: None)) == n


def test_calibrate_target_side(tmp_path: Path) -> None:
    ins = []
    for seed in (3, 4):
        feats = _dataset(tmp_path, seed)
        o = tmp_path / f"p{seed}.parquet"
        xd.prepare(feats, "cic_ids2017", "early_w5", o, benign_cap=300, attack_cap=100, log=lambda s: None,
                   name=f"ds{seed}")
        ins.append(o)
    out = tmp_path / "cal"
    d = xd.calibrate(ins, out, "early_w5", ["kernel"], [1], n_cal=[20, 50], contamination=[0.1], n_aug=[30],
                     log=lambda s: None)
    assert set(d["method"]) == {"source", "benign", "contaminated", "augment_source", "augment_benign"}
    assert (d["train"] != d["test"]).all() and len(set(d["test"])) == 2
    src = d[d.method == "source"]
    # recalibration changes only the threshold: the ranking (ROC-AUC) of the source model is unchanged
    for m in ("benign", "contaminated"):
        for (a, b), g in d[d.method == m].groupby(["train", "test"]):
            assert np.allclose(g.roc_auc, src[(src.train == a) & (src.test == b)].roc_auc.iloc[0])
    assert (d[d.method == "benign"].n_used <= d[d.method == "benign"].n_adapt).all()
    assert set(d[d.method == "benign"].n_adapt) == {20, 50}  # not overwritten by the test-set size
    n = len(d)
    assert len(xd.calibrate(ins, out, "early_w5", ["kernel"], [1], n_cal=[20, 50], contamination=[0.1],
                            n_aug=[30], log=lambda s: None)) == n  # resumes, nothing recomputed


def test_calibrate_in_domain_rows(tmp_path: Path) -> None:
    ins = []
    for seed in (3, 4):
        feats = _dataset(tmp_path, seed)
        o = tmp_path / f"p{seed}.parquet"
        xd.prepare(feats, "cic_ids2017", "early_w5", o, benign_cap=300, attack_cap=100, log=lambda s: None,
                   name=f"ds{seed}")
        ins.append(o)
    d = xd.calibrate(ins, tmp_path / "cal", "early_w5", ["kernel"], [1], n_cal=[20], contamination=[], n_aug=[],
                     in_domain=True, log=lambda s: None)
    ind = d[d.method == "in_domain"]
    assert len(ind) == 2 and (ind.train == ind.test).all() and (d[d.method != "in_domain"].train
                                                                != d[d.method != "in_domain"].test).all()


def _two_prepared(tmp_path: Path) -> list[Path]:
    ins = []
    for seed in (3, 4):
        o = tmp_path / f"p{seed}.parquet"
        xd.prepare(_dataset(tmp_path, seed), "cic_ids2017", "early_w5", o, benign_cap=300, attack_cap=100,
                   log=lambda s: None, name=f"ds{seed}")
        ins.append(o)
    return ins


def test_calibrate_augmentation_contamination_and_weights(tmp_path: Path) -> None:
    ins = _two_prepared(tmp_path)
    d = xd.calibrate(ins, tmp_path / "cal", "early_w5", ["kernel"], [1], n_cal=[20], contamination=[], n_aug=[30],
                     aug_contamination=[0.1], aug_weight_total=5.0, log=lambda s: None)
    c = d[d.method == "augment_contaminated"]
    assert len(c) == 2 and (c.n_attack_in_aug == 3).all() and (c.n_used == 30).all()
    w = d[d.method == "augment_weighted"]
    assert len(w) == 2 and (w.aug_weight_total == 5.0).all()


def test_assert_disjoint_detects_overlap() -> None:
    a = pd.DataFrame({"x": [1, 2]}, index=[0, 1])
    b = pd.DataFrame({"x": [3]}, index=[1])
    with pytest.raises(AssertionError):
        xd._assert_disjoint(a, b)
    xd._assert_disjoint(a, pd.DataFrame({"x": [3]}, index=[5]))


def test_scores_saves_per_flow_scores_thresholds_and_baselines(tmp_path: Path) -> None:
    ins = _two_prepared(tmp_path)
    out = tmp_path / "sc"
    budget = xd.scores(ins, out, "early_w5", ["kernel"], [1], n_aug=20, n_cal=15, log=lambda s: None)
    files = sorted(out.glob("scores_*.parquet"))
    assert len(files) == 2
    f = pd.read_parquet(files[0])
    score_cols = [c for c in f.columns if c.count("|") == 3]
    assert {c.split("|")[3] for c in score_cols} == {"src", "aug", "tb"}
    assert {"capture_file", "label", "attack"} <= set(f.columns)
    thr = json.loads((out / "thresholds.json").read_text())
    assert all(np.isfinite(v["cal"]) for v in thr.values())
    assert all(b["n_aug"] == 20 and b["n_cal"] == 15 for b in budget.values())
    # E1 consistency: the source column reproduces the E1 ROC-AUC of the same seed
    e1 = xd.calibrate(ins, tmp_path / "c1", "early_w5", ["kernel"], [1], n_cal=[15], contamination=[], n_aug=[],
                      log=lambda s: None)
    from sklearn.metrics import roc_auc_score
    src = [c for c in score_cols if c.endswith("|src")][0]
    a = src.split("|")[1]
    tgt = files[0].stem.removeprefix("scores_")
    ref = e1[(e1.method == "source") & (e1.train == a) & (e1.test == tgt)].roc_auc.iloc[0]
    assert abs(roc_auc_score(f.attack, f[src]) - ref) < 1e-6
    # resume: nothing recomputed
    xd.scores(ins, out, "early_w5", ["kernel"], [1], n_aug=20, n_cal=15, log=lambda s: None)
    assert len(pd.read_parquet(files[0]).columns) == len(f.columns)


def test_split_manifest_reports_temporal_order(tmp_path: Path) -> None:
    m = xd.split_manifest(_two_prepared(tmp_path), tmp_path / "man", log=lambda s: None)
    assert m.within_label_temporal_order_ok.all()
    assert (tmp_path / "man" / "split_manifest.csv").exists()


def test_compare_shared_families_and_alt_population(tmp_path: Path) -> None:
    ins = _two_prepared(tmp_path)
    d = xd.compare(ins, tmp_path / "fam", "early_w5", ["kernel"], [1], groups=["termination"], shared_families=True,
                   log=lambda s: None)
    fam = d[d.experiment == "E15_family"]
    assert len(fam) == 2 and fam.families.notna().all()
    assert set(d[d.experiment == "E6_ablation"].features) == {"-termination"}
    # alt population: here the same tables, so every in-domain test flow is also in a training table and the
    # in-domain rows are skipped; the cross-dataset rows use the whole alt test split
    alt = xd.compare(ins, tmp_path / "alt", "early_w5", ["kernel"], [2], groups=[], test_inputs=ins, lodo=False,
                     log=lambda s: None)
    e1 = alt[alt.experiment == "E1_matrix"]
    assert len(e1) == 2 and (e1.train != e1.test).all() and (alt.test_population == "alt").all()
    assert "E2_lodo" not in set(alt.experiment)


def test_chrono_split_orders_captures_across_labels() -> None:
    df = pd.DataFrame({"capture_file": ["a"] * 10 + ["b"] * 10, "first_ts_us": list(range(10)) * 2,
                       "label": ["benign", "dos"] * 10})
    s = xd.chrono_split(df)
    for _, g in df.assign(split=s).groupby("capture_file"):
        assert g[g.split == "train"].first_ts_us.max() < g[g.split == "test"].first_ts_us.min()


def test_scores_groups_and_chrono(tmp_path: Path) -> None:
    ins = _two_prepared(tmp_path)
    out = tmp_path / "sc"
    xd.scores(ins, out, "early_w5", ["kernel"], [1], n_aug=20, n_cal=15, groups=["size"], chrono=True,
              log=lambda s: None)
    f = pd.read_parquet(sorted(out.glob("scores_*.parquet"))[0])
    assert {c.split("|")[3] for c in f.columns if c.count("|") == 3} == {"src", "src-size", "aug", "tb"}
