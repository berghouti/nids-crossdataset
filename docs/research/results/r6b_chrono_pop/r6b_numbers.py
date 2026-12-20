"""R6b: E11 (strictly chronological target split) and E14 (train on one population, test on the other).
Run from the repo root:
    .venv/bin/python docs/research/results/r6b_chrono_pop/r6b_numbers.py > docs/research/results/r6b_chrono_pop/r6b_numbers.txt
E11 is compared with R1a (same seeds 1337, 7, 42, 123, 2026; same budgets; temporal split per capture AND label).
E14 cross-dataset test sets are identical to the reference runs (same n), so rows are paired by (direction, seed).
The per-flow score files of E11 are not archived (about 110 MB); the analysis CSVs are."""
from pathlib import Path

import pandas as pd
from scipy import stats

H = Path(__file__).parent
R = H.parent
TABLES = ["early_w1", "early_w5", "early_w10", "flows"]
S = {"cic_ids2017": "C", "cse_cic_ids2018": "S", "iot_23": "I"}
SEEDS5 = [1337, 7, 42, 123, 2026]
pd.set_option("display.width", 220)


def holm(p: pd.Series) -> list[float]:
    order = p.sort_values().index
    m, adj, run = len(p), {}, 0.0
    for i, k in enumerate(order):
        run = max(run, min(1.0, (m - i) * p[k]))
        adj[k] = run
    return [adj[k] for k in p.index]


def tt(x: pd.Series) -> tuple[float, str, float]:
    x = x.dropna()
    return x.mean(), f"{int((x > 0).sum())}/{len(x)}", (stats.ttest_1samp(x, 0).pvalue if x.std() > 0 else 1.0)


# ------------------------------------------------------------------------------------------------ E11
print("=" * 100 + "\n[E11] strictly chronological target split vs the R1a split (LightGBM, 5 seeds, mean over sources)")
rows = []
for t in ["early_w5", "flows"]:
    ch = pd.read_csv(H / "chrono" / t / "analysis_rows.csv")
    orig = pd.concat([pd.read_csv(R / "r1a_scores" / m / t / "analysis_rows.csv") for m in ("lgbm", "kernel")])
    orig = orig[orig.model.isin(["lgbm", "iforest", "robustz"]) & orig.seed.isin(SEEDS5)]
    for name, d in (("chrono", ch), ("r1a", orig)):
        d = d.assign(det=d.model.where(d.model != "lgbm", "lgbm_" + d.variant))
        g = d.groupby(["target", "det"])[["roc_auc", "recall@0.01", "rec_calthr", "fpr_calthr"]].mean()
        rows.append(g.assign(table=t, split=name).reset_index())
e11 = pd.concat(rows)
piv = e11.pivot_table(index=["table", "target", "det"], columns="split",
                      values=["roc_auc", "recall@0.01", "rec_calthr", "fpr_calthr"])
print(piv.round(3).to_string())

print("\nAugmentation gain (aug - src ROC-AUC), paired by (source, seed): chrono vs R1a")
gl = []
for t in ["early_w5", "flows"]:
    ch = pd.read_csv(H / "chrono" / t / "analysis_rows.csv")
    orig = pd.read_csv(R / "r1a_scores" / "lgbm" / t / "analysis_rows.csv")
    orig = orig[orig.seed.isin(SEEDS5) & (orig.model == "lgbm")]
    for name, d in (("chrono", ch), ("r1a", orig)):
        p = d[d.model == "lgbm"].pivot_table(index=["target", "source", "seed"], columns="variant", values="roc_auc")
        gl.append((p["aug"] - p["src"]).rename("gain").reset_index().assign(table=t, split=name))
g = pd.concat(gl).pivot_table(index=["table", "target", "source", "seed"], columns="split", values="gain")
out = []
for (t, tgt), q in g.groupby(level=["table", "target"]):
    m, pos, p = tt(q["chrono"])
    out.append({"table": t, "target": tgt, "gain_r1a": q["r1a"].mean(), "gain_chrono": m, "chrono_pos": pos,
                "p_gain_chrono": p, "chrono_minus_r1a": (q["chrono"] - q["r1a"]).mean()})
out = pd.DataFrame(out)
out["p_holm"] = holm(out.p_gain_chrono)
print(out.round(4).to_string(index=False))

print("\nTest composition under the chronological split (the per-capture time cut also cuts across attack schedules):")
for t in ["early_w5"]:
    fam = pd.read_csv(H / "chrono" / t / "analysis_families.csv")
    print(fam.groupby(["target", "family"]).n_family.first().to_string())
print("\nFamily-restricted ROC-AUC (family vs benign) on CIC-IDS2017, same family under both splits:")
for t in ["early_w5", "flows"]:
    ch = pd.read_csv(H / "chrono" / t / "analysis_families.csv")
    o = pd.concat([pd.read_csv(R / "r1a_scores" / m / t / "analysis_families.csv") for m in ("lgbm", "kernel")])
    o = o[o.seed.isin(SEEDS5)]
    for fam in ["ddos", "bruteforce"]:
        for det, (mod, var) in {"aug": ("lgbm", "aug"), "src": ("lgbm", "src"), "iforest": ("iforest", "tb"),
                                "robustz": ("robustz", "tb")}.items():
            v = [d[(d.target == "C") & (d.family == fam) & (d.model == mod) & (d.variant == var)].auc.mean()
                 for d in (ch, o)]
            print(f"{t:9s} {fam:10s} {det:8s} chrono {v[0]:.3f}  r1a {v[1]:.3f}  diff {v[0] - v[1]:+.3f}")

print("\nMatched 1% FPR under the chronological split: augmented LightGBM vs both target-benign baselines")
for t in ["early_w5", "flows"]:
    ch = pd.read_csv(H / "chrono" / t / "analysis_rows.csv")
    aug = ch[(ch.model == "lgbm") & (ch.variant == "aug")].groupby(["target", "source"])["recall@0.01"].mean()
    base = ch[ch.model.isin(["iforest", "robustz"])].groupby(["target", "model"])["recall@0.01"].mean().unstack()
    for (tgt, src), v in aug.items():
        print(f"{t:9s} {src}>{tgt}: aug {v:.3f}  iforest {base.loc[tgt, 'iforest']:.3f}  robustz "
              f"{base.loc[tgt, 'robustz']:.3f}  {'above both' if v > base.loc[tgt].max() else 'not above both'}")

# ------------------------------------------------------------------------------------------------ E14
print("\n" + "=" * 100 + "\n[E14] training population vs test population (LightGBM, 5 seeds, cross-dataset rows)")


def e1(path: Path, model: str = "lgbm") -> pd.DataFrame:
    d = pd.read_csv(path)
    d = d[(d.experiment == "E1_matrix") & (d.features == "all") & (d.model == model) & d.seed.isin(SEEDS5)]
    return d.assign(dir=d.train.map(S) + ">" + d.test.map(S))


res = []
for t in TABLES:
    f2n = e1(H / "pop" / "fixed_to_natural" / t / "results.csv")
    n2f = e1(H / "pop" / "natural_to_fixed" / t / "results.csv")
    natnat = e1(R / "r2_natural_ablation" / f"{t}.csv")
    fixfix = e1(R / "fixed5_cns2022" / f"{t}.csv")
    for test_pop, alt, ref in (("natural", f2n, natnat), ("fixed", n2f, fixfix)):
        a = alt[alt.train != alt.test].set_index(["dir", "seed"])
        b = ref[ref.train != ref.test].set_index(["dir", "seed"])
        assert (a.n == b.n.reindex(a.index)).all(), f"{t} {test_pop}: test sets differ"
        dlt = (a.roc_auc - b.roc_auc).dropna()
        m, pos, p = tt(dlt.groupby("seed").mean())
        per = dlt.groupby("dir").mean()
        res.append({"table": t, "test_pop": test_pop, "train_same_pop": b.roc_auc.groupby("seed").mean().mean(),
                    "train_other_pop": a.roc_auc.groupby("seed").mean().mean(), "delta": m, "seeds_pos": pos, "p": p,
                    "dirs_up": int((per > 0.02).sum()), "dirs_down": int((per < -0.02).sum()),
                    "max_dir": per.idxmax(), "max": per.max(), "min_dir": per.idxmin(), "min": per.min()})
        ina = alt[alt.train == alt.test].groupby("train").roc_auc.mean()
        print(f"{t:9s} test {test_pop:7s}: in-domain (other-population training, disjoint flows) "
              + ", ".join(f"{S[k]} {v:.3f}" for k, v in ina.items()))
res = pd.DataFrame(res)
res["p_holm"] = holm(res.p)
print("\ndelta = (trained on the other population) - (trained on the test population), same test flows")
print(res.round(4).to_string(index=False))
