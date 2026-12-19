"""Offline analysis of a `xdataset scores` run (one folder per table with scores_{target}.parquet, thresholds.json).

    .venv/bin/python docs/research/revision/scores_analysis.py <scores_root> > <scores_root>/scores_analysis.txt

<scores_root> holds one sub-folder per table (early_w1, early_w5, early_w10, flows). Computes, per table:
  [13] recall at fixed FPR 0.1/0.5/1/2% (retrospective, ranking description only), standardised partial AUC
       (max FPR 1%), and the operational points (source threshold; threshold from target calibration flows) with
       achieved FPR and recall;
  [14] target-benign-only baselines (Isolation Forest, robust z) against source / augmented models, equal budget;
  [A]  family-restricted ROC-AUC (each shared family vs all benign flows of the target);
  [C]  seed ensembles (mean score of predefined seed subsets: first 1, 3, 5, 10 seeds of the run order);
  [11] capture-level bootstrap of ROC-AUC (resampling capture files of the target with replacement, 1000 draws).
No threshold or model is chosen on target test labels; fixed-FPR recall uses test labels and is descriptive only."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score, roc_curve

S = {"cic_ids2017": "C", "cse_cic_ids2018": "S", "iot_23": "I"}
FAMS = ["dos", "ddos", "bruteforce", "portscan", "botnet_c2", "web_attack"]
FPRS = [0.001, 0.005, 0.01, 0.02]
pd.set_option("display.width", 220)
pd.set_option("display.max_columns", 40)


def recall_at(y: np.ndarray, s: np.ndarray, f: float) -> float:
    fpr, tpr, _ = roc_curve(y, s)
    return float(np.interp(f, fpr, tpr))


def operating(y: np.ndarray, s: np.ndarray, thr: float) -> tuple[float, float]:
    p = s >= thr
    return float(p[y].mean()), float(p[~y].mean())


def boot_auc(y: np.ndarray, s: np.ndarray, groups: np.ndarray, n: int = 1000, seed: int = 0) -> tuple[float, float, int]:
    """Percentile 95% interval of ROC-AUC over capture-level bootstrap draws; draws with one class are skipped and
    counted. Returns (lo, hi, number of capture groups)."""
    rng = np.random.default_rng(seed)
    ug = np.unique(groups)
    idx = {g: np.flatnonzero(groups == g) for g in ug}
    vals = []
    for _ in range(n):
        take = np.concatenate([idx[g] for g in rng.choice(ug, len(ug), replace=True)])
        yy = y[take]
        if 0 < yy.sum() < len(yy):
            vals.append(roc_auc_score(yy, s[take]))
    if len(vals) < n * 0.5:
        return float("nan"), float("nan"), len(ug)
    return float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5)), len(ug)


def analyse(folder: Path) -> None:
    thr = json.loads((folder / "thresholds.json").read_text())
    rows, fam_rows, ens_rows, boot_rows = [], [], [], []
    for f in sorted(folder.glob("scores_*.parquet")):
        tgt = f.stem.removeprefix("scores_")
        d = pd.read_parquet(f)
        y = d["attack"].to_numpy(bool)
        lab = d["label"].to_numpy()
        cols = [c for c in d.columns if c.count("|") == 3]
        for c in cols:
            model, src, seed, var = c.split("|")
            s = d[c].to_numpy(np.float64)
            t = thr[f"{tgt}::{c}"]
            r = {"target": S.get(tgt, tgt), "source": S.get(src, src), "model": model, "variant": var, "seed": seed,
                 "roc_auc": roc_auc_score(y, s), "pauc_1pct": roc_auc_score(y, s, max_fpr=0.01),
                 **{f"recall@{x:g}": recall_at(y, s, x) for x in FPRS}}
            if np.isfinite(t.get("src", np.nan)):
                r["rec_srcthr"], r["fpr_srcthr"] = operating(y, s, t["src"])
            r["rec_calthr"], r["fpr_calthr"] = operating(y, s, t["cal"])
            rows.append(r)
            for fam in FAMS:
                m = lab == fam
                if m.sum() >= 50:
                    sel = m | ~y
                    fam_rows.append({**{k: r[k] for k in ("target", "source", "model", "variant", "seed")},
                                     "family": fam, "n_family": int(m.sum()), "auc": roc_auc_score(y[sel], s[sel])})
        # seed ensembles: predefined subsets in run order, per (model, source, variant)
        keyed: dict[tuple[str, str, str], list[str]] = {}
        for c in cols:
            model, src, seed, var = c.split("|")
            keyed.setdefault((model, src, var), []).append(c)
        for (model, src, var), cs in keyed.items():
            for k in (1, 3, 5, 10):
                if len(cs) < k:
                    continue
                subsets = [cs[i:i + k] for i in range(0, len(cs) - k + 1, k)] if k < len(cs) else [cs]
                aucs = [roc_auc_score(y, d[ss].mean(axis=1)) for ss in subsets]
                ens_rows.append({"target": S.get(tgt, tgt), "source": S.get(src, src), "model": model, "variant": var,
                                 "members": k, "n_subsets": len(subsets), "auc_mean": np.mean(aucs),
                                 "auc_min": np.min(aucs), "auc_max": np.max(aucs)})
            first = cs[0]
            lo, hi, g = boot_auc(y, d[first].to_numpy(np.float64), d["capture_file"].to_numpy())
            boot_rows.append({"target": S.get(tgt, tgt), "source": S.get(src, src), "model": model, "variant": var,
                              "column": first, "auc": roc_auc_score(y, d[first]), "boot_lo": lo, "boot_hi": hi,
                              "capture_groups": g})
    res = pd.DataFrame(rows)
    print(f"\n### {folder.name}: n columns {len(res)}")
    agg = res.groupby(["model", "variant"]).mean(numeric_only=True)
    print("\n[13]/[14] mean over directions and seeds (baselines: over targets and seeds)\n" + agg.round(4).to_string())
    print("\nper direction (mean over seeds)\n" + res.groupby(["target", "source", "model", "variant"]).mean(
        numeric_only=True)[["roc_auc", "pauc_1pct", "recall@0.001", "recall@0.01", "rec_calthr", "fpr_calthr"]]
        .round(4).to_string())
    print("\nmax achieved FPR at the calibration threshold over (direction, seed): "
          + res.groupby(["model", "variant"]).fpr_calthr.max().round(4).to_string())
    if fam_rows:
        fr = pd.DataFrame(fam_rows)
        print("\n[A] family-restricted ROC-AUC (family vs all benign), mean over seeds\n" + fr.groupby(
            ["model", "variant", "source", "target", "family"]).agg(n=("n_family", "first"), auc=("auc", "mean"))
            .unstack("family").round(3).to_string())
    er = pd.DataFrame(ens_rows)
    print("\n[C] seed ensembles (mean of score columns; subsets in run order, no selection on test)\n" + er.round(4)
          .to_string(index=False))
    br = pd.DataFrame(boot_rows)
    print("\n[11] capture-level bootstrap of ROC-AUC (first seed; percentile 95%)\n" + br.round(4).to_string(index=False))
    for name, x in (("rows", res), ("families", pd.DataFrame(fam_rows)), ("ensembles", er), ("bootstrap", br)):
        x.to_csv(folder / f"analysis_{name}.csv", index=False)


if __name__ == "__main__":
    root = Path(sys.argv[1])
    for sub in sorted(p for p in root.iterdir() if p.is_dir() and (p / "thresholds.json").exists()):
        analyse(sub)
