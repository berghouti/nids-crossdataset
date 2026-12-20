"""Paper figures from the archived result CSVs (no training). Run from the repo root with matplotlib installed:
    python docs/research/paper/figures/make_figures.py
Writes fig_pairs.pdf, fig_calibration.pdf, fig_models.pdf, fig_ablation_dirs.pdf and fig_burden.pdf next to this
script (the last two from docs/research/revision/*.csv, written by analyses.py).
Colours: validated reference palette (categorical slots 1-3; blue/red diverging pair with a grey midpoint).
"""
from __future__ import annotations

from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
from scipy import stats

HERE = Path(__file__).parent
RES = HERE.parent.parent / "results"
MAIN, E8, MODELS = RES / "fixed5_cns2022", RES / "e8_calibrate", RES / "models_cns2022"
TABLES = ["early_w1", "early_w5", "early_w10", "flows"]
TNAME = {"early_w1": "$W{=}1$", "early_w5": "$W{=}5$", "early_w10": "$W{=}10$", "flows": "Full flow"}
SHORT = {"cic_ids2017": "C", "cse_cic_ids2018": "S", "iot_23": "I"}
PAIRS = ["C>S", "C>I", "S>C", "S>I", "I>C", "I>S"]
INK, INK2, GRID = "#191919", "#666666", "#e7e7e7"
S1, S2, S3 = "#257de0", "#f47230", "#00b894"  # categorical slots 1-3
mpl.rcParams.update({"font.size": 8, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
                     "ytick.color": INK2, "text.color": INK, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titlesize": 8.5, "legend.frameon": False, "pdf.fonttype": 42})
W = 6.5  # \textwidth in inches


def pair(df: pd.DataFrame) -> pd.Series:
    return df.train.map(SHORT) + ">" + df.test.map(SHORT)


def arrow(p: str) -> str:
    return p.replace(">", r"$\rightarrow$")


def ci95(x: pd.Series) -> float:
    return float(stats.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))) if len(x) > 1 else float("nan")


def fig_pairs() -> None:
    """Large-model cross-dataset ROC-AUC per pair and representation; diverging around chance (0.5)."""
    m = np.zeros((len(TABLES), len(PAIRS)))
    for i, t in enumerate(TABLES):
        d = pd.read_csv(MAIN / f"{t}.csv")
        d = d[(d.experiment == "E1_matrix") & (d.model == "lgbm") & (d.features == "all") & (d.train != d.test)]
        g = d.assign(pair=pair(d)).groupby("pair").roc_auc.mean()
        m[i] = [g[p] for p in PAIRS]
    cmap = LinearSegmentedColormap.from_list("div", ["#ec4647", "#efefef", "#257de0", "#0f4a96"], N=256)
    norm = TwoSlopeNorm(vmin=0.2, vcenter=0.5, vmax=1.0)
    fig, ax = plt.subplots(figsize=(W * 0.62, 1.75))
    im = ax.imshow(m, cmap=cmap, norm=norm, aspect="auto")
    cb = fig.colorbar(im, ax=ax, fraction=0.035, pad=0.02, ticks=[0.2, 0.5, 0.75, 1.0])
    cb.ax.tick_params(labelsize=6.5, length=2)
    cb.outline.set_visible(False)
    cb.set_label("ROC-AUC (0.5 = chance)", fontsize=6.5, color=INK2)
    for i in range(m.shape[0]):
        for j in range(m.shape[1]):
            v = m[i, j]
            ax.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=7.5,
                    color="#ffffff" if v >= 0.8 else INK)
    ax.set_xticks(range(len(PAIRS)), [arrow(p) for p in PAIRS])
    ax.set_yticks(range(len(TABLES)), [TNAME[t] for t in TABLES])
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_xticks(np.arange(-0.5, len(PAIRS)), minor=True)
    ax.set_yticks(np.arange(-0.5, len(TABLES)), minor=True)
    ax.grid(which="minor", color="#ffffff", linewidth=2)
    ax.tick_params(which="minor", length=0)
    ax.set_xlabel("train $\\rightarrow$ test  (C = CIC-IDS2017, S = CSE-CIC-IDS2018, I = IoT-23)", color=INK2)
    fig.tight_layout()
    fig.savefig(HERE / "fig_pairs.pdf")
    plt.close(fig)


def fig_calibration() -> None:
    """E8 at W=5: FPR and recall on the target per pair (large model, mean over seeds) for the source threshold,
    recalibration on 1,000 target benign flows, and retraining with 10,000 target benign flows."""
    methods = [("source", 0, "Source threshold", S2, "o"), ("benign", 1, "Recalibrated (1,000 benign)", S1, "s"),
               ("augment_benign", 1, "Augmented (10,000 benign)", S3, "D")]
    d = pd.read_csv(E8 / "early_w5_calibrate.csv")
    d = d[d.model == "lgbm"].copy()
    d["k"] = d.groupby(["seed", "train", "test", "method"]).cumcount()  # size order (see e8_numbers.py)
    d["pair"] = pair(d)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(W, 2.3), sharey=True)
    for off, (meth, k, label, col, mk) in zip((-0.22, 0.0, 0.22), methods, strict=True):
        q = d[(d.method == meth) & (d.k == k)].groupby("pair")[["fpr", "recall"]].mean().reindex(PAIRS)
        y = np.arange(len(PAIRS)) + off
        a1.scatter(np.maximum(q.fpr, 1e-3), y, s=26, color=col, marker=mk, label=label, zorder=3,
                   edgecolors="#ffffff", linewidths=0.8)
        a2.scatter(q.recall, y, s=26, color=col, marker=mk, zorder=3, edgecolors="#ffffff", linewidths=0.8)
    a1.axvline(0.01, color=INK2, lw=0.8, ls=(0, (3, 3)), zorder=0)
    a1.text(0.0108, -0.75, "1% target", fontsize=6.5, color=INK2, va="bottom")
    a1.set_xscale("log")
    a1.set_xlim(1e-3, 1.2)
    a1.set_xlabel("false-positive rate on target (log)")
    a2.set_xlim(-0.02, 1.02)
    a2.set_xlabel("recall on target")
    a1.set_yticks(range(len(PAIRS)), [arrow(p) for p in PAIRS])
    a1.set_ylim(len(PAIRS) - 0.5, -0.9)
    for ax in (a1, a2):
        ax.grid(axis="x", color=GRID, lw=0.6)
        ax.tick_params(axis="y", length=0)
        ax.spines["left"].set_visible(False)
        for yy in np.arange(0.5, len(PAIRS) - 1):
            ax.axhline(yy, color=GRID, lw=0.6, zorder=0)
    h, lab = a1.get_legend_handles_labels()
    fig.legend(h, lab, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.0))
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    fig.savefig(HERE / "fig_calibration.pdf")
    plt.close(fig)


def _abl(d: pd.DataFrame, model: str) -> pd.Series:
    """Paired change of mean cross ROC-AUC per seed when os_fingerprint is removed."""
    d = d[(d.model == model) & (d.train != d.test)]
    base = d[(d.experiment == "E1_matrix") & (d.features == "all")].groupby("seed").roc_auc.mean()
    drop = d[(d.experiment == "E6_ablation") & (d.features == "-os_fingerprint")].groupby("seed").roc_auc.mean()
    return (drop - base).dropna()


def fig_models() -> None:
    """Change of mean cross-dataset ROC-AUC when os_fingerprint is removed, per model, at W=5 and W=10."""
    rows = [("LightGBM", "lgbm", None), ("Random forest", "rf", "rf"), ("Random forest (kernel)", "rf_kernel",
            "rf_kernel"), ("Extra trees (kernel)", "et_kernel", "et_kernel"), ("Logistic regression", "logreg",
            "logreg"), ("MLP", "mlp", "mlp"), ("FT-Transformer", "ftt", "ftt")]
    fig, ax = plt.subplots(figsize=(W * 0.62, 2.5))
    for off, t, col, mk, lab in [(-0.15, "early_w5", S1, "o", "$W{=}5$"), (0.15, "early_w10", S2, "s", "$W{=}10$")]:
        for i, (_name, model, folder) in enumerate(rows):
            d = pd.read_csv((MAIN / f"{t}.csv") if folder is None else (MODELS / folder / f"{t}.csv"))
            x = _abl(d, model)
            ax.errorbar(x.mean(), i + off, xerr=ci95(x), fmt=mk, color=col, ms=5, elinewidth=1.2, capsize=0,
                        mec="#ffffff", mew=0.8, label=lab if i == 0 else None)
    ax.axvline(0, color=INK2, lw=0.8)
    ax.set_yticks(range(len(rows)), [r[0] for r in rows])
    ax.set_ylim(len(rows) + 0.6, -0.6)  # inverted, with room for the side labels below the last row
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    ax.grid(axis="x", color=GRID, lw=0.6)
    ax.set_xlabel("$\\Delta$ cross-dataset ROC-AUC without os_fingerprint")
    ax.text(0.02, 0.01, "removal hurt\nmean transfer", transform=ax.transAxes, fontsize=6.5, color=INK2,
            ha="left", va="bottom")
    ax.text(0.98, 0.01, "removal improved\nmean transfer", transform=ax.transAxes, fontsize=6.5, color=INK2,
            ha="right", va="bottom")
    ax.legend(loc="lower center", ncol=2, bbox_to_anchor=(0.5, 1.0))
    fig.tight_layout()
    fig.savefig(HERE / "fig_models.pdf")
    plt.close(fig)


REV = HERE.parent.parent / "revision"


def fig_ablation_dirs() -> None:
    """Per-direction effect of removing a feature group (revision analyses.py output)."""
    d = pd.read_csv(REV / "ablation_by_direction.csv")
    panels = [("flows", "size"), ("early_w5", "os_fingerprint"), ("early_w10", "os_fingerprint"),
              ("early_w10", "timing")]
    fig, axes = plt.subplots(1, 4, figsize=(W, 2.1), sharey=True)
    order = PAIRS + ["Mean"]
    for ax, (t, g) in zip(axes, panels, strict=True):
        q = d[(d.table == t) & (d.group == g)].set_index("pair")
        ys = np.arange(len(order))[::-1]
        for y, p in zip(ys, order, strict=True):
            if p == "Mean":
                m, h = q["mean"].mean(), np.nan
                ax.plot(m, y, "D", color=INK, ms=4, zorder=3)
            else:
                m, h = q.loc[p, "mean"], q.loc[p, "ci"]
                ax.errorbar(m, y, xerr=h, fmt="o", color=S1 if m >= 0 else S2, ms=3.5, lw=1, capsize=0)
        ax.axvline(0, color=INK2, lw=0.6)
        ax.set_yticks(ys)
        ax.set_yticklabels([arrow(p) for p in order])
        ax.set_title(f"{TNAME[t]}: $-${g.replace('_', ' ')}")
        ax.grid(axis="x", color=GRID, lw=0.5)
        ax.set_xlabel(r"$\Delta$ ROC-AUC")
    fig.tight_layout()
    fig.savefig(HERE / "fig_ablation_dirs.pdf")
    plt.close(fig)


def fig_burden() -> None:
    """Expected precision as a function of a HYPOTHETICAL attack prevalence at the observed W=5 operating points."""
    b = pd.read_csv(REV / "alert_burden_w5.csv").drop_duplicates("cfg")
    names = {"source_0": "source threshold", "benign_1000": "recalibrated (1,000 benign)",
             "augment_benign_10000": "augmented (10,000 benign)"}
    pi = np.logspace(-4, -1, 200)
    fig, ax = plt.subplots(figsize=(3.3, 2.2))
    for (cfg, r), c in zip(b.set_index("cfg").iterrows(), (S2, S1, S3), strict=True):
        prec = r.TPR * pi / (r.TPR * pi + r.FPR * (1 - pi))
        ax.plot(pi, prec, color=c, lw=1.4, label=f"{names[cfg]} (TPR {r.TPR:.2f}, FPR {r.FPR:.3f})")
    ax.set_xscale("log")
    ax.set_xlabel("hypothetical attack prevalence")
    ax.set_ylabel("expected precision")
    ax.set_ylim(0, 1)
    ax.grid(color=GRID, lw=0.5)
    ax.legend(fontsize=6, loc="upper left")
    fig.tight_layout()
    fig.savefig(HERE / "fig_burden.pdf")
    plt.close(fig)


if __name__ == "__main__":
    fig_pairs()
    fig_calibration()
    fig_models()
    fig_ablation_dirs()
    fig_burden()
    print("figures written to", HERE)
