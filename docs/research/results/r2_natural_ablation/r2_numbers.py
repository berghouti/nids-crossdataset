"""R2 / E10: feature-group ablations on the naturally eligible populations (xnatural; LightGBM large, ten seeds, same
configuration as E6 on the fixed population in fixed5_cns2022). Run from the repo root:
    python docs/research/results/r2_natural_ablation/r2_numbers.py > docs/research/results/r2_natural_ablation/r2_numbers.txt
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

D = Path(__file__).parent
FIX = D.parent / "fixed5_cns2022"
TABLES = ["early_w1", "early_w5", "early_w10", "flows"]
S = {"cic_ids2017": "C", "cse_cic_ids2018": "S", "iot_23": "I"}
PAIRS = ["C>S", "C>I", "S>C", "S>I", "I>C", "I>S"]
pd.set_option("display.width", 250)


def holm(p: np.ndarray) -> np.ndarray:
    o = np.argsort(p)
    adj = np.minimum(1, np.maximum.accumulate((len(p) - np.arange(len(p))) * p[o]))
    out = np.empty_like(adj)
    out[o] = adj
    return out


def load(path: Path) -> pd.DataFrame:
    d = pd.read_csv(path)
    d = d[(d.model == "lgbm") & (d.train != d.test) & d.experiment.isin(["E1_matrix", "E6_ablation"])]
    return d.assign(pair=d.train.map(S) + ">" + d.test.map(S))


def effects(d: pd.DataFrame, g: str) -> tuple[pd.Series, pd.Series]:
    """Per-seed change of the mean cross ROC-AUC and per-direction mean change when group g is removed."""
    base = d[(d.experiment == "E1_matrix") & (d.features == "all")].set_index(["pair", "seed"]).roc_auc
    a = d[(d.experiment == "E6_ablation") & (d.features == f"-{g}")].set_index(["pair", "seed"]).roc_auc
    dd = (a - base).dropna()
    return dd.groupby("seed").mean(), dd.groupby("pair").mean()


rows, dirs = [], []
for t in TABLES:
    nat, fix = load(D / f"{t}.csv"), load(FIX / f"{t}.csv")
    for g in ["os_fingerprint", "size", "timing"]:
        if not (nat.features == f"-{g}").any():
            continue
        sn, pn = effects(nat, g)
        sf, pf = effects(fix, g) if (fix.features == f"-{g}").any() else (pd.Series(dtype=float),) * 2
        rows.append({"table": t, "removed": g, "nat_delta": sn.mean(),
                     "nat_ci95": sn.std(ddof=1) * stats.t.ppf(0.975, len(sn) - 1) / np.sqrt(len(sn)),
                     "nat_seeds_pos": f"{(sn > 0).sum()}/{len(sn)}", "p": stats.ttest_1samp(sn, 0).pvalue,
                     "fix_delta": sf.mean() if len(sf) else np.nan,
                     "fix_seeds_pos": f"{(sf > 0).sum()}/{len(sf)}" if len(sf) else "",
                     "nat_wo_max_dir": pn.drop(pn.abs().idxmax()).mean(), "nat_max_dir": pn.abs().idxmax()})
        for p in PAIRS:
            dirs.append({"table": t, "removed": g, "pair": p, "natural": pn.get(p, np.nan),
                         "fixed": pf.get(p, np.nan) if len(pf) else np.nan})
r = pd.DataFrame(rows)
r["p_holm"] = holm(r.p.to_numpy())
print("## Change of mean cross-dataset ROC-AUC when a group is removed: natural (10 seeds) vs fixed population\n")
print(r.round(4).to_string(index=False))
dr = pd.DataFrame(dirs)
dr["same_sign"] = np.sign(dr.natural.round(3)) == np.sign(dr.fixed.round(3))
print("\n## Per direction (mean over seeds)\n")
print(dr.round(3).to_string(index=False))
print("\nsign agreement natural vs fixed, directions with |effect| > 0.02 in either:",
      int(dr[(dr.natural.abs() > 0.02) | (dr.fixed.abs() > 0.02)].same_sign.sum()), "/",
      int(((dr.natural.abs() > 0.02) | (dr.fixed.abs() > 0.02)).sum()))
r.to_csv(D / "r2_effects.csv", index=False)
dr.to_csv(D / "r2_effects_by_direction.csv", index=False)

print("\n## Baseline cross ROC-AUC (10 seeds; the E9 natural numbers use 5 seeds)\n")
for t in TABLES:
    e = load(D / f"{t}.csv")
    e = e[(e.experiment == "E1_matrix") & (e.features == "all")]
    print(t, round(e.groupby("seed").roc_auc.mean().mean(), 3),
          "first 5 seeds:", round(e[e.seed.isin([1337, 7, 42, 123, 2026])].groupby("seed").roc_auc.mean().mean(), 3))
