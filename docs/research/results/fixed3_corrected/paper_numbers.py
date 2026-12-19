"""Every number used in the paper, from the corrected-label, 10-seed run (this folder). Run from the repo root:
    python docs/research/results/fixed3_corrected/paper_numbers.py > docs/research/results/fixed3_corrected/paper_numbers.txt
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

D = Path(__file__).parent
T = ["early_w1", "early_w5", "early_w10", "flows"]
DS = ["cic_ids2017", "cse_cic_ids2018", "iot_23"]
AB = {"cic_ids2017": "C", "cse_cic_ids2018": "S", "iot_23": "I"}
PAIRS = [(a, b) for a in DS for b in DS if a != b]
R = {t: pd.read_csv(D / f"{t}.csv") for t in T}


def ci(x: pd.Series) -> tuple[float, float]:
    x = x.dropna()
    return float(x.mean()), float(x.std(ddof=1) * stats.t.ppf(0.975, len(x) - 1) / np.sqrt(len(x)))


def fmt(m: float, h: float) -> str:
    return f"{m:.3f}+-{h:.3f}"


def e1(t: str, model: str) -> pd.DataFrame:
    d = R[t]
    return d[(d.experiment == "E1_matrix") & (d.model == model) & (d.features == "all")]


def cross(q: pd.DataFrame) -> pd.Series:
    return q[q.train != q.test].groupby("seed").roc_auc.mean()


def indom(q: pd.DataFrame) -> pd.Series:
    return q[q.train == q.test].groupby("seed").roc_auc.mean()


print("## test sets")
for t in T:
    x = e1(t, "lgbm")
    print(t, x[x.seed == x.seed.iloc[0]].groupby("test")[["n", "attack_share"]].first().round(4).to_dict("index"))

print("\n## overview (cross mean over 6 pairs; in-domain mean)")
for t in T:
    for m in ["kernel", "lgbm"]:
        print(t, m, "cross", fmt(*ci(cross(e1(t, m)))), "in", fmt(*ci(indom(e1(t, m)))))

print("\n## paired differences of cross mean (lgbm)")
for a, b in [("early_w5", "early_w10"), ("early_w5", "early_w1"), ("early_w10", "flows"), ("early_w5", "flows")]:
    dd = (cross(e1(a, "lgbm")) - cross(e1(b, "lgbm"))).dropna()
    print(a, "-", b, fmt(*ci(dd)), "p", stats.ttest_1samp(dd, 0).pvalue)

print("\n## pairs")
allpairs = []
for m in ["lgbm", "kernel"]:
    for t in T:
        x = e1(t, m)
        row = []
        for a, b in PAIRS:
            v = x[(x.train == a) & (x.test == b)].roc_auc
            mm, h = ci(v)
            row.append(f"{AB[a]}>{AB[b]} {fmt(mm, h)} [{v.min():.2f},{v.max():.2f}]")
            allpairs.append((m, t, AB[a] + AB[b], mm, v.min(), v.max(), v.max() - v.min()))
        print(m, t, " | ".join(row))
ap = pd.DataFrame(allpairs, columns=["model", "table", "pair", "mean", "min", "max", "spread"])
print("pair-mean range (all models/tables):", ap["mean"].min().round(3), ap["mean"].max().round(3))
print("pair-mean range lgbm:", ap[ap.model == "lgbm"]["mean"].min().round(3), ap[ap.model == "lgbm"]["mean"].max().round(3))
print("largest seed spreads:\n", ap.sort_values("spread", ascending=False).head(6).round(3).to_string())

print("\n## kernel W5 in-domain CSE per seed / cross ranges")
x = e1("early_w5", "kernel")
print("S>S in", x[(x.train == "cse_cic_ids2018") & (x.test == "cse_cic_ids2018")].roc_auc.round(4).tolist())
for a, b in [("cse_cic_ids2018", "iot_23"), ("iot_23", "cse_cic_ids2018")]:
    v = x[(x.train == a) & (x.test == b)].roc_auc
    print(AB[a], ">", AB[b], round(v.min(), 3), round(v.max(), 3))

print("\n## E2 LODO vs best single source")
below = tot = 0
for t in T:
    d = R[t]
    for m in ["lgbm", "kernel"]:
        lo = d[(d.experiment == "E2_lodo") & (d.model == m)]
        x = e1(t, m)
        for tgt in DS:
            lm = lo[lo.test == tgt].roc_auc
            singles = {s: x[(x.train == s) & (x.test == tgt)].roc_auc.mean() for s in DS if s != tgt}
            best = max(singles.values())
            tot += 1
            below += lm.mean() < best
            if m == "lgbm" and t in ("early_w5", "early_w10", "flows"):
                print(t, m, AB[tgt], "lodo", round(lm.mean(), 3), "sd", round(lm.std(), 3), "best single", round(best, 3),
                      {AB[k]: round(v, 3) for k, v in singles.items()})
print(f"LODO below best single source: {below}/{tot}")

print("\n## E5 KS at W5")
k = pd.read_csv(D / "early_w5_E5_shift_ks.csv")
print(k.groupby(["pair", "class"]).ks.mean().round(3).to_dict())
kb = k[k["class"] == "benign"].groupby("feature").ks.mean().sort_values(ascending=False)
print("benign most shifted:", kb.head(5).round(2).to_dict(), "least:", kb.tail(3).round(2).to_dict())

print("\n## thresholds W5 (recall / fpr)")
for m in ["lgbm", "kernel"]:
    x = e1("early_w5", m)
    g = x.groupby(["train", "test"])[["recall", "fpr"]].mean()
    print(m, {f"{AB[a]}>{AB[b]}": f"{r.recall:.2f}/{r.fpr:.3f}" for (a, b), r in g.iterrows()})
x = e1("early_w5", "lgbm")
ci_ = x[(x.train == "cic_ids2017") & (x.test == "iot_23")]
print("C>I scores: benign", round(ci_.score_benign.mean(), 3), "portscan", round(ci_.score_portscan.mean(), 3))

print("\n## families W5 lgbm (recall)")
fam = ["recall_dos", "recall_ddos", "recall_bruteforce", "recall_portscan", "recall_botnet_c2", "recall_web_attack"]
print(x[x.train != x.test].groupby(["train", "test"])[fam].mean().round(2).to_string())

print("\n## E4 / E3 at W5")
e4 = pd.read_csv(D / "early_w5_E4_dataset_identifiability.csv")
print(e4[e4.feature == "ALL"].to_string())
print(e4[(e4["class"] == "attack") & (e4.feature != "ALL")].sort_values("dataset_balanced_acc", ascending=False).head(6).round(2).to_string())
print(pd.read_csv(D / "early_w5_E3_importance_rank_corr.csv", index_col=0).round(2).to_string())

print("\n## E6 ablation (lgbm, Holm over 28)")
rows = []
for t in T:
    d = R[t]
    d = d[d.model == "lgbm"]
    base = d[(d.experiment == "E1_matrix")]
    ab = d[d.experiment == "E6_ablation"]
    b, bi = cross(base), indom(base)
    for g in sorted(ab.features.unique()):
        a = ab[ab.features == g]
        dd, di = (cross(a) - b).dropna(), (indom(a) - bi).dropna()
        pp = {}
        for s, tt in PAIRS:
            pa = a[(a.train == s) & (a.test == tt)].set_index("seed").roc_auc
            pb = base[(base.train == s) & (base.test == tt)].set_index("seed").roc_auc
            pp[AB[s] + AB[tt]] = round(float((pa - pb).mean()), 3)
        m_, h_ = ci(dd)
        rows.append((t, g, m_, h_, di.mean(), int((dd > 0).sum()), len(dd), stats.ttest_1samp(dd, 0).pvalue, pp))
r = pd.DataFrame(rows, columns=["table", "group", "dx", "ci", "din", "pos", "n", "p", "pairs"])
o = np.argsort(r.p.values)
adj = np.empty(len(r))
run = 0.0
for kk, i in enumerate(o):
    run = max(run, min(1.0, (len(r) - kk) * r.p.values[i]))
    adj[i] = run
r["p_holm"] = adj
pd.set_option("display.width", 250)
pd.set_option("display.max_colwidth", 120)
print(r.drop(columns="pairs").to_string(float_format=lambda v: f"{v:.4g}"))
for _, q in r.iterrows():
    if q.group in ("-os_fingerprint", "-port", "-size", "-direction", "-flags"):
        print(q.table, q.group, q.pairs)

print("\n## E7 domain adaptation (lgbm, paired change of cross mean)")
for t in T:
    d = R[t]
    d = d[d.model == "lgbm"]
    b = cross(d[d.experiment == "E1_matrix"])
    for meth in ["benign_quantile_norm", "drop_domain_predictive", "importance_weighting"]:
        a = d[(d.experiment == "E7_da") & (d.method == meth)]
        dd = (a.groupby("seed").roc_auc.mean() - b).dropna()
        print(t, meth, fmt(*ci(dd)), f"{int((dd > 0).sum())}/{len(dd)}")

print("\n## RF (5 seeds)")
for t in ["early_w5", "early_w10"]:
    d = pd.read_csv(D / "rf" / f"{t}.csv")
    base = d[d.experiment == "E1_matrix"]
    # NOTE: `run` ablates with LightGBM only (model == "lgbm" in these rows): the differences below are
    # "LightGBM without the group minus RF with all features", NOT an RF ablation (use `xdataset compare`).
    ab = d[d.experiment == "E6_ablation"]
    b = cross(base)
    print(t, "RF cross", fmt(*ci(b)), "in", fmt(*ci(indom(base))))
    g = base[base.train != base.test].groupby(["train", "test"]).roc_auc.mean()
    print("  pairs", {AB[a] + AB[bb]: round(v, 3) for (a, bb), v in g.items()})
    for grp in sorted(ab.features.unique()):
        a = ab[ab.features == grp]
        dd, di = (cross(a) - b).dropna(), (indom(a) - indom(base)).dropna()
        print(f"  {grp:16s} {fmt(*ci(dd))} din={di.mean():+.4f} pos={(dd > 0).sum()}/{len(dd)} "
              f"p={stats.ttest_1samp(dd, 0).pvalue:.4f}")
