"""E11 follow-up (revision checklist): uncertainty and attack-mix sensitivity of the change in matched-FPR recall
between the original split (per capture and label) and the chronological split (per capture across labels).

No model is refitted. Inputs are the per-flow score files of two Kaggle runs with the SAME five seeds and the same
augmented LightGBM (large) configuration:
  * original split: R6a (the E13 paired-bootstrap run, `scores_<target>.parquet`, columns `lgbm|<source>|<seed>|aug`)
  * chronological split: R6b (`xdataset scores --chrono`, same columns)
The score files are Kaggle outputs (55-81 MB per representation) and are not archived in the repository; the
printed output and the CSVs written next to this script are. Run from the repo root:

    python docs/research/revision/e11_recall_change.py <r6a>/lgbm <r6b>/chrono \
        > docs/research/revision/e11_recall_change.txt

Outputs
  [1] Recall at a matched 1% test FPR (linear interpolation on the test ROC curve, as in E12/S8), mean over the two
      sources, per split; paired change per seed (5 seeds) with a 95% t-interval.
  [2] Capture-unit bootstrap of the change: units are capture days (capture files without a date), restricted to
      units present in both splits' test sets; each draw resamples these units with replacement and applies the SAME
      draw to both splits, all seeds and both sources, and recomputes the interpolated ROC point per draw. Draws in
      which either split lacks a class are discarded and counted. 1,000 draws, percentile limits.
  [3] Family recall at each split's own 1% test-FPR threshold (alert if score > the 99th-percentile benign score),
      for families with >= 20 test flows in both splits, and recall reweighted to one declared mix: the original
      split's shares of these shared families. Omitted families are listed with their supports.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

TARGETS = {"C": "cic_ids2017", "S": "cse_cic_ids2018", "I": "iot_23"}
TABLES = ["early_w5", "flows"]
SEEDS = ["1337", "7", "42", "123", "2026"]
FPR = 0.01
N_BOOT = 1000


def capture_groups(names: np.ndarray) -> np.ndarray:
    """Same unit as docs/research/revision/scores_analysis.py: capture day if the name holds a date, else the file."""
    date = re.compile(r"(\d{4}-\d{2}-\d{2}|\d{2}-\d{2}-\d{4})")
    wday = re.compile(r"((?:Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day)", re.I)
    uniq, inv = np.unique(names.astype(str), return_inverse=True)
    keys = np.array([(m.group(1) if (m := date.search(u) or wday.search(u)) else u) for u in uniq])
    return keys[inv]


class WeightedRecallAt:
    """Recall at a given FPR, linearly interpolated on the (weighted) ROC curve; rows sorted once, tied scores form
    one ROC step (as sklearn's roc_curve). O(n) per call with integer row weights."""

    def __init__(self, y: np.ndarray, s: np.ndarray) -> None:
        order = np.argsort(-s, kind="mergesort")
        self.order = order
        self.y = y[order]
        _, first = np.unique(-s[order], return_index=True)
        self.grp = np.zeros(len(s), dtype=np.int64)
        self.grp[first[1:]] = 1
        self.grp = np.cumsum(self.grp)

    def __call__(self, w: np.ndarray, f: float = FPR) -> float:
        w = w[self.order]
        tp = np.cumsum(np.bincount(self.grp, weights=w * self.y))
        fp = np.cumsum(np.bincount(self.grp, weights=w * ~self.y))
        if tp[-1] <= 0 or fp[-1] <= 0:
            return float("nan")
        tpr = np.concatenate([[0.0], tp / tp[-1]])
        fpr = np.concatenate([[0.0], fp / fp[-1]])
        return float(np.interp(f, fpr, tpr))


def cols_of(d: pd.DataFrame, tgt: str) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for sd in SEEDS:
        out[sd] = [c for c in d.columns if c.count("|") == 3 and c.endswith(f"|{sd}|aug") and f"|{tgt}|" not in c]
    return out


def main(orig_root: Path, chrono_root: Path) -> None:
    pd.set_option("display.width", 220)
    here = Path(__file__).parent
    rows, boot_rows, fam_rows, mix_rows = [], [], [], []
    for table in TABLES:
        for t, ds in TARGETS.items():
            split = {"original": pd.read_parquet(orig_root / table / f"scores_{ds}.parquet"),
                     "chrono": pd.read_parquet(chrono_root / table / f"scores_{ds}.parquet")}
            per_seed: dict[str, dict[str, float]] = {k: {} for k in split}
            for k, d in split.items():
                y = d["attack"].to_numpy(bool)
                one = np.ones(len(y))
                for sd, cs in cols_of(d, ds).items():
                    per_seed[k][sd] = float(np.mean([WeightedRecallAt(y, d[c].to_numpy(np.float64))(one) for c in cs]))
            a = pd.Series(per_seed["original"])
            b = pd.Series(per_seed["chrono"])
            diff = (b - a).loc[SEEDS]
            h = stats.t.ppf(0.975, len(diff) - 1) * diff.std(ddof=1) / np.sqrt(len(diff))
            rows.append({"table": table, "target": t, "recall_original": a.mean(), "recall_chrono": b.mean(),
                         "change": diff.mean(), "seed_lo": diff.mean() - h, "seed_hi": diff.mean() + h,
                         "seeds_neg": f"{int((diff < 0).sum())}/{len(diff)}",
                         "n_test_original": len(split["original"]), "n_test_chrono": len(split["chrono"])})

            # [2] joint capture-unit bootstrap over the units present in both test sets
            g = {k: capture_groups(d["capture_file"].to_numpy()) for k, d in split.items()}
            common = np.array(sorted(set(g["original"]) & set(g["chrono"])))
            rng = np.random.default_rng(0)
            prep = {}
            for k, d in split.items():
                keep = np.isin(g[k], common)
                dk = d[keep]
                gi = np.searchsorted(common, g[k][keep])
                y = dk["attack"].to_numpy(bool)
                fns = [WeightedRecallAt(y, dk[c].to_numpy(np.float64)) for cs in cols_of(dk, ds).values() for c in cs]
                prep[k] = (gi, y, fns, int((~keep).sum()))
            vals, discarded = [], 0
            for _ in range(N_BOOT):
                cnt = np.bincount(rng.choice(len(common), len(common), replace=True), minlength=len(common))
                r = {}
                ok = True
                for k, (gi, y, fns, _) in prep.items():
                    w = cnt[gi].astype(float)
                    if not (0 < (w * y).sum() < w.sum()):
                        ok = False
                        break
                    r[k] = np.mean([fn(w) for fn in fns])
                if not ok:
                    discarded += 1
                    continue
                vals.append(r["chrono"] - r["original"])
            lo, hi = np.percentile(vals, [2.5, 97.5]) if len(vals) >= N_BOOT // 2 else (np.nan, np.nan)
            boot_rows.append({"table": table, "target": t, "units_common": len(common),
                              "rows_outside_common_original": prep["original"][3],
                              "rows_outside_common_chrono": prep["chrono"][3], "valid_draws": len(vals),
                              "discarded_one_class": discarded, "boot_lo": float(lo), "boot_hi": float(hi)})

            # [3] family recall at each split's own 1% test-FPR threshold, and a common declared mix
            fam = {}
            for k, d in split.items():
                ben = ~d["attack"].to_numpy(bool)
                lab = d["label"].astype(str).to_numpy()
                rec: dict[str, list[float]] = {}
                for cs in cols_of(d, ds).values():
                    for c in cs:
                        s = d[c].to_numpy(np.float64)
                        thr = np.quantile(s[ben], 1 - FPR)
                        for f in np.unique(lab[~ben]):
                            m = lab == f
                            rec.setdefault(f, []).append(float((s[m] > thr).mean()))
                sup = pd.Series(lab[~ben]).value_counts()
                fam[k] = pd.DataFrame({"support": sup, "recall": {f: np.mean(v) for f, v in rec.items()}})
            allf = sorted(set(fam["original"].index) | set(fam["chrono"].index))
            shared = [f for f in allf if fam["original"].support.get(f, 0) >= 20 and fam["chrono"].support.get(f, 0) >= 20]
            for f in allf:
                fam_rows.append({"table": table, "target": t, "family": f,
                                 "support_original": int(fam["original"].support.get(f, 0)),
                                 "support_chrono": int(fam["chrono"].support.get(f, 0)),
                                 "recall_original": fam["original"].recall.get(f, np.nan),
                                 "recall_chrono": fam["chrono"].recall.get(f, np.nan), "shared": f in shared})
            wmix = fam["original"].support[shared] / fam["original"].support[shared].sum()
            mix_rows.append({"table": table, "target": t, "shared_families": " ".join(shared),
                             "omitted": " ".join(f"{f}({int(fam['original'].support.get(f, 0))}/"
                                                 f"{int(fam['chrono'].support.get(f, 0))})"
                                                 for f in allf if f not in shared),
                             "recall_original_mix": float((wmix * fam["original"].recall[shared]).sum()),
                             "recall_chrono_mix": float((wmix * fam["chrono"].recall[shared]).sum())})
    r = pd.DataFrame(rows)
    bt = pd.DataFrame(boot_rows)
    fr = pd.DataFrame(fam_rows)
    mx = pd.DataFrame(mix_rows)
    print("[1] augmented LightGBM (large), recall at a matched 1% test FPR (interpolated), mean over the two sources;"
          " change = chrono - original, paired by seed (5 seeds, 95% t-interval)\n")
    print(r.round(4).to_string(index=False))
    print(f"\n[2] joint capture-unit bootstrap of the change ({N_BOOT} draws, percentile 95%; same draw for both"
          " splits, all seeds and both sources)\n")
    print(bt.round(4).to_string(index=False))
    print("\n[3] family recall at each split's own 1% test-FPR threshold (mean over sources and seeds)\n")
    print(fr.round(4).to_string(index=False))
    print("\n    recall reweighted to one declared mix (original-split shares of the families with >= 20 test flows in"
          " both splits); omitted families as name(original/chrono support)\n")
    print(mx.round(4).to_string(index=False))
    r.merge(bt, on=["table", "target"]).merge(mx, on=["table", "target"]).to_csv(here / "e11_recall_change.csv",
                                                                               index=False)
    fr.to_csv(here / "e11_family_recall.csv", index=False)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
