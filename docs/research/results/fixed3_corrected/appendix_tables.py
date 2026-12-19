"""Appendix tables (reviewer response): full E2 (leave-one-dataset-out) table with 95% t-intervals and paired tests
against the best single source, and E7 (domain adaptation) with Holm correction over its 12 tests. Run from the repo
root and redirect stdout to appendix_tables.txt in this folder.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

D = Path(__file__).parent
T = ["early_w1", "early_w5", "early_w10", "flows"]
TN = {"early_w1": "$W{=}1$", "early_w5": "$W{=}5$", "early_w10": "$W{=}10$", "flows": "Flows"}
DS = ["cic_ids2017", "cse_cic_ids2018", "iot_23"]
AB = {"cic_ids2017": "C", "cse_cic_ids2018": "S", "iot_23": "I"}


def holm_adjust(p: list[float]) -> list[float]:
    """Holm step-down adjusted p-values."""
    order = np.argsort(p)
    adj = np.empty(len(p))
    run = 0.0
    for k, i in enumerate(order):
        run = max(run, min(1.0, (len(p) - k) * p[i]))
        adj[i] = run
    return adj.tolist()


R = {t: pd.read_csv(D / f"{t}.csv") for t in T}


def ci(x: pd.Series) -> tuple[float, float]:
    x = x.dropna()
    return float(x.mean()), float(x.std(ddof=1) * stats.t.ppf(0.975, len(x) - 1) / np.sqrt(len(x)))


def f(x: pd.Series) -> str:
    m, h = ci(x)
    return f"${m:.3f}\\pm{h:.3f}$"


def pv(p: float) -> str:
    return "$<10^{-4}$" if p < 1e-4 else f"${p:.4f}$" if p < 0.01 else f"${p:.3f}$"


print("% E2: leave-one-dataset-out vs single sources, ROC-AUC mean +- 95% t-interval over 10 seeds;")
print("% Delta = LODO - best single source, paired by seed; p from a paired t-test (uncorrected, 24 tests); Holm over 24")
rows = []
for t in T:
    d = R[t]
    for m in ["lgbm", "kernel"]:
        e1 = d[(d.experiment == "E1_matrix") & (d.features == "all") & (d.model == m)]
        lo = d[(d.experiment == "E2_lodo") & (d.model == m)]
        for tgt in DS:
            srcs = [s for s in DS if s != tgt]
            single = {s: e1[(e1.train == s) & (e1.test == tgt)].set_index("seed").roc_auc for s in srcs}
            best = max(srcs, key=lambda s: single[s].mean())
            lm = lo[lo.test == tgt].set_index("seed").roc_auc
            dd = (lm - single[best]).dropna()
            p = stats.ttest_1samp(dd, 0).pvalue
            rows.append(dict(t=t, m=m, tgt=tgt, s1=single[srcs[0]], s2=single[srcs[1]], srcs=srcs, lodo=lm, dd=dd, p=p,
                             best=best))
holm = holm_adjust([r["p"] for r in rows])
for r, ph in zip(rows, holm, strict=True):
    s1, s2 = (AB[s] for s in r["srcs"])
    print(f"{TN[r['t']]} & {'Large' if r['m'] == 'lgbm' else 'Kernel'} & {AB[r['tgt']]} & "
          f"{s1}: {f(r['s1'])} & {s2}: {f(r['s2'])} & {f(r['lodo'])} & {f(r['dd'])} & "
          f"{int((r['dd'] > 0).sum())}/{len(r['dd'])} & {pv(ph)} \\\\")
print(f"% LODO below best single (mean): {sum(r['dd'].mean() < 0 for r in rows)}/{len(rows)}; "
      f"significantly below after Holm: {sum((r['dd'].mean() < 0) and ph < 0.05 for r, ph in zip(rows, holm, strict=True))}; "
      f"significantly above after Holm: {sum((r['dd'].mean() > 0) and ph < 0.05 for r, ph in zip(rows, holm, strict=True))}")

print("\n% E7: change of mean cross-dataset ROC-AUC (large model) vs no adaptation, paired by seed; Holm over 12")
MN = {"benign_quantile_norm": "Benign-quantile normalisation", "drop_domain_predictive": "Drop domain-predictive",
      "importance_weighting": "Importance weighting"}
rows = []
for t in T:
    d = R[t][R[t].model == "lgbm"]
    base = d[(d.experiment == "E1_matrix") & (d.features == "all") & (d.train != d.test)].groupby("seed").roc_auc.mean()
    for meth in MN:
        a = d[(d.experiment == "E7_da") & (d.method == meth)].groupby("seed").roc_auc.mean()
        dd = (a - base).dropna()
        rows.append((t, meth, dd, stats.ttest_1samp(dd, 0).pvalue))
holm = holm_adjust([r[3] for r in rows])
for (t, meth, dd, p), ph in zip(rows, holm, strict=True):
    print(f"{TN[t]} & {MN[meth]} & {f(dd)} & {int((dd > 0).sum())}/{len(dd)} & {pv(p)} & {pv(ph)} \\\\")
