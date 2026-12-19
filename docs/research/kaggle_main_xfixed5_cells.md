# Kaggle: MAIN run on xfixed5 (LightGBM large + kernel, 10 seeds; CIC corrected, CSE CNS2022 labels)

New notebook. Attach ONLY the `xfixed5` dataset and the latest code ZIP. Accelerator: none (CPU is enough).
Paste the three cells, then "Save & Run All (Commit)". About 3-5 h. Download `xfixed5_results.zip` (a few MB) from
the Output tab of the saved version.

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
OUT = "/kaggle/working/xfixed5"
def hours(): return (time.time() - T0) / 3600
def sh(args, name):
    print(f"\n=== {name} (t={hours():.2f} h) ===", flush=True)
    p = subprocess.Popen([sys.executable, "-m", *args], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    for line in p.stdout:
        if "valid feature names" not in line: print(line, end="", flush=True)
    ok = p.wait() == 0; print(f"--- {name}: {'OK' if ok else 'FAILED'} (t={hours():.2f} h)", flush=True); return ok
def save(): shutil.make_archive("/kaggle/working/xfixed5_results", "zip", OUT); print("zip saved", flush=True)
def ins(t): return [str(IN / f"{ds}_{t}.parquet") for ds in DS]
print("inputs OK: 12 files, CIC corrected, CSE CNS2022")
```

```python
# Cell 2: MAIN - all tables, lgbm + kernel, 10 seeds (E1-E7), then the summary
SEEDS = ["1337", "7", "42", "123", "2026", "11", "21", "31", "99", "2024"]
for t in ["early_w5", "early_w10", "early_w1", "flows"]:
    if not os.path.exists(f"{OUT}/{t}/results.csv"):
        sh(["nids.research.xdataset", "run", "--inputs", *ins(t), "--out", f"{OUT}/{t}", "--table", t,
            "--seeds", *SEEDS], f"main {t}")
    save()
runs = [f"{t}={OUT}/{t}/results.csv" for t in TABLES if os.path.exists(f"{OUT}/{t}/results.csv")]
sh(["nids.research.xsummary", "--runs", *runs, "--compare", "early_w5:early_w10", "early_w1:early_w5",
    "early_w10:flows", "--out", f"{OUT}/summary.md"], "summary"); save()
```

```python
# Cell 3: mechanisms on the new labels - explain (2 min), CIC->IoT and CSE->IoT TreeSHAP analysis
sh(["nids.research.xdataset", "explain", "--inputs", *ins("early_w5"), "--out", f"{OUT}/explain_w5"], "explain")
save()
for src_ds, name in [("cic_ids2017", "interact_cic_to_iot"), ("cse_cic_ids2018", "interact_cse_to_iot")]:
    if hours() > BUDGET_H - 1.0:
        print(f"time budget reached - skipping {name}"); continue
    sh(["nids.research.xdataset", "interact", "--inputs-dir", str(IN), "--out", f"{OUT}/{name}",
        "--source", src_ds, "--target", "iot_23"], name)
    save()
print(f"ALL DONE in {hours():.2f} h -> download xfixed5_results.zip from the Output tab")
```
