"""Automated consistency check: recompute manuscript numbers from the archived full-precision CSVs and check that the
rounded value appears in main.tex where it is claimed. Run from the repo root:
    .venv/bin/python docs/research/revision/check_numbers.py
Exit code 1 if any check fails. Each check = (id, text that must contain the number, recomputed value, format)."""
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).parent.parent
R = ROOT / "results"
TEX = (ROOT / "paper" / "main.tex").read_text()
FLAT = re.sub(r"\s+", " ", TEX)
TABLES = ["early_w1", "early_w5", "early_w10", "flows"]
S = {"cic_ids2017": "C", "cse_cic_ids2018": "S", "iot_23": "I"}
fx = pd.concat([pd.read_csv(R / "fixed5_cns2022" / f"{t}.csv").assign(table=t) for t in TABLES], ignore_index=True)
fx["pair"] = fx.train.map(S).fillna("+") + ">" + fx.test.map(S)
e1 = fx[(fx.experiment == "E1_matrix") & (fx.features == "all")]
checks: list[tuple[str, str, float, str]] = []


def cross(t: str, m: str) -> float:
    q = e1[(e1.table == t) & (e1.model == m) & (e1.train != e1.test)]
    return q.groupby("seed").roc_auc.mean().mean()


for t in TABLES:
    for m in ("lgbm", "kernel"):
        checks.append((f"tab:overview cross {t} {m}", "{v}\\pm", cross(t, m), "{:.3f}"))
base = e1[(e1.model == "lgbm") & (e1.train != e1.test)].set_index(["table", "pair", "seed"]).roc_auc
abl = fx[(fx.experiment == "E6_ablation") & (fx.train != fx.test)]


def eff(t: str, g: str, pair: str | None = None) -> float:
    q = abl[(abl.table == t) & (abl.features == f"-{g}")].set_index(["table", "pair", "seed"]).roc_auc
    d = (q - base).dropna().reset_index()
    if pair:
        d = d[d.pair == pair]
    return d.groupby("seed")[0 if 0 in d else "roc_auc"].mean().mean()


checks += [("ablation size flows mean", "+{v}", eff("flows", "size"), "{:.3f}"),
           ("ablation size flows C>I", "+{v}", eff("flows", "size", "C>I"), "{:.3f}"),
           ("ablation size flows I>C", "{v}", eff("flows", "size", "I>C"), "{:.3f}"),
           ("ablation os W5 mean", "{v}", eff("early_w5", "os_fingerprint"), "{:.3f}"),
           ("ablation os W5 S>I", "{v}", eff("early_w5", "os_fingerprint", "S>I"), "{:.3f}"),
           ("ablation timing W10", "{v}", eff("early_w10", "timing"), "{:.3f}")]
other5 = np.mean([eff("flows", "size", p) for p in ["C>S", "S>C", "S>I", "I>C", "I>S"]])
checks.append(("size flows mean of other five", "+{v}", other5, "{:.3f}"))
# E8
e8 = pd.concat([pd.read_csv(R / "e8_calibrate" / f"{t}_calibrate.csv").assign(table=t) for t in TABLES])
k = e8.groupby(["table", "model", "seed", "train", "test", "method"]).cumcount()
sizes = {"benign": [100, 1000, 10000], "contaminated": [10000, 10000], "augment_source": [1000, 10000],
         "augment_benign": [1000, 10000], "source": [0]}
e8["n_req"] = [sizes[m][i] for m, i in zip(e8.method, k, strict=True)]
w5 = e8[(e8.model == "lgbm") & (e8.table == "early_w5")]
checks += [("E8 W5 source AUC", "{v}", w5[w5.method == "source"].roc_auc.mean(), "{:.3f}"),
           ("E8 W5 augment 10k AUC", "{v}", w5[(w5.method == "augment_benign") & (w5.n_req == 10000)].roc_auc.mean(),
            "{:.3f}"),
           ("E8 W5 recal1000 FPR %", "{v}\\%", 100 * w5[(w5.method == "benign") & (w5.n_req == 1000)].fpr.mean(),
            "{:.2f}"),
           ("E8 W5 augment FPR %", "{v}\\%", 100 * w5[(w5.method == "augment_benign") & (w5.n_req == 10000)]
            .fpr.mean(), "{:.2f}"),
           ("IoT calibration flows used", "{v}", e8[(e8.test == "iot_23") & (e8.method == "augment_benign")
                                                   & (e8.n_req == 10000)].n_cal_used.min(), "{:,.0f}")]
# pooled vs mean of sources
e2 = fx[fx.experiment == "E2_lodo"]
wins, deltas = 0, []
for (t, m, tgt), q in e2.groupby(["table", "model", "test"]):
    single = e1[(e1.table == t) & (e1.model == m) & (e1.test == tgt) & (e1.train != tgt)].pivot_table(
        index="seed", columns="train", values="roc_auc").mean(axis=1)
    d = (q.set_index("seed").roc_auc - single).mean()
    deltas.append(d)
    wins += d > 0
checks += [("pooled > mean of sources count", "{v} of 24", wins, "{:.0f}"),
           ("pooled vs mean delta", "+{v}", float(np.mean(deltas)), "{:.3f}")]
# natural
nat = pd.concat([pd.read_csv(R / "natural" / f"{t}_calibrate.csv").assign(table=t) for t in TABLES])
for t in ("early_w5", "early_w10", "flows"):
    q = nat[(nat.table == t) & (nat.model == "lgbm") & (nat.method == "source")]
    checks.append((f"natural cross {t}", "{v}", q.groupby("seed").roc_auc.mean().mean(), "{:.3f}"))

# R4 label variants (five seeds, large model)
for v, t, txt in (("drop_attempted", "early_w5", "0.689"), ("add_new", "early_w5", "0.784"), ("add_new", "flows", "0.658")):
    d = pd.read_csv(R / "r4_labelvar" / f"{v}_{t}.csv")
    q = d[(d.experiment == "E1_matrix") & (d.features == "all") & (d.train != d.test) & (d.model == "lgbm")]
    assert q.seed.nunique() == 5
    checks.append((f"tab:labelvar {v} {t} cross", "& {v} &", q.groupby("seed").roc_auc.mean().mean(), "{:.3f}"))

# ten-seed model families (models_cns2022) and R1a per-flow scores
mf = {m: pd.read_csv(R / "models_cns2022" / m / "early_w5.csv") for m in ("rf", "logreg")}
for m in mf:
    q = mf[m][(mf[m].experiment == "E1_matrix") & (mf[m].features == "all") & (mf[m].train != mf[m].test)]
    checks.append((f"tab:models {m} W5 cross", "${v}\\pm", q.groupby("seed").roc_auc.mean().mean(), "{:.3f}"))
for m, t in (("et_kernel", "early_w5"), ("et_kernel", "flows"), ("ftt", "early_w1")):  # completed to 10 seeds in R5
    d = pd.read_csv(R / "models_cns2022" / m / f"{t}.csv")
    q = d[(d.experiment == "E1_matrix") & (d.features == "all") & (d.train != d.test)]
    assert q.seed.nunique() == 10
    checks.append((f"tab:models {m} {t} cross", "${v}\\pm", q.groupby("seed").roc_auc.mean().mean(), "{:.3f}"))
r1 = pd.concat([pd.read_csv(R / "r1a_scores" / m / t / "analysis_rows.csv").assign(table=t)
                for m in ("kernel", "lgbm") for t in ("early_w5", "flows")])


def r1v(t: str, tgt: str, model: str, variant: str, col: str) -> float:
    q = r1[(r1.table == t) & (r1.target == tgt) & (r1.model == model) & (r1.variant == variant)]
    return q.groupby("source")[col].mean().mean()


checks += [("tab:baselines IF CIC W5 AUC", "{v} & 0.00", r1v("early_w5", "C", "iforest", "tb", "roc_auc"), "{:.3f}"),
           ("tab:baselines aug CSE W5 AUC", "\\textbf{{{v}}} & \\textbf{{0.52}}",
            r1v("early_w5", "S", "lgbm", "aug", "roc_auc"), "{:.3f}"),
           ("tab:baselines robustz IoT W5 rec", "\\textbf{{{v}}} (1.1", r1v("early_w5", "I", "robustz", "tb",
                                                                           "rec_calthr"), "{:.2f}"),
           ("tab:baselines aug IoT flows rec", "\\textbf{{{v}}} (1.1", r1v("flows", "I", "lgbm", "aug", "rec_calthr"),
            "{:.2f}"),
           ("pAUC source W5", "${v}$ at $W{{=}}5$", r1[(r1.table == "early_w5") & (r1.model == "lgbm") &
                                                      (r1.variant == "src")].pauc_1pct.mean(), "{:.2f}")]

# R2 / E10 natural-population ablations
r2 = pd.read_csv(R / "r2_natural_ablation" / "r2_effects.csv").set_index(["table", "removed"])
checks += [("tab:natabl W5 os natural", "${v}$ (0/10)$^{{*}}$", r2.loc[("early_w5", "os_fingerprint"), "nat_delta"],
            "{:+.3f}"),
           ("tab:natabl flows size natural", "${v}$ (9/10) \\\\", r2.loc[("flows", "size"), "nat_delta"], "{:+.3f}"),
           ("tab:natabl W1 size natural", "${v}$ (10/10)$^{{*}}$", r2.loc[("early_w1", "size"), "nat_delta"], "{:+.3f}"),
           ("tab:natabl W10 timing fixed", "${v}$ (0/10) & $-0.090", r2.loc[("early_w10", "timing"), "fix_delta"],
            "{:+.3f}")]

# R3 augmentation budget / contamination / weight
r3b = pd.concat([pd.read_csv(R / "r3_augment" / "budget" / m / t / "calibrate.csv").assign(table=t)
                 for m in ("kernel", "lgbm") for t in ("early_w5", "flows")])
r3c = pd.concat([pd.read_csv(R / "r3_augment" / "contam" / m / t / "calibrate.csv").assign(table=t)
                 for m in ("kernel", "lgbm") for t in ("early_w5", "flows")])


def r3(d: pd.DataFrame, t: str, m: str, meth: str, n: int, col: str, c: float | None = None) -> float:
    q = d[(d.table == t) & (d.model == m) & (d.method == meth) & (d.n_adapt == n)]
    return (q if c is None else q[q.contamination == c])[col].mean()


checks += [("tab:budget lgbm W5 100", "100 & {v}", r3(r3b, "early_w5", "lgbm", "augment_benign", 100, "roc_auc"),
            "{:.3f}"),
           ("tab:budget kernel W5 10k", "& {v} & 0.702", r3(r3b, "early_w5", "kernel", "augment_benign", 10000,
                                                         "roc_auc"), "{:.3f}"),
           ("tab:budget kernel flow weighted", "\\textbf{{{v}}}", r3(r3c, "flows", "kernel", "augment_weighted",
                                                                    10000, "roc_auc"), "{:.3f}"),
           ("R3 recall 1% contamination", "${v}$ with $1\\%$", r3(r3c, "early_w5", "lgbm", "augment_contaminated",
                                                                  10000, "recall", 0.01), "{:.2f}")]

fail = 0
# E12 matched-FPR recall (revision 2): cells where augmentation beats both baselines (Holm < 0.05)
e12 = pd.read_csv(R / "r1a_scores" / "e12_matched_fpr.csv")
assert len(e12) == 144
e12["tgt"] = e12["dir"].str[-1]
win = (e12[e12.tgt != "I"].assign(w=lambda d: (d.delta > 0) & (d.p_holm < 0.05))
       .groupby(["fpr", "table", "dir"]).w.all().groupby("fpr").sum())
assert win[0.001] == win[0.01]
checks += [("E12 enterprise wins 0.5%", "in all {v} direction cells", win[0.005], "{:.0f}"),
           ("E12 enterprise wins 0.1%/1%", "and in {v} of 16 at", win[0.001], "{:.0f}")]
# Table coverage (revision 2): same families in coverage, conditional and end-to-end recall
cov = pd.read_csv(ROOT / "revision" / "coverage_adjusted_recall.csv").set_index(["target", "table", "operating_point"])
c5 = cov.loc[("I", "early_w5", "augment_benign")]
assert abs(c5.coverage_estimable * c5.cond_recall_weighted - c5.end_to_end_recall_estimable) < 1e-9
c10 = cov.loc[("I", "early_w10", "augment_benign")]
checks += [("tab:coverage IoT W5 conditional", "recognises ${v}\\%$", 100 * c5.cond_recall_weighted, "{:.1f}"),
           ("tab:coverage IoT W5 end-to-end", "an estimated ${v}\\%$", 100 * c5.end_to_end_recall_estimable, "{:.2f}"),
           ("tab:coverage IoT W10 conditional", "the two figures are ${v}\\%$", 100 * c10.cond_recall_weighted,
            "{:.1f}"),
           ("tab:coverage IoT W10 end-to-end", "$54.7\\%$ and ${v}\\%$", 100 * c10.end_to_end_recall_estimable,
            "{:.2f}"),
           ("tab:coverage CIC W5 achieved FPR", "${v}\\%$ on \\cic, $1.10",
            100 * cov.loc[("C", "early_w5", "augment_benign")].fpr, "{:.2f}"),
           ("tab:coverage IoT W5 achieved FPR", "$1.10\\%$ on \\cse, ${v}\\%$ on \\iot",
            100 * c5.fpr, "{:.2f}"),
           ("tab:coverage CSE W10 end-to-end", "$83\\%$ & $0.36$ & ${v}$",
            cov.loc[("S", "early_w10", "augment_benign")].end_to_end_recall_estimable, "{:.2f}")]

# R6c: E15 shared families and E17 termination ablation (interim label E18) (5 seeds)
R6 = R / "r6c_families"
r6 = {p: pd.concat([pd.read_csv(R6 / p / "compare" / t / "results.csv").assign(table=t) for t in TABLES])
      for p in ("fixed", "natural")}


def r6cross(p: str, t: str, exp: str, feat: str = "all") -> float:
    q = r6[p][(r6[p].table == t) & (r6[p].experiment == exp) & (r6[p].features == feat) & (r6[p].train != r6[p].test)]
    return q.groupby("seed").roc_auc.mean().mean()


checks += [("E15 fixed W5 shared-only change", "$-0.06$, ${v}$, $-0.07$",
            r6cross("fixed", "early_w5", "E15_family") - r6cross("fixed", "early_w5", "E1_matrix"), "{:.3f}"),
           ("E15 natural flows change", "$-0.02$ and ${v}$, the last",
            r6cross("natural", "flows", "E15_family") - r6cross("natural", "flows", "E1_matrix"), "{:+.2f}"),
           ("E17 max |termination effect|", "changes the cross-dataset mean by at most ${v}$",
            max(abs(r6cross(p, t, "E6_ablation", f) - r6cross(p, t, "E1_matrix")) for p in r6 for t in TABLES
                for f in ("-fin", "-rst", "-termination", "-termination_volume")), "{:.2f}")]

# R6b: E14 training population vs test population, E11 chronological split (5 seeds)
S5 = [1337, 7, 42, 123, 2026]


def e1x(path: Path) -> pd.Series:
    d = pd.read_csv(path)
    d = d[(d.experiment == "E1_matrix") & (d.features == "all") & (d.model == "lgbm") & d.seed.isin(S5)
          & (d.train != d.test)]
    return d.set_index(["train", "test", "seed"]).roc_auc


R6B = R / "r6b_chrono_pop"
e14 = {}
for t in TABLES:
    e14[("natural", t)] = ((e1x(R6B / "pop" / "fixed_to_natural" / t / "results.csv")
                            - e1x(R / "r2_natural_ablation" / f"{t}.csv")).groupby("seed").mean().mean())
    e14[("fixed", t)] = ((e1x(R6B / "pop" / "natural_to_fixed" / t / "results.csv")
                          - e1x(R / "fixed5_cns2022" / f"{t}.csv")).groupby("seed").mean().mean())
checks += [("E14 natural test, four tables", "test sets by {v}",
            ", ".join(f"${e14[('natural', t)]:+.3f}$" for t in TABLES[:3]) + f" and ${e14[('natural', 'flows')]:+.3f}$",
            "{}"),
           ("E14 fixed test, four tables", "on the fixed ones by {v}",
            ", ".join(f"${e14[('fixed', t)]:+.3f}$" for t in TABLES[:3]) + f" and ${e14[('fixed', 'flows')]:+.3f}$",
            "{}")]
chr5 = pd.read_csv(R6B / "chrono" / "early_w5" / "analysis_rows.csv")
g5 = chr5[chr5.model == "lgbm"].pivot_table(index=["target", "source", "seed"], columns="variant", values="roc_auc")
checks += [("E11 CSE W5 aug gain chrono", "source model is ${v}$",
            (g5["aug"] - g5["src"]).loc["S"].mean(), "{:.3f}")]

# R6a / E13: paired capture-level bootstrap
R6A = R / "r6a_paired"
pb = pd.concat([pd.read_csv(R6A / t / "analysis_paired_bootstrap.csv") for t in ("early_w5", "early_w10", "flows")])
excl = (pb.boot_lo > 0) | (pb.boot_hi < 0)
isaug = pb.contrast == "aug - src"
assert len(pb) == 72
checks += [("E13 aug gain excludes zero", "excludes zero in {v} of the 18", excl[isaug].sum(), "{:.0f}"),
           ("E13 ablation effects exclude zero", "only {v} of 54", excl[~isaug].sum(), "{:.0f}")]

# R6d: label policies E (both) and F (40 B extreme), from the R4 script output
r4txt = (R / "r4_labelvar" / "r4_numbers.txt").read_text().split("# Revision 2 (R6d)")[1]
ctr = pd.read_fwf(__import__("io").StringIO(r4txt.split("## Contrasts")[1].split("\n\n")[1]))
emd = ctr[ctr.contrast == "E - D"].delta_cross6.abs().max()
checks += [("R6d E vs D max |delta|", "at most ${v}$ (at $W", emd, "{:.4f}")]
fd = ctr[(ctr.contrast == "F - D") & (ctr.table == "early_w5")].iloc[0]
ia = ctr[(ctr.contrast == "[(B-A)+(C-A)]") & (ctr.table == "early_w5")].iloc[0]
checks += [("R6d F-D at W5", "difference F$-$D is ${v}$", fd.delta_cross6, "{:+.4f}"),
           ("R6d F-D Holm p", "$p={v}$), a separate question", fd.p_holm, "{:.4f}"),
           ("R6d interaction at W5", "$E-B-C+A$ is ${v}$", ia.delta_cross6, "{:+.4f}"),
           ("R6d interaction Holm p", "$p={v}$).", ia.p_holm, "{:.4f}")]

# E12 audit: IoT robust z at matched FPR, and the degenerate (constant-difference) comparisons
e12 = pd.read_csv(R / "r1a_scores" / "e12_matched_fpr.csv")
checks += [("E12 degenerate comparisons", "Of the 144 comparisons, {v} are degenerate", e12.degenerate.sum(), "{:.0f}")]
e12txt = (R / "r1a_scores" / "e12_matched_fpr.txt").read_text()
rz = [ln.split() for ln in e12txt.splitlines() if ln.strip().startswith("robustz")]
checks += [("E12 IoT robust z at 0.1%", "detects ${v}\\%$ at a matched $0.1\\%$", 100 * float(rz[1][3]), "{:.1f}"),
           ("E12 IoT robust z at 1%", "and ${v}\\%$ at $0.5\\%$ and $1\\%$", 100 * float(rz[1][5]), "{:.1f}")]

# E11 matched-1%-FPR recall, chronological vs our split (5 seeds), augmented LightGBM
def r11(t: str, tgt: str, chrono: bool) -> float:
    d = (pd.read_csv(R6B / "chrono" / t / "analysis_rows.csv") if chrono
         else pd.read_csv(R / "r1a_scores" / "lgbm" / t / "analysis_rows.csv"))
    d = d[(d.model == "lgbm") & (d.variant == "aug") & d.seed.isin(S5) & (d.target == tgt)]
    return 100 * d.groupby("source")["recall@0.01"].mean().mean()


checks += [("E11 CIC W5 recall", "from $16.2\\%$ to ${v}\\%$ at $W{{=}}5$", r11("early_w5", "C", True), "{:.1f}"),
           ("E11 CIC flows recall", "from $19.9\\%$ to ${v}\\%$ on full flows", r11("flows", "C", True), "{:.1f}"),
           ("E11 IoT W5 recall ref", "it falls from ${v}\\%$ to $26.5", r11("early_w5", "I", False), "{:.1f}"),
           ("E11 CSE W5 recall", "(${v}\\%$ instead of $53.0", r11("early_w5", "S", True), "{:.1f}")]

# S5: natural-population full-flow size effect, mean of the four directions other than C>I and S>I
dirs = pd.read_csv(R / "r2_natural_ablation" / "r2_effects_by_direction.csv")
q = dirs[(dirs.table == "flows") & (dirs.removed == "size") & ~dirs.pair.isin(["C>I", "S>I"])]
checks += [("S5 flows size other four dirs", "lose (${v}$ on average", q.natural.mean(), "{:+.3f}")]

# E11 follow-up (S11): seed and capture-unit intervals of the IoT W5 change, and the common-mix recall
e11 = pd.read_csv(ROOT / "revision" / "e11_recall_change.csv").set_index(["table", "target"])
i5, c5m = e11.loc[("early_w5", "I")], e11.loc[("early_w5", "C")]
checks += [("S11 IoT W5 change seed lo", "seed interval $[{v}, +6.3]$", 100 * i5.seed_lo, "{:.1f}"),
           ("S11 IoT W5 change boot lo", "bootstrap interval $[{v}, +5.3]$", 100 * i5.boot_lo, "{:.1f}"),
           ("S11 IoT W5 common mix chrono", "drop ($39.8\\to{v}\\%$)", 100 * i5.recall_chrono_mix, "{:.1f}"),
           ("S11 CIC W5 common mix", "unchanged (${v}$ vs.", 100 * c5m.recall_original_mix, "{:.1f}")]

for cid, pattern, val, fmt in checks:
    s = fmt.format(val).replace(",", "{,}")
    needle = pattern.format(v=s)
    ok = needle in FLAT or needle.replace("{,}", ",") in FLAT
    fail += not ok
    print(f"{'PASS' if ok else 'FAIL'}  {cid:38s} expected '{needle}'")
print(f"\n{len(checks) - fail}/{len(checks)} checks pass")
sys.exit(1 if fail else 0)

