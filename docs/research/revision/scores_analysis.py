"""Offline analysis of a `xdataset scores` run (one folder per table with scores_{target}.parquet, thresholds.json).

    .venv/bin/python docs/research/revision/scores_analysis.py <scores_root> > <scores_root>/scores_analysis.txt

<scores_root> holds one sub-folder per table (early_w1, early_w5, early_w10, flows). Computes, per table:
  [13] recall at fixed FPR 0.1/0.5/1/2% (retrospective, ranking description only), standardised partial AUC
       (max FPR 1%), and the operational points (source threshold; threshold from target calibration flows) with
       achieved FPR and recall;
  [14] target-benign-only baselines (Isolation Forest, robust z) against source / augmented models, equal budget;
  [A]  family-restricted ROC-AUC (each shared family vs all benign flows of the target);
  [C]  seed ensembles (mean score of predefined seed subsets: first 1, 3, 5, 10 seeds of the run order);
  [11] capture-level bootstrap of ROC-AUC (resampling capture files of the target with replacement, 1000 draws);
  [P]  paired capture-level bootstrap (revision E13) of ROC-AUC differences on identical test flows: augmented vs
       source, and source without a feature group vs source (columns ``src-{group}``, if saved), averaged over
       seeds within each draw; captures are grouped by capture DAY where the file name carries a date (CSE per-host
       files of one day are not independent), otherwise by capture file.
No threshold or model is chosen on target test labels; fixed-FPR recall uses test labels and is descriptive only."""
import json
import re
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


def capture_groups(names: np.ndarray) -> np.ndarray:
    """Bootstrap unit per flow: the capture day if the capture name contains a date, else the capture file."""
    date = re.compile(r"(\d{4}-\d{2}-\d{2}|\d{2}-\d{2}-\d{4})")
    wday = re.compile(r"((?:Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day)", re.I)  # CIC-IDS2017: one week
    uniq, inv = np.unique(names.astype(str), return_inverse=True)
    keys = np.array([(m.group(1) if (m := date.search(u) or wday.search(u)) else u) for u in uniq])
    return keys[inv]


class WeightedAUC:
    """ROC-AUC of one score column under integer row weights (bootstrap multiplicities), O(n) per draw: rows are
    sorted once; ties count one half."""

    def __init__(self, y: np.ndarray, s: np.ndarray) -> None:
        order = np.argsort(s, kind="mergesort")
        self.y = y[order]
        self.order = order
        _, self.tie = np.unique(s[order], return_inverse=True)

    def __call__(self, w: np.ndarray) -> float:
        w = w[self.order]
        wp, wn = w * self.y, w * ~self.y
        neg_t = np.bincount(self.tie, weights=wn)
        pos_t = np.bincount(self.tie, weights=wp)
        below = np.cumsum(neg_t) - neg_t
        num = float((pos_t * (below + 0.5 * neg_t)).sum())
        den = float(wp.sum() * wn.sum())
        return num / den if den > 0 else float("nan")


def paired_bootstrap(d: pd.DataFrame, tgt: str, n: int = 1000, seed: int = 0) -> list[dict[str, object]]:
    y = d["attack"].to_numpy(bool)
    grp = capture_groups(d["capture_file"].to_numpy())
    ug, gi = np.unique(grp, return_inverse=True)
    cols = [c for c in d.columns if c.count("|") == 3]
    by: dict[tuple[str, str, str], dict[str, str]] = {}
    for c in cols:
        model, src, sd, var = c.split("|")
        by.setdefault((model, src, var), {})[sd] = c
    rng = np.random.default_rng(seed)
    draws = [np.bincount(rng.choice(len(ug), len(ug), replace=True), minlength=len(ug))[gi].astype(float)
             for _ in range(n)]
    rows: list[dict[str, object]] = []
    for (model, src, var), seeds in by.items():
        if var == "src" or model in ("iforest", "robustz"):
            continue
        base = by.get((model, src, "src"))
        if not base:
            continue
        common = sorted(set(seeds) & set(base))
        a = [WeightedAUC(y, d[seeds[k]].to_numpy(np.float64)) for k in common]
        b = [WeightedAUC(y, d[base[k]].to_numpy(np.float64)) for k in common]
        one = np.ones(len(y))
        point = float(np.mean([fa(one) - fb(one) for fa, fb in zip(a, b, strict=True)]))
        vals = []
        for w in draws:
            yy = w * y
            if 0 < yy.sum() < w.sum():
                vals.append(np.mean([fa(w) - fb(w) for fa, fb in zip(a, b, strict=True)]))
        lo, hi = (np.percentile(vals, [2.5, 97.5]) if len(vals) >= n // 2 else (np.nan, np.nan))
        rows.append({"target": S.get(tgt, tgt), "source": S.get(src, src), "model": model,
                     "contrast": f"{var} - src", "n_seeds": len(common), "diff": point, "boot_lo": float(lo),
                     "boot_hi": float(hi), "boot_units": len(ug), "valid_draws": len(vals)})
    return rows


def analyse(folder: Path) -> None:
    thr = json.loads((folder / "thresholds.json").read_text())
    rows, fam_rows, ens_rows, boot_rows, pair_rows = [], [], [], [], []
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
        pair_rows += paired_bootstrap(d, tgt)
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
    pr = pd.DataFrame(pair_rows)
    if len(pr):
        print("\n[P] paired capture-level bootstrap of ROC-AUC differences (mean over seeds; percentile 95%)\n"
              + pr.round(4).to_string(index=False))
    for name, x in (("rows", res), ("families", pd.DataFrame(fam_rows)), ("ensembles", er), ("bootstrap", br),
                    ("paired_bootstrap", pr)):
        x.to_csv(folder / f"analysis_{name}.csv", index=False)


def paired_tables(root: Path, ta: str = "early_w5", tb: str = "flows", n: int = 1000, seed: int = 0) -> pd.DataFrame:
    """[P2] representation contrast on identical test flows (fixed population): ROC-AUC(ta) - ROC-AUC(tb) of the same
    variant, source and seed, rows aligned on (capture_file, first_ts_us, label); paired capture-day bootstrap."""
    out = []
    key = ["capture_file", "first_ts_us", "label"]
    for fa in sorted((root / ta).glob("scores_*.parquet")):
        fb = root / tb / fa.name
        if not fb.exists():
            continue
        tgt = fa.stem.removeprefix("scores_")
        a, b = pd.read_parquet(fa), pd.read_parquet(fb)
        a, b = a.drop_duplicates(key, keep=False), b.drop_duplicates(key, keep=False)
        m = a.merge(b, on=key, suffixes=("@a", "@b"))
        y = m["attack@a"].to_numpy(bool)
        grp = capture_groups(m["capture_file"].to_numpy())
        ug, gi = np.unique(grp, return_inverse=True)
        rng = np.random.default_rng(seed)
        draws = [np.bincount(rng.choice(len(ug), len(ug), replace=True), minlength=len(ug))[gi].astype(float)
                 for _ in range(n)]
        cols = [c[:-2] for c in m.columns if c.endswith("@a") and c.count("|") == 3]
        by: dict[tuple[str, str, str], list[str]] = {}
        for c in cols:
            if c + "@b" in m.columns:
                model, src, sd, var = c.split("|")
                if var in ("src", "aug"):
                    by.setdefault((model, src, var), []).append(c)
        for (model, src, var), cs in by.items():
            fa_ = [WeightedAUC(y, m[c + "@a"].to_numpy(np.float64)) for c in cs]
            fb_ = [WeightedAUC(y, m[c + "@b"].to_numpy(np.float64)) for c in cs]
            one = np.ones(len(y))
            point = float(np.mean([x(one) - z(one) for x, z in zip(fa_, fb_, strict=True)]))
            vals = [np.mean([x(w) - z(w) for x, z in zip(fa_, fb_, strict=True)]) for w in draws
                    if 0 < (w * y).sum() < w.sum()]
            lo, hi = np.percentile(vals, [2.5, 97.5])
            out.append({"target": S.get(tgt, tgt), "source": S.get(src, src), "model": model, "variant": var,
                        "contrast": f"{ta} - {tb}", "rows_aligned": len(m), "rows_a": len(a), "rows_b": len(b),
                        "n_seeds": len(cs), "diff": point, "boot_lo": float(lo), "boot_hi": float(hi),
                        "boot_units": len(ug)})
    res = pd.DataFrame(out)
    if len(res):
        print(f"\n[P2] paired representation contrast {ta} - {tb} (capture-day bootstrap)\n"
              + res.round(4).to_string(index=False))
        res.to_csv(root / f"analysis_paired_{ta}_vs_{tb}.csv", index=False)
    return res


if __name__ == "__main__":
    root = Path(sys.argv[1])
    for sub in sorted(p for p in root.iterdir() if p.is_dir() and (p / "thresholds.json").exists()):
        analyse(sub)
    if (root / "early_w5").is_dir() and (root / "flows").is_dir():
        paired_tables(root, "early_w5", "flows")
    if (root / "early_w5").is_dir() and (root / "early_w10").is_dir():
        paired_tables(root, "early_w5", "early_w10")
