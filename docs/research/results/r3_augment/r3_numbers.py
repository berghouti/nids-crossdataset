"""R3: benign-augmentation budget, contaminated augmentation and controlled augmentation weight (xfixed5, W5 and
full flows, LightGBM large and kernel, five seeds = 1337, 7, 42, 123, 2026; threshold on 8,000 further target benign
flows). Run from the repo root:
    python docs/research/results/r3_augment/r3_numbers.py > docs/research/results/r3_augment/r3_numbers.txt
All metrics: mean over the six directions; intervals/paired tests over seeds (per-seed mean over directions).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

D = Path(__file__).parent
pd.set_option("display.width", 250)
COLS = ["roc_auc", "recall", "fpr"]


def load(part: str) -> pd.DataFrame:
    return pd.concat([pd.read_csv(D / part / m / t / "calibrate.csv").assign(table=t)
                      for m in ("kernel", "lgbm") for t in ("early_w5", "flows")], ignore_index=True)


def per_seed(d: pd.DataFrame) -> pd.DataFrame:
    return d.groupby(["table", "model", "seed"])[COLS].mean()


def paired(a: pd.DataFrame, b: pd.DataFrame, col: str = "roc_auc") -> pd.DataFrame:
    x = (per_seed(a)[col] - per_seed(b)[col]).dropna()
    g = x.groupby(level=[0, 1])
    return pd.DataFrame({"delta": g.mean(), "ci95": g.std(ddof=1) * stats.t.ppf(0.975, 4) / np.sqrt(g.size()),
                         "seeds_pos": g.apply(lambda v: f"{(v > 0).sum()}/{len(v)}"),
                         "p": g.apply(lambda v: stats.ttest_1samp(v, 0).pvalue)})


b, c = load("budget"), load("contam")
aug = b[b.method == "augment_benign"]
src = b[b.method == "source"]
rec = b[b.method == "benign"]

print("[1] budget curve: augment_benign (threshold on target benign), mean over directions and seeds")
curve = aug.groupby(["table", "model", "n_adapt"])[COLS].mean().round(4)
curve["max_fpr"] = aug.groupby(["table", "model", "n_adapt"]).fpr.max().round(4)
ref = pd.concat({"source thr.": src.groupby(["table", "model"])[COLS].mean(),
                 "recalibrated 8000": rec.groupby(["table", "model"])[COLS].mean()}).round(4)
print(curve.to_string())
print("\nreferences (no augmentation):")
print(ref.to_string())

print("\n[1b] ROC-AUC gain over the source model, paired by seed, per budget")
rows = []
for n in sorted(aug.n_adapt.unique()):
    q = paired(aug[aug.n_adapt == n], src).assign(n_aug=n)
    rows.append(q)
g = pd.concat(rows).reset_index().set_index(["table", "model", "n_aug"]).round(4)
print(g.to_string())

print("\n[1c] smallest budget within 0.01 ROC-AUC of the best budget (mean)")
for (t, m), q in curve.groupby(level=[0, 1]):
    s = q.roc_auc.droplevel([0, 1])
    print(f"  {t:8s} {m:6s} best n={s.idxmax():>5d} ({s.max():.3f}); within 0.01 from n={s[s >= s.max() - 0.01].index.min()}")

clean = c[c.method == "augment_benign"]
print("\n[2] contaminated augmentation (fraction of the 10,000 augmentation flows that are target attacks labelled "
      "benign), change vs the clean 10,000")
rows = []
for cc in sorted(c[c.method == "augment_contaminated"].contamination.unique()):
    q = c[(c.method == "augment_contaminated") & (c.contamination == cc)]
    for col in ("roc_auc", "recall"):
        rows.append(paired(q, clean, col).assign(contamination=cc, metric=col))
ct = pd.concat(rows).reset_index()
lvl = c[c.method == "augment_contaminated"].groupby(["table", "model", "contamination"])[COLS].mean().round(4)
print(lvl.to_string())
print()
print(ct.round(4).to_string(index=False))

w = c[c.method == "augment_weighted"]
print("\n[3] controlled weight: the same 10,000 flows with total weight 1,000, vs clean 10,000 (weight 10,000) and vs "
      "1,000 flows (budget run, same seeds)")
a1k = aug[aug.n_adapt == 1000]
lv = pd.concat({"aug 1000 flows": a1k.groupby(["table", "model"])[COLS].mean(),
                "aug 10000 flows": clean.groupby(["table", "model"])[COLS].mean(),
                "10000 flows, weight 1000": w.groupby(["table", "model"])[COLS].mean()}).round(4)
print(lv.to_string())
print("\n  weighted minus clean 10,000:")
print(paired(w, clean).round(4).to_string())
print("\n  weighted minus 1,000 flows:")
print(paired(w, a1k).round(4).to_string())
print("\n  check: clean 10,000 in the contamination run vs the budget run (same seeds, should be equal):")
print(paired(clean, aug[aug.n_adapt == 10000]).round(5).to_string())
