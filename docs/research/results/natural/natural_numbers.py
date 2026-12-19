"""Naturally eligible vs fixed-intersection population (reviewer critique 1). Run from the repo root:
python docs/research/results/natural/natural_numbers.py > docs/research/results/natural/natural_numbers.txt
Fixed = E1 (xfixed5, in-domain + source threshold) and E8 (recalibration/augmentation), restricted to the 5 seeds of
the natural run, so every comparison is paired by seed."""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

R = Path(__file__).parent.parent
TABLES = ["early_w1", "early_w5", "early_w10", "flows"]
SHORT = {"cic_ids2017": "C", "cse_cic_ids2018": "S", "iot_23": "I"}
SEEDS = [1337, 7, 42, 123, 2026]
M = ["roc_auc", "recall", "fpr"]
pd.set_option("display.width", 220)


def tag(d: pd.DataFrame) -> pd.DataFrame:
    d = d[d.seed.isin(SEEDS)].copy()
    d["pair"] = d.train.map(SHORT) + ">" + d.test.map(SHORT)
    return d


nat = tag(pd.concat([pd.read_csv(R / "natural" / f"{t}_calibrate.csv").assign(table=t) for t in TABLES]))
e1 = pd.concat([pd.read_csv(R / "fixed5_cns2022" / f"{t}.csv").assign(table=t) for t in TABLES])
e1 = tag(e1[(e1.experiment == "E1_matrix") & (e1.features == "all")])
e1["method"] = np.where(e1.train == e1.test, "in_domain", "source")
e8 = pd.concat([pd.read_csv(R / "e8_calibrate" / f"{t}_calibrate.csv").assign(table=t) for t in TABLES])
k = e8.groupby(["table", "model", "seed", "train", "test", "method"]).cumcount()  # size from row order (see e8)
sizes = {"benign": [100, 1000, 10000], "contaminated": [10000, 10000], "augment_source": [1000, 10000],
         "augment_benign": [1000, 10000], "source": [0]}
e8["n_adapt"] = [sizes[m][i] for m, i in zip(e8.method, k, strict=True)]
e8 = tag(e8[((e8.method == "benign") & (e8.n_adapt == 1000))
            | (e8.method.isin(["augment_source", "augment_benign"]) & (e8.n_adapt == 10000))])
fix = pd.concat([e1, e8], ignore_index=True)
CFG = ["in_domain", "source", "benign", "augment_source", "augment_benign"]


def ci(x: pd.Series) -> str:
    x = x.dropna()
    h = stats.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))
    return f"{x.mean():+.3f}+-{h:.3f}"


print("## Test sets: size and attack share (seed 1337, lgbm, source rows)")
for name, d in [("fixed", e1), ("natural", nat)]:
    x = d[(d.seed == 1337) & (d.model == "lgbm") & (d.method.isin(["in_domain"]))]
    print(name, "\n", x.pivot_table(index="test", columns="table", values=["n", "attack_share"]).round(3).to_string())

print("\n## Mean over pairs (cross: 6 pairs; in_domain: 3), mean of 5 seeds: fixed | natural | paired diff (95% CI)")
rows = []
for t in TABLES:
    for m in ["lgbm", "kernel"]:
        for c in CFG:
            a = fix[(fix.table == t) & (fix.model == m) & (fix.method == c)].groupby("seed")[M].mean()
            b = nat[(nat.table == t) & (nat.model == m) & (nat.method == c)].groupby("seed")[M].mean()
            dd = (b - a).dropna()
            rows.append({"table": t, "model": m, "cfg": c,
                         **{f"{v}_fix": a[v].mean() for v in M}, **{f"{v}_nat": b[v].mean() for v in M},
                         "d_auc": ci(dd.roc_auc), "p_auc": stats.ttest_1samp(dd.roc_auc, 0).pvalue,
                         "d_recall": ci(dd.recall)})
tab = pd.DataFrame(rows)
print(tab.round(3).to_string(index=False))

print("\n## Per pair ROC-AUC (lgbm, source threshold / augment 10k), mean of 5 seeds: fixed -> natural")
for c in ["source", "augment_source", "in_domain"]:
    a = fix[(fix.model == "lgbm") & (fix.method == c)].groupby(["pair", "table"]).roc_auc.mean().unstack()
    b = nat[(nat.model == "lgbm") & (nat.method == c)].groupby(["pair", "table"]).roc_auc.mean().unstack()
    print(f"\n### {c}\n" + (a.round(3).astype(str) + " -> " + b.round(3).astype(str))[TABLES].to_string())

print("\n## Per pair recall / FPR (lgbm), natural, mean of 5 seeds")
for c in ["source", "benign", "augment_benign"]:
    x = nat[(nat.model == "lgbm") & (nat.method == c)].groupby(["pair", "table"])[["recall", "fpr"]].mean()
    print(f"\n### {c}\n" + x.unstack().round(3).to_string())

print("\n## Rank agreement of the 6 cross pairs (source ROC-AUC, lgbm): Spearman fixed vs natural per table")
for t in TABLES:
    a = fix[(fix.table == t) & (fix.model == "lgbm") & (fix.method == "source")].groupby("pair").roc_auc.mean()
    b = nat[(nat.table == t) & (nat.model == "lgbm") & (nat.method == "source")].groupby("pair").roc_auc.mean()
    print(t, round(stats.spearmanr(a, b.loc[a.index]).statistic, 3))
