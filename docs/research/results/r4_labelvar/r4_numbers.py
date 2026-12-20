"""R4: CSE label policy, LightGBM large, seeds 1337, 7, 42, 123, 2026 (CIC corrected and IoT-23 labels unchanged).
A = schedule labels (fixed3_corrected), B = drop_attempted, C = add_new, D = CNS2022 (fixed5_cns2022).
Revision 2 (R6d): E = both (exactly the removals of B plus the additions of C), F = CNS2022 with the ambiguous
attempted flows labelled as attacks (40 B header bound). E and F are tested in a separate block with its own Holm
correction, so the A-D block is unchanged.
Run from the repo root:
    python docs/research/results/r4_labelvar/r4_numbers.py > docs/research/results/r4_labelvar/r4_numbers.txt
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

D = Path(__file__).parent
R = D.parent
SEEDS5 = [1337, 7, 42, 123, 2026]
TABLES = ["early_w1", "early_w5", "early_w10", "flows"]
CSE, CIC, IOT = "cse_cic_ids2018", "cic_ids2017", "iot_23"
AB = {CIC: "C", CSE: "S", IOT: "I"}
POL = {"A schedule": lambda t: R / "fixed3_corrected" / f"{t}.csv", "B drop_attempted": lambda t: D / f"drop_attempted_{t}.csv",
       "C add_new": lambda t: D / f"add_new_{t}.csv", "D CNS2022": lambda t: R / "fixed5_cns2022" / f"{t}.csv"}


def load(p: Path) -> pd.DataFrame:
    d = pd.read_csv(p)
    d = d[(d.model == "lgbm") & d.seed.isin(SEEDS5)]
    assert d[d.experiment == "E1_matrix"].seed.nunique() == 5, p
    return d


def ci(x: pd.Series) -> str:
    h = x.std(ddof=1) * stats.t.ppf(0.975, len(x) - 1) / np.sqrt(len(x))
    return f"{x.mean():.3f}+-{h:.3f}"


def e1(d: pd.DataFrame) -> pd.DataFrame:
    return d[(d.experiment == "E1_matrix") & (d.features == "all")]


rows, pairs, abl, comp, diffs = [], [], [], [], []
per_seed: dict[tuple[str, str], pd.Series] = {}
for t in TABLES:
    for name, f in POL.items():
        d = load(f(t))
        e = e1(d)
        x = e[e.train != e.test]
        c = x.groupby("seed").roc_auc.mean()
        cs = x[(x.train == CSE) | (x.test == CSE)].groupby("seed").roc_auc.mean()
        oth = x[(x.train != CSE) & (x.test != CSE)].groupby("seed").roc_auc.mean()
        ind = e[(e.train == CSE) & (e.test == CSE)]
        per_seed[(t, name)] = c
        rows.append({"table": t, "policy": name, "cross6": ci(c), "cse_pairs4": f"{cs.mean():.3f}",
                     "cic_iot_pairs2": f"{oth.mean():.3f}", "cse_in_domain": f"{ind.roc_auc.mean():.3f}",
                     "lodo_to_cse": f"{d[(d.experiment == 'E2_lodo') & (d.test == CSE)].roc_auc.mean():.3f}"})
        tc = e[e.test == CSE].iloc[0]
        comp.append({"table": t, "policy": name, "cse_test_n": int(tc.n), "cse_test_attack_share": round(tc.attack_share, 3)})
        pm = x.groupby(["train", "test"]).roc_auc.mean()
        pairs.append({"table": t, "policy": name, **{f"{AB[a]}>{AB[b]}": round(v, 3) for (a, b), v in pm.items()}})
        for g in ("-os_fingerprint", "-size"):
            a = d[(d.experiment == "E6_ablation") & (d.features == g) & (d.train != d.test)]
            dd = (a.groupby("seed").roc_auc.mean() - c).dropna()
            pd_ = (a.set_index(["seed", "train", "test"]).roc_auc - x.set_index(["seed", "train", "test"]).roc_auc)
            pd_ = pd_.groupby(level=[1, 2]).mean()
            abl.append({"table": t, "policy": name, "removed": g[1:], "delta_cross": f"{dd.mean():+.3f}",
                        "ci95": f"{dd.std(ddof=1) * stats.t.ppf(0.975, len(dd) - 1) / np.sqrt(len(dd)):.3f}",
                        "seeds_pos": f"{int((dd > 0).sum())}/{len(dd)}",
                        "C>I": f"{pd_[(CIC, IOT)]:+.3f}", "I>C": f"{pd_[(IOT, CIC)]:+.3f}",
                        "S>I": f"{pd_[(CSE, IOT)]:+.3f}", "C>S": f"{pd_[(CIC, CSE)]:+.3f}"})
    a = per_seed[(t, "A schedule")]
    for name in ("B drop_attempted", "C add_new", "D CNS2022"):
        dd = per_seed[(t, name)] - a
        p = stats.ttest_1samp(dd, 0).pvalue
        diffs.append({"table": t, "vs_A": name, "delta_cross6": round(dd.mean(), 4), "seeds_pos": f"{int((dd > 0).sum())}/5", "p": p})
    sumbc = (per_seed[(t, "B drop_attempted")] - a) + (per_seed[(t, "C add_new")] - a)
    diffs.append({"table": t, "vs_A": "(B-A)+(C-A)", "delta_cross6": round(sumbc.mean(), 4), "seeds_pos": "", "p": np.nan})

df = pd.DataFrame(diffs)
ok = df.p.notna()
ps = df.loc[ok, "p"].to_numpy()
order = np.argsort(ps)
holm = np.empty_like(ps)
run = 0.0
for k, i in enumerate(order):
    run = max(run, min(1.0, (len(ps) - k) * ps[i]))
    holm[i] = run
df.loc[ok, "p_holm"] = holm
pd.set_option("display.width", 250)
print("## CSE test set per policy (unknown flows are excluded, so the evaluated CSE flows differ by policy)\n")
print(pd.DataFrame(comp).to_string(index=False))
print("\n## Mean cross-dataset ROC-AUC (six pairs; 95% t-interval over 5 seeds), CSE pairs, CIC/IoT pairs, CSE in-domain\n")
print(pd.DataFrame(rows).to_string(index=False))
print("\n## Per pair (mean over seeds)\n")
print(pd.DataFrame(pairs).to_string(index=False))
print("\n## Change of mean cross ROC-AUC against A, paired by seed (Holm over the 12 tests)\n")
print(df.to_string(index=False))
print("\n## Ablation per policy (paired by seed; per-direction mean changes)\n")
print(pd.DataFrame(abl).to_string(index=False))

# ---------------------------------------------------------------------------------------------- R6d: E and F
POL2 = {"E both": lambda t: D / f"both_{t}.csv", "F hdr40": lambda t: D / f"hdr40_{t}.csv"}
rows2, comp2, pairs2, diffs2, abl2 = [], [], [], [], []
for t in TABLES:
    for name, f in POL2.items():
        d = load(f(t))
        e = e1(d)
        x = e[e.train != e.test]
        c = x.groupby("seed").roc_auc.mean()
        per_seed[(t, name)] = c
        ind = e[(e.train == CSE) & (e.test == CSE)]
        cs = x[(x.train == CSE) | (x.test == CSE)].groupby("seed").roc_auc.mean()
        rows2.append({"table": t, "policy": name, "cross6": ci(c), "cse_pairs4": f"{cs.mean():.3f}",
                      "cse_in_domain": f"{ind.roc_auc.mean():.3f}"})
        tc = e[e.test == CSE].iloc[0]
        comp2.append({"table": t, "policy": name, "cse_test_n": int(tc.n),
                      "cse_test_attack_share": round(tc.attack_share, 3)})
        pm = x.groupby(["train", "test"]).roc_auc.mean()
        pairs2.append({"table": t, "policy": name, **{f"{AB[a]}>{AB[b]}": round(v, 3) for (a, b), v in pm.items()}})
        for g in ("-os_fingerprint", "-size"):
            a = d[(d.experiment == "E6_ablation") & (d.features == g) & (d.train != d.test)]
            dd = (a.groupby("seed").roc_auc.mean() - c).dropna()
            abl2.append({"table": t, "policy": name, "removed": g[1:], "delta_cross": f"{dd.mean():+.3f}",
                         "seeds_pos": f"{int((dd > 0).sum())}/{len(dd)}"})
    a, dcns = per_seed[(t, "A schedule")], per_seed[(t, "D CNS2022")]
    for lab, dd in (("E - A", per_seed[(t, "E both")] - a), ("E - D", per_seed[(t, "E both")] - dcns),
                    ("F - D", per_seed[(t, "F hdr40")] - dcns),
                    ("(E-A) - [(B-A)+(C-A)]", (per_seed[(t, "E both")] - a)
                     - ((per_seed[(t, "B drop_attempted")] - a) + (per_seed[(t, "C add_new")] - a)))):
        diffs2.append({"table": t, "contrast": lab, "delta_cross6": round(dd.mean(), 4),
                       "seeds_pos": f"{int((dd > 0).sum())}/5", "p": stats.ttest_1samp(dd, 0).pvalue})
d2 = pd.DataFrame(diffs2)
ps = d2.p.to_numpy()
order = np.argsort(ps)
h2 = np.empty_like(ps)
run = 0.0
for k, i in enumerate(order):
    run = max(run, min(1.0, (len(ps) - k) * ps[i]))
    h2[i] = run
d2["p_holm"] = h2
print("\n\n# Revision 2 (R6d): E = both, F = 40 B extreme\n")
print("## CSE test set\n")
print(pd.DataFrame(comp2).to_string(index=False))
print("\n## Mean cross-dataset ROC-AUC\n")
print(pd.DataFrame(rows2).to_string(index=False))
print("\n## Per pair\n")
print(pd.DataFrame(pairs2).to_string(index=False))
print("\n## Contrasts, paired by seed (Holm over these 16 tests)\n")
print(d2.to_string(index=False))
print("\n## Ablation per policy\n")
print(pd.DataFrame(abl2).to_string(index=False))
