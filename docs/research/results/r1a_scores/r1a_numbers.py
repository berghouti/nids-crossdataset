"""R1a (W5, full flows) and R1b (W1, W10): per-flow scores, LightGBM large and kernel, ten seeds. Run from the repo root:
    python docs/research/results/r1a_scores/r1a_numbers.py > docs/research/results/r1a_scores/r1a_numbers.txt
Inputs are the archived analysis_*.csv written by docs/research/revision/scores_analysis.py from the Kaggle output
r1a_scores.zip (per-flow parquet files, 266 MB, not committed; sha256 in README.md). Target-benign baselines
(Isolation Forest, robust z) were run in the kernel folders only; they do not depend on the source model and use the
same per-seed augmentation/calibration split as both models.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

D = Path(__file__).parent
FIX = D.parent / "fixed5_cns2022"
S = {"cic_ids2017": "C", "cse_cic_ids2018": "S", "iot_23": "I"}
TABLES = [t for t in ["early_w1", "early_w5", "early_w10", "flows"] if (D / "lgbm" / t).is_dir()]
pd.set_option("display.width", 250)


def holm(p: np.ndarray) -> np.ndarray:
    o = np.argsort(p)
    adj = np.minimum(1, np.maximum.accumulate((len(p) - np.arange(len(p))) * p[o]))
    out = np.empty_like(adj)
    out[o] = adj
    return out


rows = pd.concat([pd.read_csv(D / m / t / "analysis_rows.csv").assign(table=t) for m in ["kernel", "lgbm"]
                  for t in TABLES])
rows["dir"] = rows.source + ">" + rows.target

print("[R0] source-model scores reproduce E1 (ROC-AUC per direction and seed vs fixed5_cns2022)")
for m in ["kernel", "lgbm"]:
    for t in TABLES:
        d = rows[(rows.model == m) & (rows.table == t) & (rows.variant == "src")]
        e = pd.read_csv(FIX / f"{t}.csv")
        e = e[(e.experiment == "E1_matrix") & (e.model == m) & (e.features == "all") & (e.train != e.test)]
        e = e.assign(source=e.train.map(S), target=e.test.map(S)).set_index(["target", "source", "seed"]).roc_auc
        x = (d.set_index(["target", "source", "seed"]).roc_auc - e).dropna()
        print(f"  {m:6s} {t:8s} n={len(x)} identical(<1e-4)={(x.abs() < 1e-4).sum()} max|diff|={x.abs().max():.4f} "
              f"mean diff={x.mean():+.5f}")

cols = ["roc_auc", "pauc_1pct", "recall@0.001", "recall@0.01", "rec_calthr", "fpr_calthr"]
print("\n[1] per target: mean over sources (and seeds); baselines use target benign flows only")
out = []
for (t, tg), g in rows.groupby(["table", "target"]):
    for (m, v), h in g.groupby(["model", "variant"]):
        per = h.groupby("source")[cols].mean()
        out.append({"table": t, "target": tg, "model": m, "variant": v, **per.mean().round(3).to_dict(),
                    "max_fpr_calthr": round(h.fpr_calthr.max(), 4),
                    "best_source_rec_calthr": round(per.rec_calthr.max(), 3) if len(per) > 1 else np.nan})
print(pd.DataFrame(out).to_string(index=False))

print(f"\n[2] augmented LightGBM minus target-benign baseline, paired by seed (Holm over all {48 * len(TABLES)} tests)")
b, a = rows[rows.variant == "tb"], rows[(rows.model == "lgbm") & (rows.variant == "aug")]
res = []
for base in ["iforest", "robustz"]:
    for (t, dr), h in a.groupby(["table", "dir"]):
        bb = b[(b.model == base) & (b.table == t) & (b.target == h.target.iloc[0])].set_index("seed")
        for c in ["roc_auc", "rec_calthr"]:
            d = (h.set_index("seed")[c] - bb[c]).dropna()
            # degenerate (constant per-seed difference): exact two-sided sign test instead of the t-test (audit)
            if d.std() <= 1e-9 * max(1.0, abs(d.mean())):
                k = int((d > 0).sum()) if d.mean() > 0 else int((d < 0).sum())
                p = stats.binomtest(k, len(d), 0.5).pvalue if d.mean() != 0 else 1.0
            else:
                p = stats.ttest_1samp(d, 0).pvalue
            res.append({"baseline": base, "table": t, "dir": dr, "metric": c, "aug": h[c].mean(), "base": bb[c].mean(),
                        "delta": d.mean(), "seeds_pos": f"{(d > 0).sum()}/{len(d)}", "p": p})
r = pd.DataFrame(res)
r["p_holm"] = holm(r.p.to_numpy())
print(r.round(4).to_string(index=False))
rc = r[r.metric == "rec_calthr"].pivot_table(index=["table", "dir"], columns="baseline", values="delta")
print(f"\n  recall at calibrated threshold: augmented > both baselines in {int((rc > 0).all(axis=1).sum())}/{len(rc)} "
      "(table, direction) combinations")
r.to_csv(D / "aug_vs_baselines.csv", index=False)

print("\n[3] capture-level bootstrap (first seed, 1000 draws, percentile 95%)")
bt = pd.concat([pd.read_csv(D / m / t / "analysis_bootstrap.csv").assign(table=t) for m in ["kernel", "lgbm"]
                for t in TABLES])
bt["dir"] = bt.source + ">" + bt.target
bt["width"] = bt.boot_hi - bt.boot_lo
print(bt[["table", "model", "variant", "dir", "auc", "boot_lo", "boot_hi", "width", "capture_groups"]].round(3)
      .to_string(index=False))
print("\n  mean width by table/model/variant:")
print(bt.groupby(["table", "model", "variant"]).width.agg(["mean", "min", "max"]).round(3).to_string())

print("\n[4] seed ensembles: 10-member ensemble minus mean single-seed ROC-AUC")
en = pd.concat([pd.read_csv(D / m / t / "analysis_ensembles.csv").assign(table=t) for m in ["kernel", "lgbm"]
                for t in TABLES])
e1, e10 = en[en.members == 1].set_index(["table", "model", "variant", "source", "target"]), \
    en[en.members == 10].set_index(["table", "model", "variant", "source", "target"])
g = (e10.auc_mean - e1.auc_mean).rename("gain").to_frame().assign(single_range=e1.auc_max - e1.auc_min)
print(g.groupby(level=[0, 1, 2]).agg(gain_mean=("gain", "mean"), gain_min=("gain", "min"), gain_max=("gain", "max"),
                                     single_range_mean=("single_range", "mean")).round(3).to_string())

print("\n[5] family-restricted ROC-AUC (family vs all target benign; mean over seeds), LightGBM W5")
fa = pd.read_csv(D / "lgbm" / "early_w5" / "analysis_families.csv")
fa["dir"] = fa.source + ">" + fa.target
print(fa.groupby(["variant", "dir", "family"]).auc.mean().unstack().round(3).to_string())
