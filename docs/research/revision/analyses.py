"""Revision analyses that existing, verified outputs support (no retraining). Run from the repo root:
.venv/bin/python docs/research/revision/analyses.py > docs/research/revision/analyses.txt

Sections: [1] target-benign accounting (E8), [3] coverage losses (merging vs packet count), [5] direction-level
feature-group ablation, [12] sign-flip permutation check of the ablation tests, [13] achieved FPR of the calibration
operating points, [16] alert burden at hypothetical prevalences, [17] coverage-adjusted end-to-end recall (natural
population), [18] pooled training against deployable baselines. All numbers from full-precision CSVs."""
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

R = Path(__file__).parent.parent / "results"
TABLES = ["early_w1", "early_w5", "early_w10", "flows"]
S = {"cic_ids2017": "C", "cse_cic_ids2018": "S", "iot_23": "I"}
pd.set_option("display.width", 220)
pd.set_option("display.max_columns", 40)


def ci(x: pd.Series) -> tuple[float, float]:
    x = x.dropna()
    return x.mean(), stats.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))


def holm(p: np.ndarray) -> np.ndarray:
    o = np.argsort(p)
    adj, run = np.empty(len(p)), 0.0
    for r, i in enumerate(o):
        run = max(run, min(1.0, (len(p) - r) * p[i]))
        adj[i] = run
    return adj


def signflip_p(d: np.ndarray) -> float:
    """Exact two-sided sign-flip permutation p-value of the mean (2^n assignments; n = 10 seeds -> 1024)."""
    d = np.asarray(d)
    signs = np.array(list(product([1, -1], repeat=len(d))))
    null = np.abs((signs * d).mean(axis=1))
    return float((null >= abs(d.mean()) - 1e-15).mean())


fx = pd.concat([pd.read_csv(R / "fixed5_cns2022" / f"{t}.csv").assign(table=t) for t in TABLES], ignore_index=True)
fx["pair"] = fx.train.map(S).fillna("+") + ">" + fx.test.map(S)

# ---------------------------------------------------------------------------------------------- [1]
print("=" * 100 + "\n[1] Target-benign accounting in E8 (fixed population, 10 seeds) and E9 (natural, 5 seeds)")
e8 = pd.concat([pd.read_csv(R / "e8_calibrate" / f"{t}_calibrate.csv").assign(table=t) for t in TABLES])
k = e8.groupby(["table", "model", "seed", "train", "test", "method"]).cumcount()
sizes = {"benign": [100, 1000, 10000], "contaminated": [10000, 10000], "augment_source": [1000, 10000],
         "augment_benign": [1000, 10000], "source": [0]}
e8["n_req"] = [sizes[m][i] for m, i in zip(e8.method, k, strict=True)]
acc = e8[e8.method != "source"].groupby(["test", "method", "n_req"]).agg(
    used_min=("n_used", "min"), used_max=("n_used", "max"), cal_min=("n_cal_used", "min"),
    cal_max=("n_cal_used", "max"))
print(acc.to_string())
print("Requested calibration for augment_benign = 10,000 (n_max); 'cal' = flows actually used. Augmentation flows are "
      "pool[:n] and calibration flows pool[n:n+10000] of the same shuffled training-period benign pool, hence "
      "disjoint by construction; both come from the training split, the test split is never touched.")
nat = pd.concat([pd.read_csv(R / "natural" / f"{t}_calibrate.csv").assign(table=t) for t in TABLES])
print("natural run:\n" + nat[nat.method.isin(["benign", "augment_source", "augment_benign"])].groupby(
    ["test", "method"]).agg(used=("n_used", "min"), cal=("n_cal_used", "min")).to_string())

# ---------------------------------------------------------------------------------------------- [3]
print("\n" + "=" * 100 + "\n[3] Coverage losses relative to full flows (connections): merging vs packet count")
for f in ["cic_ids2017", "cse_cic_ids2018_cns2022", "iot_23"]:
    e = pd.read_csv(R / "eligibility" / f"eligibility_{f}.csv", index_col=0)
    e = e[~e.index.isin(["unknown"]) & (e.all_flows >= 300)]
    o = pd.DataFrame({"connections": e.all_flows,
                      "lost_merging_or_capture_end_W1": 1 - e.eligible_early_w1 / e.all_flows,
                      "lost_W5_vs_W1": (e.eligible_early_w1 - e.eligible_early_w5) / e.all_flows,
                      "lost_W10_vs_W1": (e.eligible_early_w1 - e.eligible_early_w10) / e.all_flows,
                      "fixed_population_share": e.population / e.all_flows})
    print(f"\n{f}\n" + o.round(4).to_string())
print("At W=1 every flow record is classifiable, so 1 - W1/connections is the loss from connection merging (re-arm "
      "rule) plus connections that end before their first counted packet; W1 - W5 is the additional loss of flows "
      "that end with < W packets without FIN/RST (with W-dependent merging as a second-order term: W10 can exceed W1 "
      "when FINs inside the window split merged connections, e.g. CSE DoS).")

# ---------------------------------------------------------------------------------------------- [5]
print("\n" + "=" * 100 + "\n[5] Direction-level effect of removing a feature group (large LightGBM, fixed population, "
      "10 seeds). Effect = E6 - E1, paired by seed and direction.")
base = fx[(fx.experiment == "E1_matrix") & (fx.model == "lgbm") & (fx.train != fx.test)].set_index(
    ["table", "pair", "seed"]).roc_auc
abl = fx[(fx.experiment == "E6_ablation") & (fx.train != fx.test)]
rows, dirrows = [], []
for (t, g), q in abl.groupby(["table", "features"]):
    d = (q.set_index(["table", "pair", "seed"]).roc_auc - base).dropna().rename("d").reset_index()
    per_dir = d.groupby("pair").d.agg(["mean", "std", lambda x: int((x > 0).sum())])
    per_dir.columns = ["mean", "sd_seeds", "seeds_pos"]
    for p, r in per_dir.iterrows():
        m, h = ci(d[d.pair == p].d)
        dirrows.append({"table": t, "group": g[1:], "pair": p, "mean": m, "ci": h, "seeds_pos": r.seeds_pos})
    mean_all = per_dir["mean"].mean()
    lodo = {p: per_dir["mean"].drop(p).mean() for p in per_dir.index}
    dom = max(lodo, key=lambda p: abs(mean_all - lodo[p]))
    src = d.assign(src=d.pair.str[0]).groupby("src").d.mean()
    tgt = d.assign(tgt=d.pair.str[-1]).groupby("tgt").d.mean()
    npos, nneg = int((per_dir["mean"] > 0.005).sum()), int((per_dir["mean"] < -0.005).sum())
    if npos == 6 or nneg == 6:
        cls = "consistent" + (" +" if npos == 6 else " -")
    elif abs(mean_all) > 0.01 and np.sign(lodo[dom]) != np.sign(mean_all):
        cls = f"dominated by {dom}"
    elif npos >= 4 or nneg >= 4:
        cls = "mostly " + ("+" if npos >= 4 else "-") + f" ({npos}+/{nneg}-)"
    else:
        cls = f"mixed ({npos}+/{nneg}-)"
    rows.append({"table": t, "group": g[1:], "mean": mean_all, "median": per_dir["mean"].median(),
                 "sd_dirs": per_dir["mean"].std(ddof=1), "min": per_dir["mean"].min(), "max": per_dir["mean"].max(),
                 "dirs+": npos, "dirs-": nneg, "most_influential": dom, "mean_without_it": lodo[dom],
                 "by_source": " ".join(f"{k}{v:+.3f}" for k, v in src.items()),
                 "by_target": " ".join(f"{k}{v:+.3f}" for k, v in tgt.items()), "class": cls})
summ = pd.DataFrame(rows)
print(summ.round(3).to_string(index=False))
print("(dirs+/dirs-: directions with mean change > +0.005 / < -0.005; 'dominated by X': removing direction X from "
      "the mean flips its sign; classification is descriptive, six directions are not six independent networks)")
dd = pd.DataFrame(dirrows)
print("\nPer direction (mean +- 95% CI over 10 seeds, seeds > 0):")
piv = dd.assign(v=dd.apply(lambda r: f"{r['mean']:+.3f}+-{r.ci:.3f} ({int(r.seeds_pos)})", axis=1)).pivot_table(
    index=["table", "group"], columns="pair", values="v", aggfunc="first")
print(piv.to_string())
dd.to_csv(Path(__file__).parent / "ablation_by_direction.csv", index=False)
summ.to_csv(Path(__file__).parent / "ablation_direction_summary.csv", index=False)

# ---------------------------------------------------------------------------------------------- [12]
print("\n" + "=" * 100 + "\n[12] Ablation tests: t-test vs exact sign-flip permutation on the per-seed mean over "
      "six directions; Holm over the 28 tests")
tst = []
for (t, g), q in abl.groupby(["table", "features"]):
    d = (q.set_index(["table", "pair", "seed"]).roc_auc - base).dropna().groupby("seed").mean()
    tst.append({"table": t, "group": g[1:], "delta": d.mean(), "seeds_pos": int((d > 0).sum()),
                "p_t": stats.ttest_1samp(d, 0).pvalue, "p_perm": signflip_p(d.to_numpy()),
                "wilcoxon_p": stats.wilcoxon(d).pvalue})
tst = pd.DataFrame(tst)
tst["holm_t"], tst["holm_perm"] = holm(tst.p_t.to_numpy()), holm(tst.p_perm.to_numpy())
print(tst.round(5).to_string(index=False))
print("Smallest attainable two-sided sign-flip p with 10 seeds = 2/1024 = 0.00195; with Holm over 28 tests the "
      "smallest attainable adjusted p is 28 x 0.00195 = 0.055. Exact permutation inference with ten seeds therefore "
      "cannot reach 0.05 after Holm over 28 tests; the t-test p-values rest on approximate normality of 10 paired "
      "differences.")

# ---------------------------------------------------------------------------------------------- [13] [16]
print("\n" + "=" * 100 + "\n[13] Achieved target FPR of the operating points (E8, large model, mean over 6 pairs x 10 "
      "seeds), and [16] expected alert burden at hypothetical attack prevalences")
e8["cfg"] = e8.method + "_" + e8.n_req.astype(str) + np.where(e8.contamination > 0, "_c" + (
    e8.contamination * 100).round().astype(int).astype(str), "")
ops = (e8[(e8.model == "lgbm") & e8.cfg.isin(["source_0", "benign_1000", "benign_10000", "augment_benign_10000"])]
       .groupby(["table", "cfg"])[["recall", "fpr"]].agg(["mean", "max"]))
print(ops.round(4).to_string())
print("\nW=5, mean operating point; per million flows; precision = TPR*pi / (TPR*pi + FPR*(1-pi)). "
      "Prevalences are hypothetical, not measured.")
burden = []
for cfg in ["source_0", "benign_1000", "augment_benign_10000"]:
    q = e8[(e8.model == "lgbm") & (e8.table == "early_w5") & (e8.cfg == cfg)]
    tpr, fpr = q.recall.mean(), q.fpr.mean()
    for pi in [1e-4, 1e-3, 1e-2, 5e-2]:
        tp, fp = 1e6 * pi * tpr, 1e6 * (1 - pi) * fpr
        burden.append({"cfg": cfg, "TPR": tpr, "FPR": fpr, "prevalence": pi, "TP_per_M": tp, "FP_per_M": fp,
                       "missed_per_M": 1e6 * pi - tp, "precision": tp / (tp + fp), "false_alerts_per_detection": fp / tp})
burden = pd.DataFrame(burden)
print(burden.round(4).to_string(index=False))
burden.to_csv(Path(__file__).parent / "alert_burden_w5.csv", index=False)

# ---------------------------------------------------------------------------------------------- [17]
print("\n" + "=" * 100 + "\n[17] Coverage-adjusted recall on the natural population (large model, 5 seeds). "
      "End-to-end recall of family f = eligible share of f's connections x conditional recall on eligible f flows; "
      "summed over families weighted by connection counts. Coverage, weighted conditional recall and end-to-end recall "
      "use the same (estimable) families; families without a per-family recall (fewer than 20 test flows) are "
      "reported as not estimable. Source: the R6c rerun of the natural-population calibration, which records recall "
      "for every attack label (it reproduces the E9 run: ROC-AUC within 0.0004 on all 480 shared rows).")
R6C = R / "r6c_families" / "natural" / "calibrate"
nat17 = (pd.concat([pd.read_csv(R6C / t / "calibrate.csv").assign(table=t) for t in TABLES])
         if (R6C / "flows" / "calibrate.csv").exists() else nat)
elig = {"cic_ids2017": "cic_ids2017", "cse_cic_ids2018": "cse_cic_ids2018_cns2022", "iot_23": "iot_23"}
FAM = ["dos", "ddos", "bruteforce", "portscan", "botnet_c2", "web_attack"]
out = []
for tgt, f in elig.items():
    e = pd.read_csv(R / "eligibility" / f"eligibility_{f}.csv", index_col=0)
    e = e[~e.index.isin(["unknown", "benign", "ALL (excl. unknown)"])]
    for t in TABLES:
        col = "all_flows" if t == "flows" else f"eligible_{t}"
        for cfg in ["benign", "augment_benign"]:
            q = nat17[(nat17.model == "lgbm") & (nat17.test == tgt) & (nat17.table == t) & (nat17.method == cfg)]
            tot, det, cov_fams, elig_fams = 0.0, 0.0, 0.0, 0.0
            unest = []
            for fam, r in e.iterrows():
                if r.all_flows < 300:
                    continue
                c = f"recall_{fam}"
                rec = q[c].mean() if c in q and q[c].notna().any() else np.nan
                tot += r.all_flows
                if np.isnan(rec):
                    unest.append(f"{fam}({r.all_flows / 1e6:.2f}M)")
                    continue
                cov_fams += r.all_flows
                elig_fams += r[col]
                det += r[col] * rec
            # identical family set in all three columns: end_to_end = coverage x weighted conditional recall
            out.append({"target": S[tgt], "table": t, "operating_point": cfg,
                        "coverage_estimable": elig_fams / cov_fams if cov_fams else np.nan,
                        "cond_recall_weighted": det / elig_fams if elig_fams else np.nan,
                        "end_to_end_recall_estimable": det / cov_fams if cov_fams else np.nan,
                        "attack_coverage_all_families": (e[col].sum() / e.all_flows.sum()),
                        "conditional_recall_sampled_mix": q.recall.mean(), "fpr": q.fpr.mean(),
                        "estimable_share_of_attacks": cov_fams / tot, "not_estimable": " ".join(unest)})
cov = pd.DataFrame(out)
print(cov.round(4).to_string(index=False))
cov.to_csv(Path(__file__).parent / "coverage_adjusted_recall.csv", index=False)
print("Mean over the two sources per target. Conditional recall is per family within the test period; the "
      "class-stratified hash sampling is uniform within a class, so it estimates the family's conditional recall "
      "among eligible flows. Early-window 'eligible' counts are flow records; connections merged into an earlier "
      "flow record are counted as not covered.")

# ---------------------------------------------------------------------------------------------- [18]
print("\n" + "=" * 100 + "\n[18] Pooled (leave-one-dataset-out) training against deployable baselines "
      "(fixed population, 10 seeds, paired by seed)")
e1 = fx[(fx.experiment == "E1_matrix") & (fx.train != fx.test)]
e2 = fx[fx.experiment == "E2_lodo"]
pr = []
for (t, m, tgt), q in e2.groupby(["table", "model", "test"]):
    single = e1[(e1.table == t) & (e1.model == m) & (e1.test == tgt)].pivot_table(index="seed", columns="train",
                                                                                   values="roc_auc")
    pooled = q.set_index("seed").roc_auc
    best_src = single.mean().idxmax()
    for name, ref in [("oracle best source (target labels)", single[best_src]),
                      ("mean of single sources (= random source)", single.mean(axis=1))]:
        d = (pooled - ref).dropna()
        pr.append({"table": t, "model": m, "target": S[tgt], "reference": name, "pooled": pooled.mean(),
                   "ref": ref.mean(), "delta": d.mean(), "seeds_pos": int((d > 0).sum()),
                   "p": stats.ttest_1samp(d, 0).pvalue})
pr = pd.DataFrame(pr)
for name, q in pr.groupby("reference"):
    q = q.copy()
    q["p_holm"] = holm(q.p.to_numpy())
    print(f"\n-- vs {name}: pooled better in {(q.delta > 0).sum()}/24 (mean delta {q.delta.mean():+.4f}); "
          f"significantly better {((q.delta > 0) & (q.p_holm < 0.05)).sum()}, significantly worse "
          f"{((q.delta < 0) & (q.p_holm < 0.05)).sum()} (Holm over 24)")
    print(q.drop(columns="reference").round(4).to_string(index=False))
pr.to_csv(Path(__file__).parent / "pooled_vs_baselines.csv", index=False)

# ---------------------------------------------------------------------------------------------- [5b]
print("\n" + "=" * 100 + "\n[5b] Direction-level effect for the other model families (10 seeds; models_cns2022): "
      "removing size (full flows) and os_fingerprint (W5, W10); mean over seeds per direction")
mrows = []
for f in sorted((R / "models_cns2022").glob("*/*.csv")):
    q = pd.read_csv(f)
    q["pair"] = q.train.map(S).fillna("+") + ">" + q.test.map(S)
    t = f.stem
    b0 = q[(q.experiment == "E1_matrix") & (q.train != q.test)].set_index(["pair", "seed"]).roc_auc
    for g, tt in (("-size", "flows"), ("-os_fingerprint", "early_w5"), ("-os_fingerprint", "early_w10")):
        if t != tt:
            continue
        a = q[(q.experiment == "E6_ablation") & (q.features == g) & (q.train != q.test)].set_index(
            ["pair", "seed"]).roc_auc
        d = (a - b0).dropna().groupby("pair").mean()
        if len(d) == 6:
            mrows.append({"model": f.parent.name, "table": t, "group": g[1:], **d.round(3).to_dict(),
                          "mean": d.mean(), "mean_wo_max_dir": d.drop(d.abs().idxmax()).mean(),
                          "dirs+": int((d > 0.005).sum()), "dirs-": int((d < -0.005).sum())})
lg = summ.set_index(["table", "group"])
for t, g in (("flows", "size"), ("early_w5", "os_fingerprint"), ("early_w10", "os_fingerprint")):
    dd2 = dd[(dd.table == t) & (dd.group == g)].set_index("pair")["mean"]
    mrows.append({"model": "lgbm (10 seeds)", "table": t, "group": g, **dd2.round(3).to_dict(), "mean": dd2.mean(),
                  "mean_wo_max_dir": dd2.drop(dd2.abs().idxmax()).mean(), "dirs+": int((dd2 > 0.005).sum()),
                  "dirs-": int((dd2 < -0.005).sum())})
mr = pd.DataFrame(mrows).sort_values(["table", "group", "model"])
print(mr.round(3).to_string(index=False))
mr.to_csv(Path(__file__).parent / "ablation_by_direction_models.csv", index=False)
