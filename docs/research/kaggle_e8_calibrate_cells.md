# Kaggle: E8 target-side calibration (threshold recalibration + benign augmentation)

New notebook. Attach the SAME `xfixed5` dataset and the LATEST code ZIP (it must contain the `calibrate` command:
`python -m nids.research.xdataset calibrate --help`). Accelerator: none (CPU). "Save & Run All (Commit)".
Download `e8_results.zip` from the Output tab of the saved version.

What it measures, for every source -> target pair, model (large, kernel) and seed (no target attack labels used):

| method | what the operator needs from the new network |
|---|---|
| `source` | nothing: threshold at 1% FPR on the source dataset (= the paper's E1) |
| `benign`, n = 100 / 1,000 / 10,000 | a clean benign capture of n flows; threshold at 1% FPR on it |
| `contaminated`, 1% / 5% | the same capture (10,000 flows) with hidden attacks in it |
| `augment_source` / `augment_benign`, n = 1,000 / 10,000 | n benign flows added to the training data (retrain), threshold on source / on 10,000 more benign target flows |

All target flows used come from the target's TRAINING period; evaluation is on its later test period.
A time guard (11 h) skips tables that no longer fit; the zip is saved after every table, so it always holds what
finished. W5 and full flows run first. Expected time: roughly 4-8 h.

```python
# Cell 1: setup + input checks (refuses duplicates, old CIC labels, old CSE labels)
import os, sys, time, json, shutil, pathlib, subprocess, collections
T0 = time.time(); BUDGET_H = 11.0
src = next(p.parent.parent.parent for p in pathlib.Path("/kaggle/input").rglob("nids/research/xdataset.py")
           if (p.parent.parent.parent / "configs").is_dir())
shutil.copytree(src, "/kaggle/working/src", dirs_exist_ok=True)
os.chdir("/kaggle/working/src"); sys.path.insert(0, "/kaggle/working/src")
DS = ["cic_ids2017", "cse_cic_ids2018", "iot_23"]; TABLES = ["early_w1", "early_w5", "early_w10", "flows"]
want = {f"{ds}_{t}.parquet" for ds in DS for t in TABLES}
found = collections.defaultdict(list)
for f in pathlib.Path("/kaggle/input").rglob("*.parquet"):
    if f.name in want: found[f.name].append(f)
dups = {k: v for k, v in found.items() if len(v) > 1}
assert not dups, f"same file in several attached datasets - detach the old ones: {dups}"
assert set(found) == want, f"missing: {sorted(want - set(found))}"
for t in TABLES:
    cic = json.loads(found[f"cic_ids2017_{t}.parquet"][0].with_suffix(".json").read_text())["label_totals"]
    cse = json.loads(found[f"cse_cic_ids2018_{t}.parquet"][0].with_suffix(".json").read_text())["label_totals"]
    print(t, "CIC:", cic, "\n   CSE:", cse)
    assert cic.get("web_attack", 0) <= 190, f"{t}: CIC file has the ORIGINAL labels"
    assert cse.get("botnet_c2", 0) > 120_000, f"{t}: CSE file has the OLD (schedule) labels, not CNS2022"
IN = pathlib.Path("/kaggle/working/inputs"); IN.mkdir(exist_ok=True)
for k, v in found.items():
    if not (IN / k).exists(): (IN / k).symlink_to(v[0])
OUT = "/kaggle/working/e8_calibrate"
def hours(): return (time.time() - T0) / 3600
def sh(args, name):
    print(f"\n=== {name} (t={hours():.2f} h) ===", flush=True)
    p = subprocess.Popen([sys.executable, "-m", *args], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    for line in p.stdout:
        if "valid feature names" not in line: print(line, end="", flush=True)
    ok = p.wait() == 0; print(f"--- {name}: {'OK' if ok else 'FAILED'} (t={hours():.2f} h)", flush=True); return ok
def save(): shutil.make_archive("/kaggle/working/e8_results", "zip", OUT); print("zip saved", flush=True)
def ins(t): return [str(IN / f"{ds}_{t}.parquet") for ds in DS]
print("inputs OK: 12 files, CIC corrected, CSE CNS2022")
```

```python
# Cell 2: E8 for all tables (W5 and flows first), 10 seeds, lgbm + kernel
SEEDS = ["1337", "7", "42", "123", "2026", "11", "21", "31", "99", "2024"]
for t in ["early_w5", "flows", "early_w10", "early_w1"]:
    if hours() > BUDGET_H - 0.5:
        print(f"time budget reached - skipping {t}"); continue
    sh(["nids.research.xdataset", "calibrate", "--inputs", *ins(t), "--out", f"{OUT}/{t}", "--table", t,
        "--seeds", *SEEDS], f"E8 {t}")
    save()
```

```python
# Cell 3: quick look (the full analysis is done offline from the zip)
import pandas as pd
for t in ["early_w5", "flows", "early_w10", "early_w1"]:
    f = pathlib.Path(f"{OUT}/{t}/calibrate.csv")
    if not f.exists(): continue
    d = pd.read_csv(f)
    g = d.groupby(["model", "method", "n", "contamination"])[["roc_auc", "recall", "fpr"]].mean().round(3)
    print(f"\n===== {t} (mean over 6 pairs and {d.seed.nunique()} seeds)\n{g.to_string()}")
print(f"ALL DONE in {hours():.2f} h -> download e8_results.zip from the Output tab")
```
