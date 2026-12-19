# Reviewer critiques 1 and 2: natural-population evaluation and CSE label audit

## Critique 2 (do first, ~10-30 min, PC only, no PCAPs, no Kaggle): audit the CNS2022 label approximations

Two rule conditions are approximated: "no payload" (largest packet <= 60 B) and the direction of RST. Both can be
bounded exactly: an IPv4 TCP packet without payload is 40-80 B, and an RST belongs to either the initiator or the
responder. `--audit` relabels every flow under the four extreme combinations (40 B / 80 B x RST from initiator /
from responder) and reports which flows change label. A flow whose label is the same under all four does NOT depend
on the approximations. It reads only the `flows` table and writes only the report folder.

```powershell
cd D:\nids-crossdataset   # your code folder (pull the latest branch first)
python -m nids.datasets.cse2018_cns2022 --audit --features D:\cse2018\features\cse_cic_ids2018 --out D:\cse_audit
```

Use the ORIGINAL CSE extraction folder (the one you gave `--features` when you ran the CNS2022 relabel). Send me
`D:\cse_audit\audit_report.json` and `D:\cse_audit\audit_sample.csv`. The sample has up to 20 flows per rule,
separately for ambiguous and unambiguous flows, with 5-tuple and UTC start time. Those are the flows to open in
Wireshark if we need a packet-level check, so **do not delete the CSE-CIC-IDS2018 PCAPs yet**.

Optional, strongest check: an independent reference. If the CNS2022 site offers the corrected CSE-CIC-IDS2018 CSV
files (not only the notebook), download one day (e.g. Wednesday 14-02) and send me its first 5 lines; I will add a
flow-matching agreement report (the same 5-tuple + start-time matching we used for the CIC-IDS2017 labels).

## Critique 1 (PC prepare ~1-2 h, then one Kaggle CPU run): naturally eligible evaluation

Same features and labels as xfixed5, but each table is sampled from ALL flows the detector can classify at that
window (no `--population`), so W=1 and full flows include the short IoT-23 flows that the fixed population drops.

```powershell
$F = @{ "cic_ids2017" = "D:\cic2017\features_corrected"; "cse_cic_ids2018" = "D:\cse2018\features_cns2022";
        "iot_23" = "<the IoT-23 features folder you used for xfixed5>" }
New-Item -ItemType Directory -Force D:\xnatural | Out-Null
foreach ($ds in $F.Keys) { foreach ($t in "early_w1","early_w5","early_w10","flows") {
  python -m nids.research.xdataset prepare --features $F[$ds] --dataset $ds --table $t --out "D:\xnatural\${ds}_$t.parquet"
} }
```

Upload `D:\xnatural` (12 parquet + 12 json files) to Kaggle as a new dataset `xnatural`. Then a new CPU notebook
with `xnatural` and the latest code ZIP attached:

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
OUT = "/kaggle/working/natural"
def hours(): return (time.time() - T0) / 3600
def sh(args, name):
    print(f"\n=== {name} (t={hours():.2f} h) ===", flush=True)
    p = subprocess.Popen([sys.executable, "-m", *args], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    for line in p.stdout:
        if "valid feature names" not in line: print(line, end="", flush=True)
    ok = p.wait() == 0; print(f"--- {name}: {'OK' if ok else 'FAILED'} (t={hours():.2f} h)", flush=True); return ok
def save(): shutil.make_archive("/kaggle/working/natural_results", "zip", OUT); print("zip saved", flush=True)
def ins(t): return [str(IN / f"{ds}_{t}.parquet") for ds in DS]
print("inputs OK: 12 files, CIC corrected, CSE CNS2022")
```

```python
# Cell 2: per table, E1 (source threshold), in-domain, recalibration on 1,000 target benign flows and
# augmentation with 10,000; 5 seeds; W1 and flows first (they hold the short IoT-23 flows)
SEEDS = ["1337", "7", "42", "123", "2026"]
for t in ["early_w1", "flows", "early_w5", "early_w10"]:
    if hours() > BUDGET_H - 0.5:
        print(f"time budget reached - skipping {t}"); continue
    sh(["nids.research.xdataset", "calibrate", "--inputs", *ins(t), "--out", f"{OUT}/{t}", "--table", t,
        "--seeds", *SEEDS, "--in-domain", "--n-cal", "1000", "--contamination", "--n-aug", "10000"], f"natural {t}")
    save()
for t in TABLES:  # the label totals of each prepared file = the naturally eligible population per class
    for ds in DS:
        meta = json.loads(found[f"{ds}_{t}.parquet"][0].with_suffix(".json").read_text())
        print(t, ds, meta.get("label_totals"))
print(f"ALL DONE in {hours():.2f} h -> download natural_results.zip")
```

Note: Cell 1's label checks assume the corrected CIC and CNS2022 CSE labels, as for xfixed5.

## Packet-level check (not run)

`--pcap-check` (in `nids/datasets/cse2018_cns2022.py`) relabels audit-sample flows from their packets.
It was not run: the CSE PCAPs were extracted on Colab and deleted, so they are no longer available.
The paper therefore relies on the exact bound from `--audit` (results in
`docs/research/results/cse_cns2022/audit/`): no evaluated label is ambiguous; 299,278 excluded
"attempted" flows are.
