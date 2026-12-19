"""Numbers for the paper from the E8 run (target-side calibration). Run from the repo root:
python docs/research/results/e8_calibrate/e8_numbers.py > docs/research/results/e8_calibrate/e8_numbers.txt"""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

HERE = Path(__file__).parent
TABLES = ["early_w1", "early_w5", "early_w10", "flows"]
SHORT = {"cic_ids2017": "C", "cse_cic_ids2018": "S", "iot_23": "I"}
pd.set_option("display.width", 200)


def load() -> pd.DataFrame:
    d = pd.concat([pd.read_csv(HERE / f"{t}_calibrate.csv").assign(table=t) for t in TABLES], ignore_index=True)
    if "n_adapt" not in d:  # this run's CSV: the requested size was overwritten by the test size ("n"); the rows of
        # each (table, model, seed, pair, method) are written in a fixed order, so it is recovered from that order
        k = d.groupby(["table", "model", "seed", "train", "test", "method"]).cumcount()
        sizes = {"benign": [100, 1000, 10000], "contaminated": [10000, 10000], "augment_source": [1000, 10000],
                 "augment_benign": [1000, 10000], "source": [0]}
        assert all(k[d.method == m].max() == len(v) - 1 for m, v in sizes.items())
        d["n_adapt"] = [sizes[m][i] for m, i in zip(d.method, k)]
        assert (d.n_used <= d.n_adapt).all()
    d["n"] = d["n_adapt"]
    d["pair"] = d.train.map(SHORT) + ">" + d.test.map(SHORT)
    d["cfg"] = d.method + np.where(d.n > 0, "_" + d.n.astype(int).astype(str), "") + np.where(
        d.contamination > 0, "_c" + (d.contamination * 100).round().astype(int).astype(str), "")
    return d


def ci(x: pd.Series) -> str:
    x = x.dropna()
    h = stats.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x)) if len(x) > 1 else float("nan")
    return f"{x.mean():.3f}+-{h:.3f}"


d = load()
print("## n_used (min over rows) per target and config")
print(d[d.n > 0].groupby(["test", "cfg"]).n_used.min().unstack(0).to_string())

print("\n## Mean over the 6 pairs, per seed then 95% CI over seeds: ROC-AUC / recall / FPR; share of (pair,seed) "
      "with FPR <= 2%")
order = ["source", "benign_100", "benign_1000", "benign_10000", "contaminated_10000_c1", "contaminated_10000_c5",
         "augment_source_1000", "augment_benign_1000", "augment_source_10000", "augment_benign_10000"]
for t in TABLES:
    for m in ["lgbm", "kernel"]:
        x = d[(d.table == t) & (d.model == m)]
        rows = []
        for c in order:
            g = x[x.cfg == c]
            per_seed = g.groupby("seed")[["roc_auc", "recall", "fpr"]].mean()
            rows.append({"cfg": c, "roc_auc": ci(per_seed.roc_auc), "recall": ci(per_seed.recall),
                         "fpr": ci(per_seed.fpr), "fpr_med": g.fpr.median(), "fpr_max": g.fpr.max(),
                         "ok2": (g.fpr <= 0.02).mean()})
        print(f"\n### {t} {m}\n" + pd.DataFrame(rows).to_string(index=False))

print("\n## Paired change vs source (mean over pairs per seed; Holm over all rows printed)")
tests = []
for t in TABLES:
    for m in ["lgbm", "kernel"]:
        x = d[(d.table == t) & (d.model == m)]
        base = x[x.cfg == "source"].groupby("seed")[["roc_auc", "recall", "fpr"]].mean()
        for c in ["augment_benign_1000", "augment_benign_10000"]:
            g = x[x.cfg == c].groupby("seed")[["roc_auc", "recall", "fpr"]].mean()
            diff = (g - base).dropna()
            p = stats.ttest_1samp(diff.roc_auc, 0).pvalue
            tests.append({"table": t, "model": m, "cfg": c, "d_roc_auc": ci(diff.roc_auc),
                          "pos": f"{(diff.roc_auc > 0).sum()}/{len(diff)}", "p": p})
tt = pd.DataFrame(tests)
k = len(tt)
order_p = np.argsort(tt.p.to_numpy())
adj = np.empty(k)
run = 0.0
for r, i in enumerate(order_p):
    run = max(run, min(1.0, (k - r) * tt.p.iloc[i]))
    adj[i] = run
tt["p_holm"] = adj
print(tt.to_string(index=False))

print("\n## Per pair, W5 and flows, lgbm: recall/FPR (mean over seeds)")
for t in ["early_w5", "early_w10", "flows"]:
    x = d[(d.table == t) & (d.model == "lgbm") & d.cfg.isin(["source", "benign_1000", "benign_10000",
                                                              "contaminated_10000_c5", "augment_benign_10000"])]
    g = x.groupby(["cfg", "pair"]).agg(rec=("recall", "mean"), fpr=("fpr", "mean"), auc=("roc_auc", "mean"))
    s = g.apply(lambda r: f"{r.rec:.2f}/{r.fpr:.3f}", axis=1).unstack(1)
    print(f"\n### {t}\n{s.to_string()}")
    print(g.auc.unstack(1).round(3).to_string())
