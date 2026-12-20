"""R6c: E15 (train/test on shared attack families only) and E17 in the paper (termination-feature ablation; labelled E18 in the interim protocol), fixed and natural
populations, LightGBM, 5 seeds. Run from the repo root:
    .venv/bin/python docs/research/results/r6c_families/r6c_numbers.py > docs/research/results/r6c_families/r6c_numbers.txt
Paired by seed; tests on the per-seed cross-dataset means (or per-direction values), Holm within each block."""
from pathlib import Path

import pandas as pd
from scipy import stats

H = Path(__file__).parent
TABLES = ["early_w1", "early_w5", "early_w10", "flows"]
S = {"cic_ids2017": "C", "cse_cic_ids2018": "S", "iot_23": "I"}
pd.set_option("display.width", 200)


def holm(p: pd.Series) -> list[float]:
    order = p.sort_values().index
    m, adj, run = len(p), {}, 0.0
    for i, k in enumerate(order):
        run = max(run, min(1.0, (m - i) * p[k]))
        adj[k] = run
    return [adj[k] for k in p.index]


def load(pop: str) -> pd.DataFrame:
    d = pd.concat([pd.read_csv(H / pop / "compare" / t / "results.csv").assign(table=t) for t in TABLES])
    d["dir"] = d.train.map(S) + ">" + d.test.map(S)
    return d[d.train != d.test]


def ttest(x: pd.Series) -> tuple[float, int, float]:
    x = x.dropna()
    return x.mean(), int((x > 0).sum()), stats.ttest_1samp(x, 0).pvalue if x.std() > 0 else 1.0


for pop in ["fixed", "natural"]:
    d = load(pop)
    assert d.seed.nunique() == 5
    e1 = d[(d.experiment == "E1_matrix") & (d.features == "all")].set_index(["table", "dir", "seed"]).roc_auc
    print("=" * 100 + f"\n[E15] {pop} population: shared attack families only minus all labels (ROC-AUC, per direction)")
    f = d[d.experiment == "E15_family"].set_index(["table", "dir", "seed"])
    rows = []
    for (t, dr), g in (f.roc_auc - e1).dropna().groupby(level=["table", "dir"]):
        m, pos, p = ttest(g)
        fam = f.loc[(t, dr)].families.iloc[0]
        rows.append({"table": t, "dir": dr, "families": fam, "all_labels": e1.loc[(t, dr)].mean(),
                     "shared_only": f.loc[(t, dr)].roc_auc.mean(), "delta": m, "seeds_pos": f"{pos}/5", "p": p})
    r = pd.DataFrame(rows)
    r["p_holm"] = holm(r.p)
    print(r.round(4).to_string(index=False))
    cm = (f.roc_auc.groupby(["table", "seed"]).mean() - e1.groupby(["table", "seed"]).mean()).groupby("table")
    print("cross-dataset mean change per table:", {t: round(g.mean(), 4) for t, g in cm})
    print(f"\n[E17, interim label E18] {pop} population: ablation of termination features (change of cross-dataset mean ROC-AUC)")
    a = d[d.experiment == "E6_ablation"]
    rows = []
    for (t, fs), g in a.groupby(["table", "features"]):
        delta = (g.groupby("seed").roc_auc.mean() - e1.loc[t].groupby("seed").mean())
        m, pos, p = ttest(delta)
        per = (g.set_index(["dir", "seed"]).roc_auc - e1.loc[t]).groupby("dir").mean()
        rows.append({"table": t, "removed": fs.lstrip("-"), "cross_all": e1.loc[t].groupby("seed").mean().mean(),
                     "delta": m, "seeds_pos": f"{pos}/5", "p": p, "max_dir": per.idxmax(),
                     "max_dir_delta": per.max(), "min_dir": per.idxmin(), "min_dir_delta": per.min()})
    r = pd.DataFrame(rows)
    r["p_holm"] = holm(r.p)
    print(r.round(4).to_string(index=False))
    print()
