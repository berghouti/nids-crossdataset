"""Summarise several `xdataset run` results.csv files with seed-level confidence intervals.

    python -m nids.research.xsummary --runs early_w1=w1.csv early_w5=w5.csv ... \
        --compare early_w5_noos:early_w5 --out summary.md

* every number is a mean over seeds with a 95% t-interval over seeds (seed = the unit of replication);
* "cross" = mean over the train != test pairs computed per seed first, so the interval is over seeds;
* E6 / E7 effects are PAIRED with the full-feature lgbm model of the same train/test/seed;
* --compare A:B pairs run A with run B by (model, train, test, seed) on their common seeds (paired t-test).
No model is trained here.
"""

from __future__ import annotations

import argparse
from collections.abc import Sequence
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats


def ci(x: Sequence[float] | pd.Series) -> tuple[float, float, int]:
    """Mean and 95% t half-width over replicates."""
    a = np.asarray(pd.Series(x).dropna(), dtype=float)
    if len(a) == 0:
        return float("nan"), float("nan"), 0
    if len(a) == 1:
        return float(a[0]), float("nan"), 1
    half = float(stats.t.ppf(0.975, len(a) - 1) * a.std(ddof=1) / np.sqrt(len(a)))
    return float(a.mean()), half, len(a)


def fmt(m: float, h: float) -> str:
    if np.isnan(m):
        return ""
    return f"{m:.3f}" if np.isnan(h) else f"{m:.3f} ± {h:.3f}"


def _md(df: pd.DataFrame) -> str:
    cols = [str(c) for c in df.columns]
    out = ["| " + " | ".join([""] + cols) + " |", "|" + "---|" * (len(cols) + 1)]
    for idx, r in df.iterrows():
        out.append("| " + " | ".join([str(idx), *[str(v) for v in r.to_numpy()]]) + " |")
    return "\n".join(out)


def _paired(res: pd.DataFrame, exp: str, col: str) -> pd.DataFrame:
    """Rows of `exp` with d_roc = roc_auc - roc_auc of the full lgbm model on the same train/test/seed."""
    base = res[(res["experiment"] == "E1_matrix") & (res["model"] == "lgbm")].set_index(["train", "test", "seed"])
    x = res[res["experiment"] == exp].join(base["roc_auc"], on=["train", "test", "seed"], rsuffix="_full")
    x["d_roc"] = x["roc_auc"] - x["roc_auc_full"]
    x["kind"] = np.where(x["train"] == x["test"], "in", "cross")
    return x.dropna(subset=["d_roc", col])


def overview(runs: dict[str, pd.DataFrame]) -> pd.DataFrame:
    rows = {}
    for name, res in runs.items():
        e1 = res[res["experiment"] == "E1_matrix"]
        for model in sorted(e1["model"].unique()):
            m = e1[e1["model"] == model]
            cross = m[m["train"] != m["test"]].groupby("seed")["roc_auc"].mean()
            ind = m[m["train"] == m["test"]].groupby("seed")["roc_auc"].mean()
            c, i = ci(cross), ci(ind)
            rows[f"{name} / {model}"] = {"cross ROC-AUC": fmt(c[0], c[1]), "in-domain ROC-AUC": fmt(i[0], i[1]),
                                         "seeds": c[2]}
    return pd.DataFrame(rows).T


def pairs(runs: dict[str, pd.DataFrame], model: str) -> pd.DataFrame:
    rows = {}
    for name, res in runs.items():
        m = res[(res["experiment"] == "E1_matrix") & (res["model"] == model) & (res["train"] != res["test"])]
        rows[name] = {f"{a} → {b}": fmt(*ci(g["roc_auc"])[:2]) for (a, b), g in m.groupby(["train", "test"])}
    return pd.DataFrame(rows).T


def ablation(res: pd.DataFrame) -> pd.DataFrame:
    x = _paired(res, "E6_ablation", "features")
    rows = {}
    for g, gx in x.groupby("features"):
        cross = gx[gx["kind"] == "cross"].groupby("seed")["d_roc"].mean()
        ind = gx[gx["kind"] == "in"].groupby("seed")["d_roc"].mean()
        c, i = ci(cross), ci(ind)
        p = float(stats.ttest_1samp(cross, 0).pvalue) if len(cross) > 1 and cross.std() > 0 else float("nan")
        rows[g] = {"Δ cross": fmt(c[0], c[1]), "Δ in-domain": fmt(i[0], i[1]),
                   "seeds > 0": f"{int((cross > 0).sum())}/{len(cross)}", "p (t-test)": f"{p:.3g}"}
    out = pd.DataFrame(rows).T
    return out.sort_values("Δ cross", key=lambda s: s.str.split(" ").str[0].astype(float), ascending=False)


def ablation_pairs(res: pd.DataFrame, group: str) -> pd.DataFrame:
    x = _paired(res, "E6_ablation", "features")
    x = x[(x["features"] == f"-{group}") & (x["kind"] == "cross")]
    return pd.DataFrame({f"{a} → {b}": {"Δ ROC-AUC": fmt(*ci(g["d_roc"])[:2])}
                         for (a, b), g in x.groupby(["train", "test"])}).T


def adaptation(res: pd.DataFrame) -> pd.DataFrame:
    x = _paired(res, "E7_da", "method")
    rows = {}
    for meth, g in x.groupby("method"):
        per_seed = g.groupby("seed")["d_roc"].mean()
        c = ci(per_seed)
        rows[meth] = {"Δ cross ROC-AUC": fmt(c[0], c[1]), "seeds > 0": f"{int((per_seed > 0).sum())}/{len(per_seed)}",
                      "worst pair": f"{g.groupby(['train', 'test'])['d_roc'].mean().min():+.3f}",
                      "best pair": f"{g.groupby(['train', 'test'])['d_roc'].mean().max():+.3f}"}
    return pd.DataFrame(rows).T


def compare(a: pd.DataFrame, b: pd.DataFrame) -> pd.DataFrame:
    """Run a minus run b, paired by (model, train, test, seed) on common seeds."""
    key = ["model", "train", "test", "seed"]
    ea = a[a["experiment"] == "E1_matrix"].set_index(key)["roc_auc"]
    eb = b[b["experiment"] == "E1_matrix"].set_index(key)["roc_auc"]
    d = (ea - eb).dropna().rename("d").reset_index()
    rows = {}
    for (model, tr, te), g in d.groupby(["model", "train", "test"]):
        c = ci(g["d"])
        p = float(stats.ttest_1samp(g["d"], 0).pvalue) if c[2] > 1 and g["d"].std() > 0 else float("nan")
        rows[f"{model}: {tr} → {te}"] = {"Δ ROC-AUC": fmt(c[0], c[1]), "p": f"{p:.3g}", "seeds": c[2]}
    for model, g in d[d["train"] != d["test"]].groupby("model"):
        c = ci(g.groupby("seed")["d"].mean())
        rows[f"{model}: mean of cross pairs"] = {"Δ ROC-AUC": fmt(c[0], c[1]), "p": "", "seeds": c[2]}
    return pd.DataFrame(rows).T


def summarise(runs: dict[str, pd.DataFrame], comparisons: Sequence[tuple[str, str]] = ()) -> str:
    parts = ["# Cross-dataset summary (95% t-intervals over seeds)\n",
             "## Overview\n", _md(overview(runs)), ""]
    for model in ("kernel", "lgbm"):
        parts += [f"## Cross-dataset ROC-AUC per pair - {model}\n", _md(pairs(runs, model)), ""]
    for name, res in runs.items():
        if (res["experiment"] == "E6_ablation").any():
            parts += [f"## E6 ablation - {name} (lgbm, paired by seed)\n", _md(ablation(res)), ""]
            if (res["features"] == "-os_fingerprint").any():
                parts += [f"Per pair, removing os_fingerprint ({name}):\n", _md(ablation_pairs(res, "os_fingerprint")), ""]
        if (res["experiment"] == "E7_da").any():
            parts += [f"## E7 domain adaptation - {name} (lgbm, paired by seed)\n", _md(adaptation(res)), ""]
    for a, b in comparisons:
        parts += [f"## {a} minus {b} (paired by model/pair/seed)\n", _md(compare(runs[a], runs[b])), ""]
    return "\n".join(parts)


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m nids.research.xsummary", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runs", nargs="+", required=True, help="name=results.csv")
    ap.add_argument("--compare", nargs="*", default=[], help="A:B pairs of run names (A minus B)")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    runs = {}
    for spec in a.runs:
        name, _, path = spec.partition("=")
        runs[name] = pd.read_csv(path)
    comps: list[tuple[str, str]] = [(c.split(":", 1)[0], c.split(":", 1)[-1]) for c in a.compare]
    for x, y in comps:
        if x not in runs or y not in runs:
            raise SystemExit(f"--compare {x}:{y}: unknown run name")
    a.out.write_text(summarise(runs, comps))
    print(f"wrote {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
