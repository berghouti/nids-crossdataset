"""R6a / E13: paired capture-level bootstrap (LightGBM, 5 seeds, 1,000 draws). Captures are resampled with
replacement, grouped by capture day where a day spans several files (CIC-IDS2017: 5 units, CSE-CIC-IDS2018: 10,
IoT-23: 16). Each contrast is averaged over seeds before resampling. Run from the repo root:
    .venv/bin/python docs/research/results/r6a_paired/r6a_numbers.py > docs/research/results/r6a_paired/r6a_numbers.txt
Rows in the CSVs are (target, source); directions below are written source>target."""
from pathlib import Path

import pandas as pd

H = Path(__file__).parent
pd.set_option("display.width", 200)


def tag(r: pd.Series) -> str:
    if r.boot_lo > 0:
        return "+"
    if r.boot_hi < 0:
        return "-"
    return "0"


rows = []
for t in ["early_w5", "early_w10", "flows"]:
    d = pd.read_csv(H / t / "analysis_paired_bootstrap.csv")
    d["dir"] = d.source + ">" + d.target
    d["contrast"] = d.contrast.str.replace("src-", "remove ").str.replace(" - src", "")
    d["ci"] = d.apply(tag, axis=1)
    d["table"] = t
    rows.append(d)
b = pd.concat(rows)
print("=" * 100 + "\n[E13a] Variant minus source model, per direction: mean over seeds and capture-level 95% interval")
print(b[["table", "contrast", "dir", "diff", "boot_lo", "boot_hi", "ci", "boot_units"]].round(3).to_string(index=False))
print("\nDirections whose interval excludes zero (+ above, - below), out of 6:")
s = b.groupby(["contrast", "table"]).ci.agg(lambda x: f"{(x != '0').sum()}/6  (+{(x == '+').sum()} -{(x == '-').sum()})")
print(s.unstack().to_string())

print("\n" + "=" * 100 + "\n[E13b] Representation contrasts on aligned rows (same flows), per direction")
for f in ["analysis_paired_early_w5_vs_flows.csv", "analysis_paired_early_w5_vs_early_w10.csv"]:
    d = pd.read_csv(H / f)
    d["dir"] = d.source + ">" + d.target
    d["ci"] = d.apply(tag, axis=1)
    assert (d.rows_aligned == d.rows_a).all() and (d.rows_a == d.rows_b).all()
    print(f"\n{f}:")
    print(d[["variant", "contrast", "dir", "diff", "boot_lo", "boot_hi", "ci", "boot_units"]].round(3).to_string(index=False))
    print("excluding zero:", d.groupby("variant").ci.agg(lambda x: f"{(x != '0').sum()}/6 (+{(x == '+').sum()} "
                                                                f"-{(x == '-').sum()})").to_dict())
