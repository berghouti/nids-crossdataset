# Kaggle notebooks for the revision (run in this order; each is independent of the others)

The table below lists every new run, what it answers and what it costs. All training runs on Kaggle (CPU is enough;
no GPU run is new: the GPU models are in `kaggle_models_10seeds_cells.md`, whose `models10_results.zip` is still
pending). Every notebook starts with the same **Cell 0**, with two names changed. Each run is resumable: when a
session stops, run the same notebook again with the previous output attached as a dataset and copied back
(Cell 0 does this if `RESUME` names it).

| Notebook | Inputs (Kaggle datasets) | Answers (audit issue) | Time (CPU) | Output zip |
|---|---|---|---|---|
| R0 manifest | `xfixed5`, `xnatural` | split / leakage audit (4) | 10 min | `r0_manifest.zip` |
| R1a scores W5 + flows | `xfixed5` | matched FPR (13), target-benign baselines (14), family transfer (A), seed ensembles (C), capture bootstrap (11) | 5-7 h | `r1a_scores.zip` |
| R1b scores W1 + W10 | `xfixed5` | the same for W1 and W10 | 5-7 h | `r1b_scores.zip` |
| R2 natural ablations | `xnatural` | E10: shortcut ablations on natural populations (6) | 6-9 h | `r2_natural_ablation.zip` |
| R3 augmentation budget | `xfixed5` | budget curve, contamination, kernel-model degradation (15) | 6-8 h | `r3_augment.zip` |
| R4 label variants | `xfixed5` + `xlabelvar` (made on the PC, below) | label correction vs attack composition (7) | 4-6 h | `r4_labelvar.zip` |

Send me the zips. I analyse them with `docs/research/revision/scores_analysis.py` (R1),
`docs/research/revision/analyses.py` (R2-R4 via the CSVs) and update the paper; nothing is reported before that.

## Cell 0 (all notebooks): setup and input checks

Change `DATA` (which attached dataset holds the 12 prepared tables) and `RUN` (output name).

```python
# Cell 0
import os, sys, time, json, shutil, pathlib, subprocess, collections
DATA = "xfixed5"          # "xfixed5" (fixed population) or "xnatural" (naturally eligible populations)
RUN = "r1a_scores"        # output folder / zip name
RESUME = None             # name of an attached dataset holding a previous partial output of this RUN, or None
T0 = time.time(); BUDGET_H = 11.3
src = next(p.parent.parent.parent for p in pathlib.Path("/kaggle/input").rglob("nids/research/xdataset.py")
           if (p.parent.parent.parent / "configs").is_dir())
shutil.copytree(src, "/kaggle/working/src", dirs_exist_ok=True)
os.chdir("/kaggle/working/src"); sys.path.insert(0, "/kaggle/working/src")
DS = ["cic_ids2017", "cse_cic_ids2018", "iot_23"]; TABLES = ["early_w1", "early_w5", "early_w10", "flows"]
want = {f"{ds}_{t}.parquet" for ds in DS for t in TABLES}
found = collections.defaultdict(list)
DATA_DIR = next((d for d in pathlib.Path("/kaggle/input").rglob(DATA) if d.is_dir()), None)
assert DATA_DIR, f"attached dataset '{DATA}' not found under /kaggle/input (check its name)"
for f in DATA_DIR.rglob("*.parquet"):
    if f.name in want: found[f.name].append(f)
assert not {k: v for k, v in found.items() if len(v) > 1}, "duplicate input files"
assert set(found) == want, f"missing: {sorted(want - set(found))}"
for t in TABLES:
    cic = json.loads(found[f"cic_ids2017_{t}.parquet"][0].with_suffix(".json").read_text())["label_totals"]
    cse = json.loads(found[f"cse_cic_ids2018_{t}.parquet"][0].with_suffix(".json").read_text())["label_totals"]
    assert cic.get("web_attack", 0) <= 190, f"{t}: CIC file has the ORIGINAL labels"
    assert cse.get("botnet_c2", 0) > 120_000, f"{t}: CSE file has the OLD (schedule) labels"
IN = pathlib.Path("/kaggle/working/inputs"); IN.mkdir(exist_ok=True)
for k, v in found.items():
    if not (IN / k).exists(): (IN / k).symlink_to(v[0])
OUT = f"/kaggle/working/{RUN}"
if RESUME:  # the attached dataset = the unzipped contents of the previous {RUN}.zip
    shutil.copytree(next(d for d in pathlib.Path("/kaggle/input").rglob(RESUME) if d.is_dir()), OUT,
                    dirs_exist_ok=True)
    print("resumed from", RESUME)
os.makedirs(OUT, exist_ok=True)
def hours(): return (time.time() - T0) / 3600
def sh(args, name):
    print(f"\n=== {name} (t={hours():.2f} h) ===", flush=True)
    p = subprocess.Popen([sys.executable, "-m", *args], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    for line in p.stdout:
        if "valid feature names" not in line: print(line, end="", flush=True)
    ok = p.wait() == 0; print(f"--- {name}: {'OK' if ok else 'FAILED'} (t={hours():.2f} h)", flush=True); return ok
def save(): shutil.make_archive(f"/kaggle/working/{RUN}", "zip", OUT); print("zip saved", flush=True)
def ins(t, inp=IN): return [str(inp / f"{ds}_{t}.parquet") for ds in DS]
SEEDS10 = ["1337", "7", "42", "123", "2026", "11", "21", "31", "99", "2024"]   # = the xfixed5 seeds, same order
SEEDS5 = SEEDS10[:5]                                                          # = the E9 (natural) seeds
print(f"inputs OK ({DATA}): 12 files, CIC corrected, CSE CNS2022; output {OUT}")
```

## R0: split and leakage manifest (`DATA = "xfixed5"`, `RUN = "r0_manifest"`; then again with xnatural)

```python
for t in TABLES:
    sh(["nids.research.xdataset", "manifest", "--inputs", *ins(t), "--out", f"{OUT}/{DATA}_{t}"], f"manifest {t}")
save()
```

## R1a / R1b: per-flow test scores (`DATA = "xfixed5"`, `RUN = "r1a_scores"` / `"r1b_scores"`)

Saves, per target and seed, the test scores of the E1 source models (identical to xfixed5), of the same models
retrained with 10,000 target benign flows, and of two target-benign-only detectors trained on the same 10,000
flows (Isolation Forest, robust z-score). All target-side thresholds come from 8,000 further target benign flows
(common budget: IoT-23 has 18,971 training-period benign flows in the fixed population). R1a: `TBL = ["early_w5",
"flows"]`; R1b: `TBL = ["early_w1", "early_w10"]`.

```python
TBL = ["early_w5", "flows"]     # R1b: ["early_w1", "early_w10"]
for t in TBL:
    for model in ["kernel", "lgbm"]:            # kernel first: fast; both write into the same folder
        if hours() > BUDGET_H - 0.7: print("time budget reached"); break
        sh(["nids.research.xdataset", "scores", "--inputs", *ins(t), "--out", f"{OUT}/{model}/{t}",
            "--table", t, "--models", model, "--seeds", *SEEDS10] + (["--no-baselines"] if model == "lgbm" else []),
           f"scores {t} {model}")
        save()
print(f"done in {hours():.2f} h")
```

(The baselines do not depend on the source model, so they are computed once, in the kernel folder.)

## R2: E10, shortcut ablations on the naturally eligible populations (`DATA = "xnatural"`, `RUN = "r2_natural_ablation"`)

`compare` runs E1, E2 and the ablation of the listed groups with LightGBM; the configuration is identical to the
fixed-population E6 of xfixed5 (same seeds, model, thresholds), so the fixed effects are reused from there.

```python
for t in ["flows", "early_w5", "early_w10", "early_w1"]:
    if hours() > BUDGET_H - 1.2: print(f"time budget reached - skipping {t}"); continue
    sh(["nids.research.xdataset", "compare", "--inputs", *ins(t), "--out", f"{OUT}/{t}", "--table", t,
        "--models", "lgbm", "--seeds", *SEEDS10, "--groups", "os_fingerprint", "size", "timing"], f"E10 {t}")
    save()
```

If the session ends early, rerun with `RESUME` set: `compare` skips finished (model, seed) pairs.

## R3: augmentation budget, contamination and controlled weights (`DATA = "xfixed5"`, `RUN = "r3_augment"`)

```python
for t in ["early_w5", "flows"]:
    for model in ["kernel", "lgbm"]:
        if hours() > BUDGET_H - 0.8: print("time budget reached"); break
        # budget curve: recalibration threshold on 8,000 benign flows, augmentation 100 ... 10,000
        sh(["nids.research.xdataset", "calibrate", "--inputs", *ins(t), "--out", f"{OUT}/budget/{model}/{t}",
            "--table", t, "--models", model, "--seeds", *SEEDS5, "--n-cal", "8000", "--contamination",
            "--n-aug", "100", "250", "500", "1000", "2500", "5000", "10000"], f"budget {t} {model}")
        # contamination of the augmentation sample, and the same 10,000 flows with total weight 1,000
        sh(["nids.research.xdataset", "calibrate", "--inputs", *ins(t), "--out", f"{OUT}/contam/{model}/{t}",
            "--table", t, "--models", model, "--seeds", *SEEDS5, "--n-cal", "8000", "--contamination",
            "--n-aug", "10000", "--aug-contamination", "0.001", "0.005", "0.01", "0.02", "0.05",
            "--aug-weight-total", "1000"], f"contamination {t} {model}")
        save()
```

## R4: label correction vs attack composition

**On the PC first** (PowerShell; about 1 h; needs both CSE folders that already exist: the original extraction with
schedule labels, and the CNS2022-relabelled one):

```powershell
cd D:\nids-crossdataset
git pull
foreach ($v in "drop_attempted","add_new") {
  python -m nids.datasets.cse2018_cns2022 --variant $v --schedule D:\cse2018\features\cse_cic_ids2018 `
    --features D:\cse2018\features_cns2022\cse_cic_ids2018 --out "D:\cse_var_$v\cse_cic_ids2018"
  foreach ($t in "early_w1","early_w5","early_w10","flows") {
    python -m nids.research.xdataset prepare --features "D:\cse_var_$v" --dataset cse_cic_ids2018 --table $t `
      --population early_w1,early_w5,early_w10,flows --out "D:\xlabelvar\$v\cse_cic_ids2018_$t.parquet"
  }
}
```

(Use the same `--features` folders that you gave to the xfixed5 prepare; adjust the two paths if yours differ.)
Upload `D:\xlabelvar` as the Kaggle dataset `xlabelvar`. Then (`DATA = "xfixed5"`, `RUN = "r4_labelvar"`):

```python
LV = next((d for d in pathlib.Path("/kaggle/input").rglob("xlabelvar") if d.is_dir()), None)
assert LV, "attached dataset 'xlabelvar' not found under /kaggle/input (check its name)"
for v in ["drop_attempted", "add_new"]:
    VIN = pathlib.Path(f"/kaggle/working/inputs_{v}"); VIN.mkdir(exist_ok=True)
    for t in TABLES:
        for ds in DS:
            name = f"{ds}_{t}.parquet"
            if ds == "cse_cic_ids2018":
                hits = list(LV.rglob(f"{v}/{name}"))
                assert len(hits) == 1, f"{v}/{name}: found {len(hits)} files in xlabelvar"
                srcf = hits[0]
            else:
                srcf = IN / name
            if not (VIN / name).exists(): (VIN / name).symlink_to(srcf)
    print(v, "inputs OK")
    for t in ["early_w5", "early_w10", "flows", "early_w1"]:
        if hours() > BUDGET_H - 0.8: print("time budget reached"); break
        sh(["nids.research.xdataset", "compare", "--inputs", *ins(t, VIN), "--out", f"{OUT}/{v}/{t}", "--table", t,
            "--models", "lgbm", "--seeds", *SEEDS5, "--groups", "os_fingerprint", "size"], f"{v} {t}")
        save()
```

Policies compared (CSE only; CIC corrected and IoT-23 unchanged): A = schedule labels (xfixed3 run, existing),
B = `drop_attempted`, C = `add_new`, D = CNS2022 (xfixed5, existing). A to B isolates the removal of attempted
attacks, A to C the addition of newly identified attacks, and B + C against D shows whether the two parts add up.

## R5: fill the last 10-seed gaps (`DATA = "xfixed5"`, `RUN = "r5_gaps"`; Accelerator GPU)

Extra trees (kernel) on all four tables and the FT-Transformer at W=1 still have only seeds 1337, 7, 42. This adds
the other seven seeds so every row of Table models has ten. Extra trees is fast on CPU (foreground); the
FT-Transformer needs the GPU (background process). About 2.5-3.5 h.

```python
SEEDS7 = SEEDS10[3:]   # 123, 2026, 11, 21, 31, 99, 2024 (the first three are already archived)
gpu_script = f"""
import subprocess, sys
r = subprocess.run([sys.executable, "-m", "nids.research.xdataset", "compare", "--inputs", *{ins("early_w1")!r},
                    "--out", "{OUT}/ftt/early_w1", "--table", "early_w1", "--models", "ftt", "--seeds", *{SEEDS7!r}])
print("GPU DONE", r.returncode, flush=True)
"""
pathlib.Path("/kaggle/working/gpu_stage.py").write_text(gpu_script)
gpu_log = open("/kaggle/working/gpu.log", "w")
gpu = subprocess.Popen([sys.executable, "/kaggle/working/gpu_stage.py"], stdout=gpu_log, stderr=subprocess.STDOUT,
                       cwd="/kaggle/working/src")
for t in ["early_w5", "early_w10", "flows", "early_w1"]:
    sh(["nids.research.xdataset", "compare", "--inputs", *ins(t), "--out", f"{OUT}/et_kernel/{t}", "--table", t,
        "--models", "et_kernel", "--seeds", *SEEDS7], f"et_kernel {t}")
    save()
while gpu.poll() is None and hours() < BUDGET_H - 0.3:
    time.sleep(60)
if gpu.poll() is None: gpu.terminate(); print("GPU stage stopped at the time budget")
gpu_log.close(); shutil.copy("/kaggle/working/gpu.log", f"{OUT}/gpu.log")
print(open("/kaggle/working/gpu.log").read()[-3000:])
save(); print(f"done in {hours():.2f} h")
```
