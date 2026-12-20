"""E12 (revision): all detectors compared at the SAME false-positive rate on the target test benign flows, from the
archived per-flow analysis (recall at FPR 0.1%, 0.5%, 1% interpolated on the test ROC curve; retrospective and
descriptive, since the operating point is set with test labels, but identical for every detector). Run from the repo
root:
    python docs/research/results/r1a_scores/e12_matched_fpr.py > docs/research/results/r1a_scores/e12_matched_fpr.txt
Augmented/source LightGBM (large) per direction and seed vs. the target-benign-only baselines of the same target and
seed (same 10,000 target benign flows); paired by seed, Holm over all tests of this script.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

D = Path(__file__).parent
TABLES = ["early_w1", "early_w5", "early_w10", "flows"]
FPRS = ["recall@0.001", "recall@0.005", "recall@0.01"]


def holm(p: np.ndarray) -> np.ndarray:
    o = np.argsort(p)
    out = np.empty_like(p)
    run = 0.0
    for k, i in enumerate(o):
        run = max(run, min(1.0, (len(p) - k) * p[i]))
        out[i] = run
    return out


pd.set_option("display.width", 250)
summ, tests = [], []
for t in TABLES:
    lg = pd.read_csv(D / "lgbm" / t / "analysis_rows.csv")
    kb = pd.read_csv(D / "kernel" / t / "analysis_rows.csv")
    base = kb[kb.model.isin(["iforest", "robustz"])]
    allr = pd.concat([lg, base])
    allr["detector"] = np.where(allr.model == "lgbm", "lgbm_" + allr.variant, allr.model)
    g = allr.groupby(["target", "detector"])[["roc_auc", "pauc_1pct", *FPRS, "rec_calthr", "fpr_calthr"]].mean()
    summ.append(g.assign(table=t).reset_index())
    aug = lg[lg.variant == "aug"]
    for _, r in aug.groupby(["target", "source"]):
        tg, src = r.target.iloc[0], r.source.iloc[0]
        for bl in ("iforest", "robustz"):
            b = base[(base.model == bl) & (base.target == tg)].set_index("seed")
            a = r.set_index("seed")
            common = a.index.intersection(b.index)
            for m in FPRS:
                dd = (a.loc[common, m] - b.loc[common, m]).astype(float)
                # Degenerate comparisons (audit): when the per-seed differences are constant up to floating-point
                # noise, the t statistic is meaningless (scipy returns a near-zero p from catastrophic cancellation,
                # and the original code assigned p = 0 to an exactly constant nonzero difference). Conservative rule:
                # such rows are flagged and tested with the exact two-sided sign test instead (10/10 same sign ->
                # p = 2 * 0.5**10 = 0.00195; fewer -> larger).
                degenerate = bool(dd.std() <= 1e-9 * max(1.0, abs(dd.mean())))
                if degenerate:
                    k = int((dd > 0).sum()) if dd.mean() > 0 else int((dd < 0).sum())
                    p = stats.binomtest(k, len(dd), 0.5).pvalue if dd.mean() != 0 else 1.0
                else:
                    p = stats.ttest_1samp(dd, 0).pvalue
                tests.append({"table": t, "dir": f"{src}>{tg}", "baseline": bl, "fpr": m.split("@")[1],
                              "aug": a.loc[common, m].mean(), "base": b.loc[common, m].mean(), "delta": dd.mean(),
                              "seeds_pos": f"{int((dd > 0).sum())}/{len(dd)}", "degenerate": degenerate, "p": p})
s = pd.concat(summ)
print("## Mean over sources and seeds per target: ROC-AUC, pAUC(1%), recall at matched test FPR, and the operational"
      " point (threshold on 8,000 target benign flows: recall / achieved FPR)\n")
print(s.set_index(["table", "target", "detector"]).round(3).to_string())
tt = pd.DataFrame(tests)
tt["p_holm"] = holm(tt.p.fillna(1.0).to_numpy())
print("\n## Augmented LightGBM minus baseline, recall at matched FPR, paired by seed (Holm over all rows)\n")
print(tt.round(4).to_string(index=False))
print(f"\nDegenerate (constant per-seed difference) comparisons, tested with the exact sign test: "
      f"{int(tt.degenerate.sum())} of {len(tt)}")
print(tt[tt.degenerate].round(4).to_string(index=False))
print("\n## Count of direction x representation cells where augmentation beats BOTH baselines (Holm < 0.05)\n")
for f in ("0.001", "0.005", "0.01"):
    x = tt[tt.fpr == f]
    win = x.assign(w=(x.delta > 0) & (x.p_holm < 0.05)).groupby(["table", "dir"]).w.all()
    lose = x.assign(lz=(x.delta < 0) & (x.p_holm < 0.05)).groupby(["table", "dir"]).lz.any()
    print(f"FPR {f}: augmentation > both baselines in {int(win.sum())}/{len(win)} cells; "
          f"significantly below a baseline in {int(lose.sum())}; by target (wins): "
          + ", ".join(f"{k}: {int(v)}" for k, v in win.groupby(lambda i: i[1][-1]).sum().items()))
tt.to_csv(D / "e12_matched_fpr.csv", index=False)
