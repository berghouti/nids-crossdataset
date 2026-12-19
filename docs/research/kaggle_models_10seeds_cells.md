# Kaggle: model families, 7 MORE seeds (10 in total) - runs in parallel with the E8 notebook

Same as the first model comparison, with seeds 123, 2026, 11, 21, 31, 99, 2024 (the first run had 1337, 7, 42), so
the merged results have 10 seeds like the LightGBM rows. Extra-trees is dropped (it does not transfer at all).
Timing from the first run: MLP ~2.5 min and FT-Transformer ~19 min per seed and table, so the FT-Transformer runs on
W5 and W10 first and on full flows only if time is left (W1 is skipped).

Attach ONLY: the `xfixed5` dataset and the code ZIP (any recent one with the `compare` command). Settings: **Accelerator GPU** (T4 x2 or P100; the MLP and FT-Transformer need it), internet off is fine. "Save & Run All (Commit)".

```python
# Cell 1: inputs (refuses duplicates, old CIC labels and old CSE labels)
import os, sys, time, json, shutil, pathlib, subprocess, collections
T0 = time.time(); BUDGET_H = 11.0
src = next(p.parent.parent.parent for p in pathlib.Path("/kaggle/input").rglob("nids/research/xdataset.py")
           if (p.parent.parent.parent / "configs").is_dir())
shutil.copytree(src, "/kaggle/working/src", dirs_exist_ok=True)
os.chdir("/kaggle/working/src"); sys.path.insert(0, "/kaggle/working/src")
assert "compare" in open("nids/research/xdataset.py").read(), "old code ZIP attached - upload the new one"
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
OUT = "/kaggle/working/models10"
def hours(): return (time.time() - T0) / 3600
def sh(args, name):
    print(f"\n=== {name} (t={hours():.2f} h) ===", flush=True)
    p = subprocess.Popen([sys.executable, "-m", *args], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    for line in p.stdout:
        if "valid feature names" not in line and "Warning" not in line: print(line, end="", flush=True)
    ok = p.wait() == 0; print(f"--- {name}: {'OK' if ok else 'FAILED'} (t={hours():.2f} h)", flush=True); return ok
def save(): shutil.make_archive("/kaggle/working/models10_results", "zip", OUT); print("zip saved", flush=True)
def ins(t): return [str(IN / f"{ds}_{t}.parquet") for ds in DS]
print("inputs OK: CIC corrected, CSE CNS2022")
```

```python
# Cell 2: GPU models (MLP, FT-Transformer) in a BACKGROUND process, CPU models in the foreground, in parallel.
# Every (model, seed) is appended to results.csv as soon as it finishes, so a timeout loses at most one fit.
SEEDS = ["123", "2026", "11", "21", "31", "99", "2024"]
DEADLINE = T0 + (BUDGET_H - 0.5) * 3600
gpu_script = f"""
import subprocess, sys, time, os
IN, OUT, SEEDS, DEADLINE = {str(IN)!r}, {OUT!r}, {SEEDS!r}, {DEADLINE!r}
DS = {DS!r}
def ins(t): return [f"{{IN}}/{{ds}}_{{t}}.parquet" for ds in DS]
def run(args, name):
    print(f"=== {{name}} ({{(time.time() - {T0!r}) / 3600:.2f}} h)", flush=True)
    r = subprocess.run([sys.executable, "-m", "nids.research.xdataset", "compare", *args])
    print(f"--- {{name}}: {{'OK' if r.returncode == 0 else 'FAILED'}}", flush=True); return r.returncode == 0
import torch; print("CUDA:", torch.cuda.is_available(), torch.cuda.get_device_name(0) if torch.cuda.is_available() else "", flush=True)
ok = {{}}
for m in ["mlp", "ftt"]:  # 2-minute smoke test on small data first: a bug fails here, not after hours
    ok[m] = run(["--inputs", *ins("early_w5"), "--out", f"{{OUT}}/_smoke/{{m}}", "--table", "early_w5", "--models", m,
                 "--seeds", "1", "--groups", "--max-train", "5000", "--max-test", "5000"], f"smoke {{m}}")
for m, t in [("mlp", "early_w5"), ("mlp", "early_w10"), ("mlp", "early_w1"), ("mlp", "flows"),
             ("ftt", "early_w5"), ("ftt", "early_w10"), ("ftt", "flows")]:
        if not ok[m] or time.time() > DEADLINE: continue
        run(["--inputs", *ins(t), "--out", f"{{OUT}}/{{m}}/{{t}}", "--table", t, "--models", m, "--seeds", *SEEDS], f"{{m}} {{t}}")
print("GPU DONE", flush=True)
"""
pathlib.Path("/kaggle/working/gpu_stage.py").write_text(gpu_script)
gpu_log = open("/kaggle/working/gpu.log", "w")
gpu = subprocess.Popen([sys.executable, "/kaggle/working/gpu_stage.py"], stdout=gpu_log, stderr=subprocess.STDOUT,
                       cwd="/kaggle/working/src")
print("GPU stage started in the background (log: /kaggle/working/gpu.log)")

# CPU models, in priority order: the kernel-budget forest (deployment candidate), the 200-tree RF, logistic regression.
STAGES = [("rf_kernel", ["early_w5", "early_w10", "flows", "early_w1"]),
          ("rf", ["early_w5", "early_w10", "flows", "early_w1"]), ("logreg", TABLES)]
for model, tables in STAGES:
    for t in tables:
        if time.time() > DEADLINE:
            print(f"time budget reached at {hours():.2f} h - skipping {model} {t}"); continue
        sh(["nids.research.xdataset", "compare", "--inputs", *ins(t), "--out", f"{OUT}/{model}/{t}", "--table", t,
            "--models", model, "--seeds", *SEEDS], f"{model} {t}")
        save()
while gpu.poll() is None and time.time() < DEADLINE + 900:  # let the GPU stage finish its current fit
    time.sleep(60)
if gpu.poll() is None:
    gpu.terminate(); print("GPU stage stopped at the time budget")
gpu_log.close()
shutil.copy("/kaggle/working/gpu.log", f"{OUT}/gpu.log")
print(open("/kaggle/working/gpu.log").read()[-6000:])
save()
print(f"ALL DONE in {hours():.2f} h -> download models10_results.zip from the Output tab")
```

If the notebook stops early, run it again: `compare` skips every (model, seed) already in `results.csv`, so a second
run continues where the first one stopped. Copy the previous `models10_results.zip` back first only if you start a new
session (Kaggle's working directory is empty in a new session).
