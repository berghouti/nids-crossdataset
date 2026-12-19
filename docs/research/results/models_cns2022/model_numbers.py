"""Model-family comparison (CIC corrected labels, CSE CNS2022 labels; 10 seeds = 1337, 7, 42 + 123, 2026, 11, 21,
31, 99, 2024 run later; et_kernel and ftt early_w1 completed to 10 in R5). Run from the repo root:
    python docs/research/results/models_cns2022/model_numbers.py > docs/research/results/models_cns2022/model_numbers.txt
Each model's ablation (E6) was run WITH THAT MODEL (`xdataset compare`).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

D = Path(__file__).parent
MODELS = ["rf", "rf_kernel", "et_kernel", "logreg", "mlp", "ftt"]
TABLES = ["early_w1", "early_w5", "early_w10", "flows"]


def ci(x: pd.Series) -> str:
    x = x.dropna()
    h = x.std(ddof=1) * stats.t.ppf(0.975, len(x) - 1) / np.sqrt(len(x)) if len(x) > 1 else float("nan")
    return f"{x.mean():.3f}+-{h:.3f}"


def cross(d: pd.DataFrame) -> pd.Series:
    return d[d.train != d.test].groupby("seed").roc_auc.mean()


def indom(d: pd.DataFrame) -> pd.Series:
    return d[d.train == d.test].groupby("seed").roc_auc.mean()


rows, abl = [], []
for m in MODELS:
    for t in TABLES:
        d = pd.read_csv(D / m / f"{t}.csv")
        e1 = d[(d.experiment == "E1_matrix") & (d.features == "all")]
        c, i = cross(e1), indom(e1)
        pairs = e1[e1.train != e1.test].groupby(["train", "test"]).roc_auc.mean()
        lodo = d[d.experiment == "E2_lodo"].groupby("test").roc_auc.mean()
        rows.append({"model": m, "table": t, "n_seeds": len(c), "cross": ci(c),
                     "min_seed": round(c.min(), 3), "max_seed": round(c.max(), 3),
                     "in_domain": f"{i.mean():.3f}", "pair_min": round(pairs.min(), 3), "pair_max": round(pairs.max(), 3),
                     "lodo_mean": round(lodo.mean(), 3)})
        for g in sorted(d[d.experiment == "E6_ablation"].features.unique()):
            a = d[(d.experiment == "E6_ablation") & (d.features == g)]
            dd, di = (cross(a) - c).dropna(), (indom(a) - i).dropna()
            abl.append({"model": m, "table": t, "removed": g[1:], "delta_cross": f"{dd.mean():+.3f}",
                        "ci95": f"{dd.std(ddof=1) * stats.t.ppf(0.975, len(dd) - 1) / np.sqrt(len(dd)):.3f}",
                        "seeds_pos": f"{int((dd > 0).sum())}/{len(dd)}", "delta_in": f"{di.mean():+.3f}"})
pd.set_option("display.width", 250)
print("## Cross-dataset / in-domain ROC-AUC (mean +- 95% t-interval over the seeds of each row, n_seeds column)\n")
print(pd.DataFrame(rows).to_string(index=False))
print("\n## Ablation with each model itself: change of mean cross-dataset ROC-AUC (paired by seed)\n")
print(pd.DataFrame(abl).to_string(index=False))

# Paired by seed against LightGBM large (fixed5_cns2022 uses the same ten seeds), Holm over all model x table tests.
M0 = D.parent / "fixed5_cns2022"
vs = []
for t in TABLES:
    base = pd.read_csv(M0 / f"{t}.csv")
    base = cross(base[(base.experiment == "E1_matrix") & (base.model == "lgbm") & (base.features == "all")])
    for m in MODELS:
        d = pd.read_csv(D / m / f"{t}.csv")
        dd = (cross(d[(d.experiment == "E1_matrix") & (d.features == "all")]) - base).dropna()
        vs.append({"model": m, "table": t, "n_seeds": len(dd), "delta_vs_lgbm": dd.mean(),
                   "ci95": dd.std(ddof=1) * stats.t.ppf(0.975, len(dd) - 1) / np.sqrt(len(dd)),
                   "seeds_pos": f"{int((dd > 0).sum())}/{len(dd)}", "p": stats.ttest_1samp(dd, 0).pvalue})
vs = pd.DataFrame(vs)
order = np.argsort(vs.p.to_numpy())
adj = np.minimum(1, np.maximum.accumulate((len(vs) - np.arange(len(vs))) * vs.p.to_numpy()[order]))
vs.loc[vs.index[order], "p_holm"] = adj
print("\n## Mean cross-dataset ROC-AUC minus LightGBM large, paired by seed (Holm over all rows)\n")
print(vs.round(4).to_string(index=False))
