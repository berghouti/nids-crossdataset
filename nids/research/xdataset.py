"""Cross-dataset generalisation and shortcut learning (docs/research/cross_dataset.md).

Two steps, each a command:

    python -m nids.research.xdataset prepare --features <features dir> --dataset cic_ids2017 --table early_w5 \\
        --out D:/research/cic_ids2017_early_w5.parquet
    python -m nids.research.xdataset run --inputs D:/research/*_early_w5.parquet --out D:/research/results_w5

`prepare` streams one dataset's extracted table and writes a compact, deduplicated, labelled, split sample.
`run` executes the experiment battery on 2+ prepared datasets and writes CSV results plus `report.md`:

  E1 transfer matrix        train on A (train split) -> test on every B (test split); in-domain = diagonal
  E2 leave-one-dataset-out  train on all-but-B -> test on B
  E3 feature attribution    mean |TreeSHAP| per feature per training dataset + rank agreement between datasets
  E4 dataset identifiability can the DATASET be predicted from the features of same-class flows? (overall + per feature)
  E5 distribution shift     per-feature KS statistic between datasets, benign and attack separately
  E6 ablation               drop each feature group (OS fingerprint, port, size, timing, ...) -> in-domain vs cross
  E7 domain adaptation      benign-quantile normalisation, importance weighting, invariant feature subset

Everything is seeded; thresholds are always chosen on the TRAINING domain's validation data (never on the target).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
import warnings
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np
import numpy.typing as npt
import pandas as pd

from nids.datasets.cse2018_labels import retry_io  # Google Drive mounts fail stat() intermittently
from nids.features.early import SCHEMA

SEED = 1337
# models are fitted on DataFrames and scored on arrays with the same column order: the warning is noise
warnings.filterwarnings("ignore", message="X does not have valid feature names")
ATTACK_EXCLUDED = {"unknown"}
FAMILIES = ("dos", "ddos", "bruteforce", "portscan", "botnet_c2", "web_attack")  # families shared by >= 2 datasets
EARLY_FEATURES = list(SCHEMA.names)
EARLY_GROUPS = {
    "os_fingerprint": ["win_init_fwd", "win_init_bwd", "flags_first"],
    "port": ["resp_port"],
    "proto": ["proto"],
    "size": ["len_min", "len_max", "len_first", "fwd_bytes", "bwd_bytes"],
    "volume": ["fwd_pkts", "bwd_pkts"],
    "timing": ["iat_min_us", "iat_max_us", "duration_us"],
    "flags": ["syn_cnt", "ack_cnt", "rst_cnt", "fin_cnt", "psh_cnt"],
    # termination signals (paper E17; interim label E18): FIN and RST counts, alone and with the packet counts
    "fin": ["fin_cnt"],
    "rst": ["rst_cnt"],
    "termination": ["fin_cnt", "rst_cnt"],
    "termination_volume": ["fin_cnt", "rst_cnt", "fwd_pkts", "bwd_pkts"],
}
FLOW_GROUP_PATTERNS = {
    "os_fingerprint": r"^win_init_",
    "port": r"^resp_port$",
    "proto": r"^proto$",
    "size": r"len_|bytes",
    "volume": r"pkts$|_cnt$|bulk|burst",
    "timing": r"iat|duration|idle",
    "direction": r"^dir_",
    "fin": r"^fin_cnt$",
    "rst": r"^rst_cnt$",
    "termination": r"^(fin|rst)_cnt$|^saw_finrst$",
    "termination_volume": r"^(fin|rst)_cnt$|^saw_finrst$|pkts$",
}
# IoT-23 files that are cuts of a main capture of the same scenario (duplicate traffic -> leakage). Matched on the
# capture id; documented in docs/research/cross_dataset.md.
DEFAULT_EXCLUDE = {
    "iot_23": [r"only\d+\.pcap$", r"\.irc\.pcap$", r"Capture-35-1__(?!2018-12-21-15-33-59)", r"__telnet\.pcap$",
               r"__test\.pcap$"],
}
ID_COLS = ["dataset", "capture_file", "label", "attack", "split", "first_ts_us"]


# ============================================================================================ prepare
def _feature_columns(schema_names: Sequence[str], table: str) -> list[str]:
    if table.startswith("early_w"):
        return list(EARLY_FEATURES)
    from nids.features.flows import FULL_FLOW_STATS

    return [c for c in FULL_FLOW_STATS if c in schema_names]


def _label_totals(ds_dir: Path, table: str, exclude: Sequence[str]) -> dict[str, int]:
    """Exact per-label row counts of a table from the extraction _done markers (no data read)."""
    tot: dict[str, int] = {}
    for p in sorted(retry_io(lambda: list((ds_dir / "_done").glob("*.json")), what="listing _done")):
        m = json.loads(retry_io(p.read_text, what=p.name))
        base = m.get("base_capture") or m["capture_file"]
        if any(re.search(x, base) for x in exclude):
            continue
        for lab, n in (m.get("label_counts", {}).get(table) or {}).items():
            tot[lab] = tot.get(lab, 0) + int(n)
    return tot


def _eligible_totals(files: Sequence[Path], exclude: Sequence[str]) -> dict[str, int]:
    """Per-label counts of flows the kernel would classify (reached_window): the _done markers count ALL flows,
    and in IoT-23 most flows (1-2 packet scans, DNS) never reach W, so rates from the markers undersample badly."""
    import pyarrow.compute as pc
    import pyarrow.parquet as pq

    tot: dict[str, int] = {}
    for f in files:
        if any(re.search(x, f.stem) for x in exclude):
            continue

        def count(f: Path = f) -> dict[str, int]:
            out: dict[str, int] = {}
            for b in pq.ParquetFile(f).iter_batches(batch_size=4_000_000, columns=["label", "reached_window"]):
                lab = pc.filter(b.column(0), pc.cast(b.column(1), "bool"))
                for row in pc.value_counts(lab).to_pylist():
                    out[str(row["values"])] = out.get(str(row["values"]), 0) + int(row["counts"])
            return out

        for lab, n in retry_io(count, what=f.name).items():
            tot[lab] = tot.get(lab, 0) + n
    return tot


def _flow_key_hash(df: pd.DataFrame) -> npt.NDArray[np.uint64]:
    """Deterministic hash of (proto, unordered endpoints, start second): the SAME flow captured on two hosts
    (CSE-2018 per-host captures) gets the same value, so sampling keeps or drops both and dedup removes one."""
    a = df["id_init_addr"].astype(str) + ":" + df["id_init_port"].astype(str)
    b = df["id_resp_addr"].astype(str) + ":" + df["id_resp_port"].astype(str)
    lo, hi = np.where(a <= b, a, b), np.where(a <= b, b, a)
    key = pd.DataFrame({"p": df["id_proto"].astype(np.int64), "lo": lo, "hi": hi,
                        "s": (df["first_ts_us"] // 1_000_000).astype(np.int64)})
    out: npt.NDArray[np.uint64] = pd.util.hash_pandas_object(key, index=False).to_numpy(dtype=np.uint64)
    return out


def assign_splits(df: pd.DataFrame, train_frac: float = 0.70, gap_frac: float = 0.05) -> pd.Series:
    """Temporal split within each (capture_file, label): earliest `train_frac` -> train, last part -> test, the
    `gap_frac` in between -> gap (dropped). Every family is present in both splits; no flow crosses."""
    rank = df.groupby(["capture_file", "label"])["first_ts_us"].rank(method="first", pct=True)
    split = np.where(rank <= train_frac, "train", np.where(rank > train_frac + gap_frac, "test", "gap"))
    return pd.Series(split, index=df.index)


def _population_uids(f: Path) -> Any:
    """flow_uid of the flows of one population-table file that the kernel would classify (reached_window)."""
    import pyarrow as pa
    import pyarrow.compute as pc
    import pyarrow.parquet as pq

    names = pq.read_schema(f).names
    cols = ["flow_uid"] + (["reached_window"] if "reached_window" in names else [])
    parts = []
    for b in pq.ParquetFile(f).iter_batches(batch_size=4_000_000, columns=cols):
        uid = b.column(0)
        parts.append(pc.filter(uid, pc.cast(b.column(1), "bool")) if len(cols) == 2 else uid)
    return pa.concat_arrays(parts) if parts else pa.array([], pa.string())


def _population_file(ds_dir: Path, tables: Sequence[str], fname: str) -> tuple[Any, dict[str, int], Any] | None:
    """Flows of one capture file eligible in EVERY table of `tables` (intersection of reached_window flow_uid),
    with their label counts. Needed because flow boundaries depend on W: a connection that reuses a 5-tuple is a new
    flow at W=10 (FIN seen inside the window) but part of the previous flow at W=5 (classified before the FIN)."""
    import pyarrow as pa
    import pyarrow.compute as pc
    import pyarrow.parquet as pq

    first = ds_dir / tables[0] / fname
    if not first.exists():
        return None
    names = pq.read_schema(first).names
    cols = ["flow_uid", "label"] + (["reached_window"] if "reached_window" in names else [])
    us, ls = [], []
    for b in pq.ParquetFile(first).iter_batches(batch_size=4_000_000, columns=cols):
        if len(cols) == 3:
            b = b.filter(pc.cast(b.column(2), "bool"))
        us.append(b.column(0))
        ls.append(pc.cast(b.column(1), pa.string()))
    uids = pa.concat_arrays(us) if us else pa.array([], pa.int64())
    labs = pa.concat_arrays(ls) if ls else pa.array([], pa.string())
    for t in tables[1:]:
        pf = ds_dir / t / fname
        if not pf.exists():
            return None
        m = pc.is_in(uids, value_set=_population_uids(pf))
        uids, labs = pc.filter(uids, m), pc.filter(labs, m)
    counts = {str(d["values"]): int(d["counts"]) for d in pc.value_counts(labs).to_pylist()}
    return uids, counts, labs


def _population(ds_dir: Path, tables: Sequence[str], files: Sequence[Path], excl: Sequence[str], cache: Path,
                log: Any = print) -> tuple[dict[str, int], dict[str, Any]]:
    """Per-file population flow_uid + label totals. Computed once and cached next to the outputs (`cache`), so the
    other tables of the same comparison reuse it instead of re-reading every table."""
    import pyarrow as pa
    import pyarrow.compute as pc
    import pyarrow.parquet as pq

    if cache.exists():
        log(f"fixed population: reusing {cache.name}")
        t = pq.read_table(cache)
    else:
        log(f"fixed population: flows eligible in all of {list(tables)}; intersecting {len(files)} files ...")
        parts = []
        missing: list[str] = []
        for i, f in enumerate(files, 1):
            if not any(re.search(x, f.stem) for x in excl):
                r = retry_io(lambda f=f: _population_file(ds_dir, tables, f.name), what=f.name)
                if r is None:
                    missing.append(f.name)
                if r is not None and len(r[0]):
                    parts.append(pa.table({"file": pa.array([f.name] * len(r[0]), pa.string()).dictionary_encode(),
                                           "flow_uid": r[0], "label": r[2].dictionary_encode()}))
            if i % 10 == 0 or i == len(files):
                log(f"  population {i}/{len(files)} files")
        if missing:
            have = {t: sorted(p.name for p in (ds_dir / t).glob("*.parquet"))[:3] for t in tables}
            log(f"  WARNING: {len(missing)} files lack a counterpart in some table, e.g. {missing[:3]}; "
                f"first files per table: {have}")
        if not parts:
            raise SystemExit(f"fixed population is EMPTY for {ds_dir} (no capture file is present in all of "
                             f"{list(tables)} under the same name); nothing cached")
        t = pa.concat_tables(parts, promote_options="permissive") if parts else pa.table(
            {"file": pa.array([], pa.string()), "flow_uid": pa.array([], pa.int64()),
             "label": pa.array([], pa.string())})
        tmp = cache.with_suffix(".tmp")
        cache.parent.mkdir(parents=True, exist_ok=True)
        pq.write_table(t, tmp)
        tmp.replace(cache)
    totals = {str(d["values"]): int(d["counts"]) for d in pc.value_counts(pc.cast(t["label"], pa.string())).to_pylist()}
    df = pd.DataFrame({"file": pc.cast(t["file"], pa.string()).to_numpy(zero_copy_only=False),
                       "flow_uid": t["flow_uid"].to_numpy()})
    uids = {f: pa.array(g["flow_uid"].to_numpy()) for f, g in df.groupby("file", sort=False)}
    return totals, uids


def eligibility(features: Path, dataset: str, tables: Sequence[str], out: Path,
                population_cache: Path | None = None, log: Any = print) -> pd.DataFrame:
    """Per-class flow counts: all full flows, flows the kernel would classify at each window (reached_window) and
    flows in the fixed population (intersection over `tables`). Answers "how representative is the population?"."""
    ds_dir = features / dataset
    excl = list(DEFAULT_EXCLUDE.get(dataset, []))
    cols: dict[str, dict[str, int]] = {"all_flows": _label_totals(ds_dir, "flows", excl)}
    for t in tables:
        if t == "flows":
            continue
        files = sorted(retry_io(lambda t=t: list((ds_dir / t).glob("*.parquet")), what=t))
        log(f"{dataset}/{t}: counting eligible flows in {len(files)} files ...")
        cols[f"eligible_{t}"] = _eligible_totals(files, excl)
    pop_tables = list(tables)
    cache = population_cache or out / f"_population_{dataset}_{'-'.join(pop_tables)}.parquet"
    files = sorted(retry_io(lambda: list((ds_dir / pop_tables[0]).glob("*.parquet")), what="listing"))
    cols["population"], _ = _population(ds_dir, pop_tables, files, excl, cache, log)
    df = pd.DataFrame(cols).fillna(0).astype(np.int64)
    df.loc["ALL (excl. unknown)"] = df.drop(index=[i for i in df.index if i == "unknown"], errors="ignore").sum()
    for c in df.columns[1:]:
        df[f"{c}_share"] = (df[c] / df["all_flows"].where(df["all_flows"] > 0)).round(4)
    out.mkdir(parents=True, exist_ok=True)
    df.to_csv(out / f"eligibility_{dataset}.csv")
    (out / f"eligibility_{dataset}.md").write_text(
        f"# Eligibility: {dataset}\n\nShares are relative to all full flows of the class (flow boundaries differ "
        f"slightly between windows, so shares are approximate).\n\n{_md(df)}\n")
    log(df.to_string())
    return df


def _sample_file(f: Path, cols: list[str], rate: dict[str, float], batch_rows: int = 1_000_000,
                 keep_uids: Any = None) -> pd.DataFrame | None:
    """Sample one table file batch by batch (files can hold 70M+ flows; never load one whole).
    `keep_uids`: restrict to these flow_uid (fixed population shared by several tables)."""
    import pyarrow.compute as pc
    import pyarrow.parquet as pq

    if keep_uids is not None:
        cols = [*cols, "flow_uid"]
    keep = []
    for b in pq.ParquetFile(f).iter_batches(batch_size=batch_rows, columns=cols):
        if keep_uids is not None:
            b = b.filter(pc.is_in(b.column(b.schema.get_field_index("flow_uid")), value_set=keep_uids))
            b = b.drop_columns(["flow_uid"])
            if b.num_rows == 0:
                continue
        t = b.to_pandas()
        if "reached_window" in t:  # the kernel only classifies flows that reached W packets (or FIN/RST)
            t = t[t["reached_window"].astype(bool)].drop(columns=["reached_window"])
        r = t["label"].map(rate).fillna(0.0).to_numpy(dtype=np.float64)
        if not r.any():
            continue
        t, r = t[r > 0], r[r > 0]
        u = _flow_key_hash(t).astype(np.float64) / 2.0**64
        t = t[u < r].copy()
        if len(t):
            t["_key"] = _flow_key_hash(t)
            keep.append(t)
    return pd.concat(keep, ignore_index=True) if keep else None


def prepare(features: Path, dataset: str, table: str, out: Path, benign_cap: int = 600_000,
            attack_cap: int = 150_000, exclude: Sequence[str] | None = None, name: str | None = None,
            population: str | None = None, log: Any = print) -> dict[str, Any]:
    """`population`: another table (e.g. early_w10) whose eligible flows define WHICH flows are kept, so that
    several tables (early_w1/w5/w10, flows) are compared on exactly the same flows."""
    import pyarrow.parquet as pq

    ds_dir = features / dataset
    excl = list(DEFAULT_EXCLUDE.get(dataset, [])) if exclude is None else list(exclude)
    totals = _label_totals(ds_dir, table, excl)
    if not totals:
        raise SystemExit(f"no label counts for table {table} under {ds_dir}/_done (wrong --features/--dataset?)")
    files = sorted(retry_io(lambda: list((ds_dir / table).glob("*.parquet")), what="listing"))
    pop_tables = [t.strip() for t in (population or "").split(",") if t.strip()]
    if pop_tables == [table]:
        pop_tables = []
    pop_uids: dict[str, Any] = {}
    if pop_tables:
        for t in pop_tables:
            if not retry_io((ds_dir / t).is_dir, what=t):
                raise SystemExit(f"population table {t} not found under {ds_dir}")
        cache = out.parent / f"_population_{name or dataset}_{'-'.join(pop_tables)}.parquet"
        totals, pop_uids = _population(ds_dir, pop_tables, files, excl, cache, log)
    elif files and "reached_window" in retry_io(lambda: pq.read_schema(files[0]).names, what=files[0].name):
        log(f"{dataset}/{table}: all flows per label {totals}")
        log("counting flows that reached the window (what the kernel classifies) ...")
        totals = _eligible_totals(files, excl)
    rate = {lab: 0.0 if lab in ATTACK_EXCLUDED else min(1.0, (benign_cap if lab == "benign" else attack_cap) / max(n, 1))
            for lab, n in totals.items()}
    log(f"{dataset}/{table}: label totals {totals}")
    log(f"sampling rates {{label: rate}}: { {k: round(v, 5) for k, v in rate.items()} }")
    parts, skipped = [], 0
    for i, f in enumerate(files, 1):
        if any(re.search(x, f.stem) for x in excl):
            skipped += 1
            continue
        names = retry_io(lambda f=f: pq.read_schema(f).names, what=f.name)
        feats = _feature_columns(names, table)
        cols = ["capture_file", "id_proto", "id_init_addr", "id_init_port", "id_resp_addr", "id_resp_port",
                "first_ts_us", "label"] + (["reached_window"] if "reached_window" in names else []) + feats
        uids = None
        if pop_tables:
            uids = pop_uids.pop(f.name, None)
            if uids is None:
                continue
        t = retry_io(lambda f=f, cols=cols, uids=uids: _sample_file(f, cols, rate, keep_uids=uids), what=f.name)
        if t is not None:
            parts.append(t)
        if i % 200 == 0:
            log(f"  {i}/{len(files)} files")
    if not parts:
        raise SystemExit("nothing sampled")
    df = pd.concat(parts, ignore_index=True)
    n0 = len(df)
    df = df.drop_duplicates("_key").drop(columns=["_key", "id_init_addr", "id_init_port", "id_resp_addr",
                                                  "id_resp_port", "id_proto"])
    n_dups = n0 - len(df)
    feats = [c for c in df.columns if c not in ("capture_file", "first_ts_us", "label")]
    df[feats] = df[feats].astype(np.float32)
    df.insert(0, "dataset", name or dataset)
    df["attack"] = df["label"] != "benign"
    df["split"] = assign_splits(df)
    df = df[df["split"] != "gap"].reset_index(drop=True)
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(out, index=False)
    info = {"dataset": dataset, "table": table, "files": len(files), "files_excluded": skipped,
            "excluded_patterns": excl, "sampled_rows": n0, "duplicates_removed": n_dups,
            "rows": len(df), "by_split_label": {f"{s}/{lab}": int(n) for (s, lab), n
                                                 in df.groupby(["split", "label"]).size().items()},
            "label_totals": totals, "rates": rate, "benign_cap": benign_cap, "attack_cap": attack_cap,
            "population": pop_tables or [table]}
    out.with_suffix(".json").write_text(json.dumps(info, indent=1))
    log(f"wrote {out} ({len(df):,} rows) | {info['by_split_label']}")
    return info


# ============================================================================================ models / metrics
def make_model(kind: str, seed: int = SEED) -> Any:
    import lightgbm as lgb

    if kind == "lgbm":
        return lgb.LGBMClassifier(n_estimators=300, num_leaves=63, learning_rate=0.05, subsample=0.8, subsample_freq=1,
                                  colsample_bytree=0.8, class_weight="balanced", random_state=seed, verbose=-1, n_jobs=-1)
    if kind == "kernel":  # fits the in-kernel budget (<=16 trees, depth <=8)
        return lgb.LGBMClassifier(n_estimators=16, max_depth=8, num_leaves=128, learning_rate=0.3,
                                  class_weight="balanced", random_state=seed, verbose=-1, n_jobs=-1)
    if kind == "rf":
        from sklearn.ensemble import RandomForestClassifier

        return RandomForestClassifier(n_estimators=200, min_samples_leaf=5, class_weight="balanced_subsample",
                                      n_jobs=-1, random_state=seed)
    if kind in ("rf_kernel", "et_kernel"):  # forests within the in-kernel budget (16 trees, depth <= 8)
        from sklearn.ensemble import ExtraTreesClassifier, RandomForestClassifier

        cls = RandomForestClassifier if kind == "rf_kernel" else ExtraTreesClassifier
        return cls(n_estimators=16, max_depth=8, min_samples_leaf=5, class_weight="balanced_subsample", n_jobs=-1,
                   random_state=seed)
    if kind == "logreg":  # needs scaled inputs: signed log1p (counts are heavy-tailed), then standardise
        from sklearn.linear_model import LogisticRegression
        from sklearn.pipeline import make_pipeline
        from sklearn.preprocessing import FunctionTransformer, StandardScaler

        return make_pipeline(FunctionTransformer(_signed_log1p), StandardScaler(),
                             LogisticRegression(class_weight="balanced", max_iter=1000, random_state=seed))
    if kind in ("ftt", "mlp"):  # FT-Transformer / MLP (PyTorch, Kaggle GPU; same inputs and training loop)
        from nids.research.ftt import FTTransformerClassifier

        return FTTransformerClassifier(arch=kind, random_state=seed)
    raise ValueError(kind)


MODELS = ["lgbm", "kernel", "rf", "rf_kernel", "et_kernel", "mlp", "logreg", "ftt"]


def _signed_log1p(X: npt.NDArray[Any]) -> npt.NDArray[Any]:
    return np.asarray(np.sign(X) * np.log1p(np.abs(X)))


def threshold_at_fpr(scores: npt.NDArray[Any], y: npt.NDArray[Any], fpr: float) -> float:
    neg = np.sort(scores[~y])
    if len(neg) == 0:
        return 0.5
    i = min(len(neg) - 1, int(np.ceil((1 - fpr) * len(neg))) - 1)
    return float(neg[max(i, 0)]) + 1e-12


def evaluate(scores: npt.NDArray[Any], y: npt.NDArray[Any], thr: float, labels: npt.NDArray[Any]) -> dict[str, Any]:
    from sklearn.metrics import average_precision_score, roc_auc_score

    pred = scores >= thr
    tp, fp = int((pred & y).sum()), int((pred & ~y).sum())
    fn, tn = int((~pred & y).sum()), int((~pred & ~y).sum())
    both = 0 < y.sum() < len(y)
    out: dict[str, Any] = {
        "n": len(y), "attack_share": float(y.mean()) if len(y) else 0.0,
        "pr_auc": float(average_precision_score(y, scores)) if both else float("nan"),
        "roc_auc": float(roc_auc_score(y, scores)) if both else float("nan"),
        "recall": tp / (tp + fn) if tp + fn else float("nan"), "fpr": fp / (fp + tn) if fp + tn else float("nan"),
        "precision": tp / (tp + fp) if tp + fp else float("nan"),
    }
    out["f1"] = (2 * out["precision"] * out["recall"] / (out["precision"] + out["recall"])
                 if tp else 0.0)
    for fam in sorted(set(FAMILIES) | {str(x) for x in np.unique(labels)} - {"benign"}):
        m = labels == fam  # per-label detection rate at the chosen threshold (every attack label, revision [17])
        if m.sum() >= 20:
            out[f"recall_{fam}"] = float(pred[m].mean())
    for lab in np.unique(labels):  # mean attack score per test label: shows inversions (benign scored above attacks)
        m = labels == lab
        if m.sum() >= 20:
            out[f"score_{lab}"] = float(scores[m].mean())
    return out


def _xy(df: pd.DataFrame, feats: list[str]) -> tuple[npt.NDArray[np.float32], npt.NDArray[np.bool_]]:
    return df[feats].to_numpy(dtype=np.float32), df["attack"].to_numpy(dtype=bool)


def _cap(df: pd.DataFrame, n: int, seed: int) -> pd.DataFrame:
    return df if len(df) <= n else df.sample(n=n, random_state=seed)


def fit_and_score(train: pd.DataFrame, tests: dict[str, pd.DataFrame], feats: list[str], kind: str, seed: int,
                  target_fpr: float, sample_weight: npt.NDArray[Any] | None = None,
                  transform: Any = None) -> tuple[Any, dict[str, dict[str, Any]]]:
    """Fit on `train` (85% fit / 15% validation for the threshold: a random sample of the training period), score
    each test set."""
    rng = np.random.default_rng(seed)
    is_val = rng.random(len(train)) < 0.15
    tr, va = train[~is_val], train[is_val]
    Xtr, ytr = _xy(tr, feats)
    Xva, yva = _xy(va, feats)
    if transform is not None:
        Xtr, Xva = transform(Xtr, tr), transform(Xva, va)
    m = make_model(kind, seed)
    if sample_weight is None:
        m.fit(Xtr, ytr)
    else:
        m.fit(Xtr, ytr, sample_weight=sample_weight[~is_val])
    thr = threshold_at_fpr(m.predict_proba(Xva)[:, 1], yva, target_fpr)
    res = {}
    for name, te in tests.items():
        Xte, yte = _xy(te, feats)
        if transform is not None:
            Xte = transform(Xte, te)
        res[name] = evaluate(m.predict_proba(Xte)[:, 1], yte, thr, te["label"].to_numpy())
        res[name]["threshold"] = thr
    return m, res


# ============================================================================================ experiments
def ks_stat(a: npt.NDArray[Any], b: npt.NDArray[Any]) -> float:
    if len(a) == 0 or len(b) == 0:
        return float("nan")
    a, b = np.sort(a), np.sort(b)
    grid = np.concatenate([a, b])
    return float(np.max(np.abs(np.searchsorted(a, grid, "right") / len(a) - np.searchsorted(b, grid, "right") / len(b))))


def feature_groups(feats: list[str], table: str) -> dict[str, list[str]]:
    if table.startswith("early_w"):
        return {g: [f for f in fs if f in feats] for g, fs in EARLY_GROUPS.items()}
    return {g: [f for f in feats if re.search(p, f)] for g, p in FLOW_GROUP_PATTERNS.items()}


def benign_quantile_transform(ref: dict[str, pd.DataFrame], feats: list[str], q: int = 1000) -> Any:
    """Per-dataset feature -> empirical CDF of that dataset's BENIGN training traffic (no attack labels of the
    target are used: benign traffic is what an operator observes before deployment)."""
    grids = {}
    for ds, df in ref.items():
        b = df[(df["split"] == "train") & (~df["attack"])][feats].to_numpy(dtype=np.float64)
        grids[ds] = np.quantile(b, np.linspace(0, 1, q), axis=0) if len(b) else None

    def tf(X: npt.NDArray[Any], frame: pd.DataFrame) -> npt.NDArray[np.float32]:
        out = np.empty_like(X, dtype=np.float32)
        for ds in frame["dataset"].unique():
            m = (frame["dataset"] == ds).to_numpy()
            g = grids.get(ds)
            for j in range(X.shape[1]):
                col = X[m, j]
                out[m, j] = (np.searchsorted(g[:, j], col, "right") / g.shape[0]) if g is not None else col
        return out

    return tf


def run(inputs: Sequence[Path], out: Path, table: str, models: Sequence[str] = ("lgbm", "kernel"),
        seeds: Sequence[int] = (SEED,), target_fpr: float = 0.01, max_train: int = 400_000, max_test: int = 300_000,
        drop_groups: Sequence[str] = (), log: Any = print) -> dict[str, Any]:
    t0 = time.time()
    out.mkdir(parents=True, exist_ok=True)
    data = {}
    for p in inputs:
        df = pd.read_parquet(p)
        data[str(df["dataset"].iloc[0])] = df
    names = sorted(data)
    if len(names) < 2:
        raise SystemExit("need at least 2 prepared datasets")
    feats = sorted(set.intersection(*[set(c for c in d.columns if c not in ID_COLS) for d in data.values()]))
    if drop_groups:  # e.g. a shortcut-free model: run the whole battery without these feature groups
        groups = feature_groups(feats, table)
        unknown = set(drop_groups) - set(groups)
        if unknown:
            raise SystemExit(f"unknown feature groups {sorted(unknown)}; known: {sorted(groups)}")
        gone = {f for g in drop_groups for f in groups[g]}
        feats = [f for f in feats if f not in gone]
        log(f"dropped groups {list(drop_groups)}: {sorted(gone)}")
    log(f"datasets {names} | {len(feats)} shared features | table {table}")
    train = {n: _cap(d[d["split"] == "train"], max_train, SEED) for n, d in data.items()}
    test = {n: _cap(d[d["split"] == "test"], max_test, SEED) for n, d in data.items()}
    rows: list[dict[str, Any]] = []

    def record(exp: str, train_name: str, res: dict[str, dict[str, Any]], **extra: Any) -> None:
        for te_name, r in res.items():
            rows.append({"experiment": exp, "train": train_name, "test": te_name, **extra, **r})

    # E1 transfer matrix and E2 leave-one-dataset-out
    for kind in models:
        for seed in seeds:
            for a in names:
                _, res = fit_and_score(train[a], test, feats, kind, seed, target_fpr)
                record("E1_matrix", a, res, model=kind, seed=seed, features="all")
            for b in names:
                src = pd.concat([train[x] for x in names if x != b], ignore_index=True)
                _, res = fit_and_score(src, {b: test[b]}, feats, kind, seed, target_fpr)
                record("E2_lodo", "+".join(x for x in names if x != b), res, model=kind, seed=seed, features="all")
        log(f"E1/E2 done for {kind} ({time.time() - t0:.0f}s)")

    # E3 attribution: mean |TreeSHAP| (LightGBM pred_contrib) per training dataset
    imp = {}
    for a in names:
        m, _ = fit_and_score(train[a], {}, feats, "lgbm", SEED, target_fpr)
        X = _cap(train[a], 20_000, SEED)[feats].to_numpy(dtype=np.float32)
        contrib = m.booster_.predict(X, pred_contrib=True)  # TreeSHAP values (+ bias column)
        imp[a] = np.abs(np.asarray(contrib)[:, :-1]).mean(axis=0)
    imp_df = pd.DataFrame(imp, index=feats)
    imp_df.to_csv(out / "E3_importance.csv")
    rank_corr = imp_df.rank(ascending=False).corr(method="spearman")
    rank_corr.to_csv(out / "E3_importance_rank_corr.csv")

    # E4 dataset identifiability: predict the DATASET from same-class flows (all features, then each feature alone)
    from sklearn.metrics import balanced_accuracy_score

    ident = []
    for cls_name, cls in (("benign", False), ("attack", True)):
        parts = [_cap(train[n][train[n]["attack"] == cls], 50_000, SEED) for n in names]
        pool = pd.concat([p for p in parts if len(p)], ignore_index=True)
        if pool["dataset"].nunique() < 2:
            continue
        rng = np.random.default_rng(SEED)
        msk = rng.random(len(pool)) < 0.7
        ydom = pool["dataset"].to_numpy()

        def dom_acc(cols: list[str], pool: pd.DataFrame = pool, msk: npt.NDArray[Any] = msk,
                    ydom: npt.NDArray[Any] = ydom) -> float:
            import lightgbm as lgb

            c = lgb.LGBMClassifier(n_estimators=100, num_leaves=31, class_weight="balanced", random_state=SEED,
                                   verbose=-1, n_jobs=-1)
            X = pool[cols].to_numpy(dtype=np.float32)
            c.fit(X[msk], ydom[msk])
            return float(balanced_accuracy_score(ydom[~msk], c.predict(X[~msk])))

        ident.append({"class": cls_name, "feature": "ALL", "dataset_balanced_acc": dom_acc(feats),
                      "chance": 1 / pool["dataset"].nunique()})
        for f in feats:
            ident.append({"class": cls_name, "feature": f, "dataset_balanced_acc": dom_acc([f]),
                          "chance": 1 / pool["dataset"].nunique()})
    ident_df = pd.DataFrame(ident)
    ident_df.to_csv(out / "E4_dataset_identifiability.csv", index=False)
    log(f"E3/E4 done ({time.time() - t0:.0f}s)")

    # E5 shift: KS per feature between dataset pairs, per class
    shift = []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            for cls_name, cls in (("benign", False), ("attack", True)):
                da = train[a][train[a]["attack"] == cls]
                db = train[b][train[b]["attack"] == cls]
                for f in feats:
                    shift.append({"pair": f"{a}|{b}", "class": cls_name, "feature": f,
                                  "ks": ks_stat(da[f].to_numpy(), db[f].to_numpy())})
    pd.DataFrame(shift).to_csv(out / "E5_shift_ks.csv", index=False)

    # E6 ablation of feature groups (lgbm, every seed: cross-dataset results vary a lot between seeds)
    for g, cols in feature_groups(feats, table).items():
        keep = [f for f in feats if f not in set(cols)]
        if not cols or not keep:
            continue
        for a in names:
            for seed in seeds:
                _, res = fit_and_score(train[a], test, keep, "lgbm", seed, target_fpr)
                record("E6_ablation", a, res, model="lgbm", seed=seed, features=f"-{g}")
    log(f"E5/E6 done ({time.time() - t0:.0f}s)")

    # E7 domain adaptation (lgbm, every seed); target labels are never used
    tf = benign_quantile_transform(data, feats)
    worst_dom = (ident_df[(ident_df["feature"] != "ALL") & (ident_df["class"] == "benign")]
                 .sort_values("dataset_balanced_acc", ascending=False)["feature"].head(max(1, len(feats) // 4)).tolist())
    invariant = [f for f in feats if f not in worst_dom]
    for seed in seeds:  # E7 for every seed as well
        for a in names:
            others = {b: test[b] for b in names if b != a}
            _, res = fit_and_score(train[a], others, feats, "lgbm", seed, target_fpr, transform=tf)
            record("E7_da", a, res, model="lgbm", seed=seed, features="all", method="benign_quantile_norm")
            _, res = fit_and_score(train[a], others, invariant, "lgbm", seed, target_fpr)
            record("E7_da", a, res, model="lgbm", seed=seed, features="invariant", method="drop_domain_predictive",
                   dropped="|".join(worst_dom))
            for b in others:  # importance weighting towards each target (unlabelled target features only)
                import lightgbm as lgb

                src = train[a]
                tgt = _cap(test[b], len(src), SEED)
                Xd = np.vstack([src[feats].to_numpy(np.float32), tgt[feats].to_numpy(np.float32)])
                yd = np.r_[np.zeros(len(src)), np.ones(len(tgt))]
                dc = lgb.LGBMClassifier(n_estimators=100, num_leaves=31, random_state=SEED, verbose=-1, n_jobs=-1).fit(Xd, yd)
                pt = np.clip(dc.predict_proba(src[feats].to_numpy(np.float32))[:, 1], 1e-3, 1 - 1e-3)
                w = np.clip(pt / (1 - pt) * len(src) / len(tgt), 0.05, 20.0)
                _, res = fit_and_score(src, {b: test[b]}, feats, "lgbm", seed, target_fpr, sample_weight=w)
                record("E7_da", a, res, model="lgbm", seed=seed, features="all", method="importance_weighting")
    res_df = pd.DataFrame(rows)
    res_df.to_csv(out / "results.csv", index=False)
    write_report(out, res_df, imp_df, rank_corr, ident_df, names, table, target_fpr)
    log(f"all done in {(time.time() - t0) / 60:.1f} min -> {out / 'report.md'}")
    return {"rows": len(res_df), "seconds": time.time() - t0}


def compare(inputs: Sequence[Path], out: Path, table: str, models: Sequence[str], seeds: Sequence[int],
            groups: Sequence[str] = ("os_fingerprint", "port", "flags", "size"), target_fpr: float = 0.01,
            max_train: int = 400_000, max_test: int = 300_000, shared_families: bool = False,
            test_inputs: Sequence[Path] = (), lodo: bool = True, log: Any = print) -> pd.DataFrame:
    """Model-family comparison: E1 matrix, E2 leave-one-dataset-out and the E6 ablation of `groups`, each run WITH
    THE MODEL ITSELF (``run`` ablates with LightGBM only). Rows are appended per (model, seed) to results.csv, so an
    interrupted run resumes where it stopped.

    Revision options:

    * ``shared_families`` (E15): additionally, for every ordered pair (A, B) train on A's benign flows plus only
      those attack flows whose label also occurs in B, and test on B's benign flows plus only those attack labels
      (labels shared by both datasets). Separates network shift from attack-composition shift. Rows
      ``E15_family`` with ``families`` = the shared labels; pairs without a shared label are skipped.
    * ``test_inputs`` (E14): test tables of ANOTHER population of the same datasets (e.g. train on the fixed
      population, test on the naturally eligible one). All test rows then come from the test split of these tables
      (E1 and E6 rows as usual, ``test_population`` = "alt"). A cross-dataset model never sees B's flows, so B's
      whole alt test split is used; for the in-domain row (A to A) the alt test flows that also occur anywhere in
      A's training-population table (same capture and start time) are removed, so no flow is both trained on and
      tested; if nothing of both classes is left, the in-domain row is skipped."""
    out.mkdir(parents=True, exist_ok=True)
    data = {}
    for p in inputs:
        df = pd.read_parquet(p)
        data[str(df["dataset"].iloc[0])] = df
    names = sorted(data)
    feats = sorted(set.intersection(*[set(c for c in d.columns if c not in ID_COLS) for d in data.values()]))
    fg = feature_groups(feats, table)
    groups = [g for g in groups if fg.get(g)]
    train = {n: _cap(d[d["split"] == "train"], max_train, SEED) for n, d in data.items()}
    test = {n: _cap(d[d["split"] == "test"], max_test, SEED) for n, d in data.items()}
    in_domain_test: dict[str, pd.DataFrame] = {}
    if test_inputs:
        alt = {}
        for p in test_inputs:
            df = pd.read_parquet(p)
            alt[str(df["dataset"].iloc[0])] = df
        if sorted(alt) != names:
            raise SystemExit(f"test_inputs datasets {sorted(alt)} != inputs {names}")
        missing = set(feats) - set.intersection(*[set(d.columns) for d in alt.values()])
        if missing:
            raise SystemExit(f"test_inputs lack features {sorted(missing)}")
        test = {}
        for n, d in alt.items():
            te = d[d["split"] == "test"]
            test[n] = _cap(te, max_test, SEED)
            if test[n]["attack"].nunique() < 2:
                raise SystemExit(f"{n}: alt test set does not hold both classes")
            seen = pd.MultiIndex.from_frame(data[n][["capture_file", "first_ts_us"]])  # ALL rows of the train table
            keep = ~pd.MultiIndex.from_frame(te[["capture_file", "first_ts_us"]]).isin(seen)
            clean = _cap(te[keep], max_test, SEED)
            if not clean.empty and clean["attack"].nunique() == 2:
                in_domain_test[n] = clean
            log(f"{n}: alt test {len(te)} rows; in-domain: {int((~keep).sum())} removed (also in the training "
                f"population table){'' if n in in_domain_test else ', in-domain row skipped'}")
    path = out / "results.csv"
    done = (set(map(tuple, pd.read_csv(path)[["model", "seed"]].drop_duplicates().to_numpy().tolist()))
            if path.exists() else set())
    for kind in models:
        for seed in seeds:
            if (kind, seed) in done:
                continue
            t0 = time.time()
            rows: list[dict[str, Any]] = []
            for a in names:
                for fset, cols in [("all", feats)] + [(f"-{g}", [f for f in feats if f not in set(fg[g])])
                                                     for g in groups]:
                    tests = test
                    if test_inputs:  # in-domain only on flows disjoint from the training-population table
                        tests = {b: t for b, t in test.items() if b != a}
                        if a in in_domain_test:
                            tests[a] = in_domain_test[a]
                    _, res = fit_and_score(train[a], tests, cols, kind, seed, target_fpr)
                    exp = "E1_matrix" if fset == "all" else "E6_ablation"
                    rows += [{"experiment": exp, "train": a, "test": b, "model": kind, "seed": seed,
                              "features": fset, **r} for b, r in res.items()]
            for b in names if lodo else []:
                src = pd.concat([train[x] for x in names if x != b], ignore_index=True)
                _, res = fit_and_score(src, {b: test[b]}, feats, kind, seed, target_fpr)
                rows += [{"experiment": "E2_lodo", "train": "+".join(x for x in names if x != b), "test": b,
                          "model": kind, "seed": seed, "features": "all", **res[b]}]
            if shared_families:
                for a in names:
                    for b in names:
                        if a == b:
                            continue
                        shared = sorted(set(train[a].loc[train[a]["attack"], "label"])
                                         & set(test[b].loc[test[b]["attack"], "label"]))
                        if not shared:
                            continue
                        tr = train[a][~train[a]["attack"] | train[a]["label"].isin(shared)]
                        te = test[b][~test[b]["attack"] | test[b]["label"].isin(shared)]
                        _, res = fit_and_score(tr, {b: te}, feats, kind, seed, target_fpr)
                        rows.append({"experiment": "E15_family", "train": a, "test": b, "model": kind, "seed": seed,
                                     "features": "all", "families": "+".join(shared), **res[b]})
            new = pd.DataFrame(rows)
            if test_inputs:
                new["test_population"] = "alt"
            new.to_csv(path, mode="a", header=not path.exists(), index=False)
            cross = new[(new.experiment == "E1_matrix") & (new.train != new.test)]
            log(f"{table} {kind} seed {seed}: cross ROC-AUC "
                + ", ".join(f"{fs} {g.roc_auc.mean():.3f}" for fs, g in cross.groupby("features"))
                + f" ({time.time() - t0:.0f}s)")
    return pd.read_csv(path)


def calibrate(inputs: Sequence[Path], out: Path, table: str, models: Sequence[str] = ("lgbm", "kernel"),
              seeds: Sequence[int] = (SEED,), n_cal: Sequence[int] = (100, 1000, 10000),
              contamination: Sequence[float] = (0.01, 0.05), n_aug: Sequence[int] = (1000, 10000),
              target_fpr: float = 0.01, max_train: int = 400_000, max_test: int = 300_000,
              in_domain: bool = False, aug_contamination: Sequence[float] = (),
              aug_weight_total: float | None = None, log: Any = print) -> pd.DataFrame:
    """E8, target-side adaptation with unlabelled or benign-only target traffic (no target attack labels).

    For every source A, target B != A, model and seed the source model is trained as in E1 and evaluated on B's test
    set (the later 25% of each capture) with these operating points / models:

    * ``source``: threshold at ``target_fpr`` on the SOURCE validation data (= E1).
    * ``benign``: threshold at ``target_fpr`` on ``n`` benign flows of B's TRAINING period (an operator records a
      clean capture before deployment). n in ``n_cal``.
    * ``contaminated``: the same with a fraction ``c`` of B's training-period ATTACK flows hidden in the calibration
      sample (the capture is not known to be clean). n = max(n_cal), c in ``contamination``.
    * ``augment``: the model is retrained on A plus ``n`` benign flows of B's training period (labelled benign), and
      thresholded either on the source validation data (``augment_source``) or on a disjoint benign sample of B's
      training period (``augment_benign``, up to max(n_cal) flows). n in ``n_aug``.

    With ``in_domain`` each target is also trained and tested on itself (method ``in_domain``, train == test).

    Revision additions (rows carry the same columns):

    * ``augment_contaminated``: like ``augment_benign`` but a fraction ``c`` of the ``n`` augmentation flows are B's
      training-period ATTACK flows labelled benign (an unclean benign capture). c in ``aug_contamination``.
    * ``augment_weighted``: like ``augment_benign`` with the augmentation flows weighted so that their weights sum to
      ``aug_weight_total`` (source flows keep weight 1): separates "more target flows" from "more target weight".

    Disjointness is asserted, not assumed: augmentation, calibration and test flows of B are disjoint row sets.

    Calibration and augmentation flows come from B's training split only, never from its test split; the sample
    actually used is recorded in ``n_used`` (``n_adapt`` is the requested size; ``n`` is the test-set size). Rows are
    appended per (model, seed) to calibrate.csv (resumable)."""
    out.mkdir(parents=True, exist_ok=True)
    data = {}
    for p in inputs:
        df = pd.read_parquet(p)
        data[str(df["dataset"].iloc[0])] = df
    names = sorted(data)
    if len(names) < 2:
        raise SystemExit("need at least 2 prepared datasets")
    feats = sorted(set.intersection(*[set(c for c in d.columns if c not in ID_COLS) for d in data.values()]))
    train = {n: _cap(d[d["split"] == "train"], max_train, SEED) for n, d in data.items()}
    test = {n: _cap(d[d["split"] == "test"], max_test, SEED) for n, d in data.items()}
    path = out / "calibrate.csv"
    done = (set(map(tuple, pd.read_csv(path)[["model", "seed"]].drop_duplicates().to_numpy().tolist()))
            if path.exists() else set())
    n_max = max(n_cal)
    for kind in models:
        for seed in seeds:
            if (kind, seed) in done:
                continue
            t0 = time.time()
            rows: list[dict[str, Any]] = []
            for b in names:
                rng = np.random.default_rng([seed, names.index(b)])
                pool_b = train[b][~train[b]["attack"]]
                pool_b = pool_b.iloc[rng.permutation(len(pool_b))]  # benign of B's training period, shuffled
                pool_a = train[b][train[b]["attack"]]
                pool_a = pool_a.iloc[rng.permutation(len(pool_a))]
                Xte, yte = _xy(test[b], feats)
                lab = test[b]["label"].to_numpy()
                if in_domain:
                    m0, res0 = fit_and_score(train[b], {b: test[b]}, feats, kind, seed, target_fpr)
                    rows.append({"experiment": "E8_calibrate", "train": b, "test": b, "model": kind, "seed": seed,
                                 "method": "in_domain", **res0[b], "n_adapt": 0, "contamination": 0.0, "n_used": 0})

                for a in names:
                    if a == b:
                        continue
                    base = {"experiment": "E8_calibrate", "train": a, "test": b, "model": kind, "seed": seed}

                    def rec(method: str, scores: Any, thr: float, base: dict[str, Any] = base, y: Any = yte,
                            lab: Any = lab, out_rows: list[dict[str, Any]] = rows, **extra: Any) -> None:
                        out_rows.append({**base, "method": method, "threshold": thr,
                                         **evaluate(scores, y, thr, lab), **extra})
                    m, res = fit_and_score(train[a], {b: test[b]}, feats, kind, seed, target_fpr)
                    src_thr = res[b]["threshold"]
                    sc = m.predict_proba(Xte)[:, 1]
                    rec("source", sc, src_thr, n_adapt=0, contamination=0.0, n_used=0)
                    for n in n_cal:
                        cal = pool_b.iloc[:n]
                        s_cal = m.predict_proba(_xy(cal, feats)[0])[:, 1]
                        rec("benign", sc, threshold_at_fpr(s_cal, np.zeros(len(cal), bool), target_fpr),
                            n_adapt=n, contamination=0.0, n_used=len(cal))
                    for c in contamination:
                        k = int(round(c * n_max))
                        cal = pd.concat([pool_b.iloc[:n_max - k], pool_a.iloc[:k]])
                        s_cal = m.predict_proba(_xy(cal, feats)[0])[:, 1]
                        rec("contaminated", sc, threshold_at_fpr(s_cal, np.zeros(len(cal), bool), target_fpr),
                            n_adapt=n_max, contamination=c, n_used=len(cal))
                    for n in n_aug:
                        aug, rest = pool_b.iloc[:n], pool_b.iloc[n:n + n_max]
                        _assert_disjoint(aug, rest, test[b])
                        m2, res2 = fit_and_score(pd.concat([train[a], aug], ignore_index=True), {b: test[b]}, feats,
                                                 kind, seed, target_fpr)
                        sc2, thr2 = m2.predict_proba(Xte)[:, 1], res2[b]["threshold"]
                        rec("augment_source", sc2, thr2, n_adapt=n, contamination=0.0, n_used=len(aug))
                        if len(rest):
                            s_cal = m2.predict_proba(_xy(rest, feats)[0])[:, 1]
                            rec("augment_benign", sc2,
                                threshold_at_fpr(s_cal, np.zeros(len(rest), bool), target_fpr),
                                n_adapt=n, contamination=0.0, n_used=len(aug), n_cal_used=len(rest))
                        if not len(rest):
                            continue
                        for c in aug_contamination:
                            k = int(round(c * n))
                            dirty = pd.concat([pool_b.iloc[:n - k], pool_a.iloc[:k].assign(attack=False)])
                            _assert_disjoint(dirty, rest, test[b])
                            m3, _ = fit_and_score(pd.concat([train[a], dirty], ignore_index=True), {}, feats, kind,
                                                  seed, target_fpr)
                            s_cal = m3.predict_proba(_xy(rest, feats)[0])[:, 1]
                            rec("augment_contaminated", m3.predict_proba(Xte)[:, 1],
                                threshold_at_fpr(s_cal, np.zeros(len(rest), bool), target_fpr), n_adapt=n,
                                contamination=c, n_used=len(dirty), n_cal_used=len(rest), n_attack_in_aug=k)
                        if aug_weight_total:
                            w = np.r_[np.ones(len(train[a])), np.full(len(aug), aug_weight_total / len(aug))]
                            m4, _ = fit_and_score(pd.concat([train[a], aug], ignore_index=True), {}, feats, kind,
                                                  seed, target_fpr, sample_weight=w)
                            s_cal = m4.predict_proba(_xy(rest, feats)[0])[:, 1]
                            rec("augment_weighted", m4.predict_proba(Xte)[:, 1],
                                threshold_at_fpr(s_cal, np.zeros(len(rest), bool), target_fpr), n_adapt=n,
                                contamination=0.0, n_used=len(aug), n_cal_used=len(rest),
                                aug_weight_total=aug_weight_total)
            new = pd.DataFrame(rows)
            new.to_csv(path, mode="a", header=not path.exists(), index=False)
            g = new.groupby(["method", "n_adapt", "contamination"])[["roc_auc", "recall", "fpr"]].mean()
            log(f"{table} {kind} seed {seed} ({time.time() - t0:.0f}s)\n{g.round(3).to_string()}")
    return pd.read_csv(path)


def chrono_split(df: pd.DataFrame, train_frac: float = 0.70, gap_frac: float = 0.05) -> pd.Series:
    """Strictly chronological split per capture ACROSS labels (revision E11): unlike ``assign_splits`` (per capture
    and label), every training flow of a capture precedes every test flow of that capture, whatever its label."""
    rank = df.groupby("capture_file")["first_ts_us"].rank(method="first", pct=True)
    return pd.Series(np.where(rank <= train_frac, "train", np.where(rank > train_frac + gap_frac, "test", "gap")),
                     index=df.index)


def _assert_disjoint(*frames: pd.DataFrame) -> None:
    """Row sets drawn from one prepared table (index = row id) must not share a row. Train and test frames keep the
    prepared table's index, so this also guards against a calibration/augmentation sample touching the test split."""
    seen: set[Any] = set()
    for f in frames:
        idx = set(f.index)
        if seen & idx:
            raise AssertionError(f"overlapping samples: {len(seen & idx)} shared rows")
        seen |= idx


def _robust_z_model(X: npt.NDArray[Any]) -> tuple[npt.NDArray[Any], npt.NDArray[Any]]:
    L = _signed_log1p(X.astype(np.float64))
    med = np.median(L, axis=0)
    mad = 1.4826 * np.median(np.abs(L - med), axis=0)
    return med, np.where(mad > 0, mad, 1.0)


def _robust_z_score(X: npt.NDArray[Any], med: npt.NDArray[Any], mad: npt.NDArray[Any]) -> npt.NDArray[Any]:
    """Mean absolute robust z-score (signed log1p features, median/MAD of the target benign flows, clipped at 10)."""
    return np.asarray(np.minimum(np.abs((_signed_log1p(X.astype(np.float64)) - med) / mad), 10.0).mean(axis=1))


def scores(inputs: Sequence[Path], out: Path, table: str, models: Sequence[str] = ("lgbm",),
           seeds: Sequence[int] = (SEED,), n_aug: int = 10_000, n_cal: int = 8_000, target_fpr: float = 0.01,
           max_train: int = 400_000, max_test: int = 300_000, baselines: bool = True,
           groups: Sequence[str] = (), chrono: bool = False, log: Any = print) -> dict[str, Any]:
    """Save per-flow TEST scores so that operating-point, ensemble, family and bootstrap analyses run offline.

    For every target B and seed: B's training-period benign flows are shuffled exactly as in ``calibrate`` and split
    into ``n_aug`` augmentation and the next ``n_cal`` calibration flows (common budget for every target; asserted
    disjoint from each other and from B's test split). For every source A != B and model the file gets

    * ``{model}|{A}|{seed}|src``  the source model of E1 (identical training data, seed and validation split);
    * ``{model}|{A}|{seed}|aug``  the source model retrained with the augmentation flows;

    and, independent of the source (equal target budget: trained on the same ``n_aug`` flows),

    * ``iforest|-|{seed}|tb``  Isolation Forest on signed-log1p features;
    * ``robustz|-|{seed}|tb``  mean absolute robust z-score (median/MAD), deterministic (one column per seed only for
      a uniform layout).

    Thresholds go to ``thresholds.json``: ``src`` (1% FPR on the source validation sample), ``cal`` (1% FPR on the
    calibration flows) for every column. One ``scores_{B}.parquet`` per target with capture_file, first_ts_us, label
    and attack, so that ROC-AUC at any FPR, partial AUC, family-restricted AUC, seed ensembles and capture-level
    bootstrap can be computed without retraining. Resumable per (target, seed).

    Revision options:

    * ``groups`` (E13): also ``{model}|{A}|{seed}|src-{g}``, the source model trained without feature group g, for
      paired (capture-level bootstrap) comparisons of ablations on identical test flows.
    * ``chrono`` (E11): the TARGET is re-split strictly chronologically per capture across all labels (earliest 70%
      of each capture's flows -> adaptation pool, next 5% dropped, last 25% -> test), so every augmentation and
      calibration flow precedes every test flow of its capture. Sources keep their usual training split."""
    out.mkdir(parents=True, exist_ok=True)
    data = {}
    for p in inputs:
        df = pd.read_parquet(p)
        data[str(df["dataset"].iloc[0])] = df
    names = sorted(data)
    feats = sorted(set.intersection(*[set(c for c in d.columns if c not in ID_COLS) for d in data.values()]))
    train = {n: _cap(d[d["split"] == "train"], max_train, SEED) for n, d in data.items()}
    test = {n: _cap(d[d["split"] == "test"], max_test, SEED) for n, d in data.items()}
    tgt_train, tgt_test = train, test
    if chrono:
        tgt_train, tgt_test = {}, {}
        for n, d in data.items():
            cs = chrono_split(d)
            tgt_train[n] = _cap(d[cs == "train"], max_train, SEED)
            tgt_test[n] = _cap(d[cs == "test"], max_test, SEED)
    fg = feature_groups(feats, table)
    groups = [g for g in groups if fg.get(g)]
    thr_path = out / "thresholds.json"
    thr: dict[str, dict[str, float]] = json.loads(thr_path.read_text()) if thr_path.exists() else {}
    budget: dict[str, Any] = {}
    for b in names:
        path = out / f"scores_{b}.parquet"
        frame = (pd.read_parquet(path) if path.exists() else
                 tgt_test[b][["capture_file", "first_ts_us", "label", "attack"]].reset_index(drop=True))
        Xte = _xy(tgt_test[b], feats)[0]
        for seed in seeds:
            if any(c.split("|")[2] == str(seed) for c in frame.columns if c.count("|") == 3):
                continue
            t0 = time.time()
            rng = np.random.default_rng([seed, names.index(b)])
            pool_b = tgt_train[b][~tgt_train[b]["attack"]]
            pool_b = pool_b.iloc[rng.permutation(len(pool_b))]
            if len(pool_b) < n_aug + n_cal:
                raise SystemExit(f"{b}: {len(pool_b)} training-period benign flows < n_aug + n_cal = {n_aug + n_cal}")
            aug, cal = pool_b.iloc[:n_aug], pool_b.iloc[n_aug:n_aug + n_cal]
            _assert_disjoint(aug, cal, tgt_test[b])
            if chrono:  # every adaptation flow precedes every test flow of its capture
                last = pd.concat([aug, cal]).groupby("capture_file")["first_ts_us"].max()
                first = tgt_test[b].groupby("capture_file")["first_ts_us"].min()
                common = last.index.intersection(first.index)
                if (last[common] > first[common]).any():
                    raise AssertionError(f"{b}: adaptation flow after a test flow of the same capture")
            budget[b] = {"train_benign_available": len(pool_b), "n_aug": len(aug), "n_cal": len(cal)}
            Xcal = _xy(cal, feats)[0]
            cols: dict[str, npt.NDArray[np.float32]] = {}

            def put(name: str, s_te: Any, s_cal: Any, src_thr: float = float("nan"),
                    cols: dict[str, Any] = cols, b: str = b) -> None:
                cols[name] = np.asarray(s_te, dtype=np.float32)
                s_cal = np.asarray(s_cal)
                thr[f"{b}::{name}"] = {"src": src_thr,
                                       "cal": threshold_at_fpr(s_cal, np.zeros(len(s_cal), bool), target_fpr)}
            for kind in models:
                for a in names:
                    if a == b:
                        continue
                    m, res = fit_and_score(train[a], {b: tgt_test[b]}, feats, kind, seed, target_fpr)
                    put(f"{kind}|{a}|{seed}|src", m.predict_proba(Xte)[:, 1], m.predict_proba(Xcal)[:, 1],
                        res[b]["threshold"])
                    for g in groups:
                        cols_g = [f for f in feats if f not in set(fg[g])]
                        mg, resg = fit_and_score(train[a], {b: tgt_test[b]}, cols_g, kind, seed, target_fpr)
                        put(f"{kind}|{a}|{seed}|src-{g}", mg.predict_proba(_xy(tgt_test[b], cols_g)[0])[:, 1],
                            mg.predict_proba(_xy(cal, cols_g)[0])[:, 1], resg[b]["threshold"])
                    m2, _ = fit_and_score(pd.concat([train[a], aug], ignore_index=True), {}, feats, kind, seed,
                                          target_fpr)
                    put(f"{kind}|{a}|{seed}|aug", m2.predict_proba(Xte)[:, 1], m2.predict_proba(Xcal)[:, 1])
            if baselines:
                from sklearn.ensemble import IsolationForest

                Xa = _xy(aug, feats)[0]
                iso = IsolationForest(n_estimators=200, random_state=seed, n_jobs=-1).fit(_signed_log1p(Xa))
                put(f"iforest|-|{seed}|tb", -iso.score_samples(_signed_log1p(Xte)),
                    -iso.score_samples(_signed_log1p(Xcal)))
                med, mad = _robust_z_model(Xa)
                put(f"robustz|-|{seed}|tb", _robust_z_score(Xte, med, mad), _robust_z_score(Xcal, med, mad))
            frame = pd.concat([frame, pd.DataFrame(cols)], axis=1)
            tmp = path.with_suffix(".tmp")
            frame.to_parquet(tmp, index=False)
            tmp.replace(path)
            thr_path.write_text(json.dumps(thr, indent=0))
            log(f"{table} scores {b} seed {seed}: {len(cols)} columns ({time.time() - t0:.0f}s)")
    (out / "budget.json").write_text(json.dumps(budget, indent=1))
    return budget


def split_manifest(inputs: Sequence[Path], out: Path, log: Any = print) -> pd.DataFrame:
    """Leakage audit of prepared tables: split sizes per label, exact duplicate rows across splits (same features,
    label and capture), and the temporal guarantee of the per-(capture, label) split: how many training flows start
    after the first test flow of ANOTHER label in the same capture (allowed by design, reported here)."""
    rows = []
    for p in inputs:
        df = pd.read_parquet(p)
        ds = str(df["dataset"].iloc[0])
        feats = [c for c in df.columns if c not in ID_COLS]
        tr, te = df[df["split"] == "train"], df[df["split"] == "test"]
        key = feats + ["capture_file", "label"]
        dup = tr[key].merge(te[key].drop_duplicates(), on=key, how="inner")
        dup_t = tr[key + ["first_ts_us"]].merge(te[key + ["first_ts_us"]], on=key + ["first_ts_us"], how="inner")
        first_test = te.groupby("capture_file")["first_ts_us"].min()
        last_train_same = tr.groupby(["capture_file", "label"])["first_ts_us"].max()
        first_test_same = te.groupby(["capture_file", "label"])["first_ts_us"].min()
        same = (last_train_same < first_test_same.reindex(last_train_same.index)).dropna()
        later = (tr["first_ts_us"].to_numpy() > tr["capture_file"].map(first_test).to_numpy()).sum()
        rows.append({"dataset": ds, "table": p.stem, "train": len(tr), "test": len(te),
                     "train_benign": int((~tr["attack"]).sum()), "test_benign": int((~te["attack"]).sum()),
                     "captures": df["capture_file"].nunique(),
                     "captures_in_test": te["capture_file"].nunique(),
                     "within_label_temporal_order_ok": bool(same.all()),
                     "train_after_first_test_of_capture": int(later),
                     "train_rows_with_identical_test_features": len(dup),
                     "train_test_identical_incl_timestamp": len(dup_t)})
        log(rows[-1])
    res = pd.DataFrame(rows)
    out.mkdir(parents=True, exist_ok=True)
    res.to_csv(out / "split_manifest.csv", index=False)
    return res


# ============================================================================================ report
def _md(df: pd.DataFrame, fmt: str = "{:.3f}") -> str:
    cols = [str(c) for c in df.columns]
    lines = ["| " + " | ".join([""] + cols) + " |", "|" + "---|" * (len(cols) + 1)]
    for idx, r in df.iterrows():
        cells = [fmt.format(v) if isinstance(v, float | np.floating) else str(v) for v in r.to_numpy()]
        lines.append("| " + " | ".join([str(idx), *cells]) + " |")
    return "\n".join(lines)


def write_report(out: Path, res: pd.DataFrame, imp: pd.DataFrame, rank_corr: pd.DataFrame, ident: pd.DataFrame,
                 names: list[str], table: str, target_fpr: float) -> None:
    def ms(x: pd.Series) -> str:  # mean +- sd over seeds
        return f"{x.mean():.3f} ± {x.std():.3f}" if len(x) > 1 else f"{x.mean():.3f}"

    e1 = res[res["experiment"] == "E1_matrix"]
    share = e1.groupby("test")[["n", "attack_share"]].first()
    parts = [f"# Cross-dataset results ({table})\n",
             f"Thresholds chosen on the training domain at FPR {target_fpr:.2%}; mean ± sd over seeds. "
             "**ROC-AUC is the headline metric** (0.5 = chance whatever the class mix). PR-AUC of a random model "
             "equals the test set's attack share, shown here:\n",
             _md(share.rename(columns={"n": "test_flows"}).round(3), "{}") + "\n"]
    fam = [c for c in res.columns if c.startswith("recall_")]
    for model in sorted(e1["model"].unique()):
        m = e1[e1["model"] == model]
        for metric in ("roc_auc", "pr_auc", "recall", "fpr"):
            mat = m.pivot_table(index="train", columns="test", values=metric, aggfunc=ms)
            parts.append(f"## E1 {model} - {metric} (rows = train, columns = test)\n\n{_md(mat, '{}')}\n")
        famtab = m[m["train"] != m["test"]].groupby(["train", "test"])[fam].mean()
        famtab.columns = [c.removeprefix("recall_") for c in famtab.columns]
        famtab.index = [f"{a} → {b}" for a, b in famtab.index]
        parts.append(f"## E1 {model} - cross-dataset recall per attack family (empty = family absent in test)\n\n"
                     f"{_md(famtab.dropna(axis=1, how='all'))}\n")
    sc = [c for c in e1.columns if c.startswith("score_")]
    if sc:
        st = e1[e1["train"] != e1["test"]].groupby(["model", "train", "test"])[sc].mean().round(3)
        st.index = [f"{m}: {a} → {b}" for m, a, b in st.index]
        st.columns = [c.removeprefix("score_") for c in st.columns]
        parts.append("## E1 mean attack score per TEST label (cross-dataset; an attack label scored below benign "
                     "= inversion)\n\n" + _md(st.dropna(axis=1, how="all")) + "\n")
    e2 = res[res["experiment"] == "E2_lodo"].pivot_table(index="test", columns="model", values="roc_auc", aggfunc=ms)
    parts.append(f"## E2 leave-one-dataset-out ROC-AUC (row = held-out test dataset)\n\n{_md(e2, '{}')}\n")
    parts.append(f"## E3 feature attribution (mean abs SHAP rank, top 10 of the first training set)\n\n"
                 f"{_md(imp.rank(ascending=False).astype(int).sort_values(names[0]).head(10), '{}')}\n\n"
                 f"Spearman rank agreement of importances between datasets:\n\n{_md(rank_corr)}\n")
    if len(ident):
        top = ident[ident["feature"] != "ALL"].sort_values("dataset_balanced_acc", ascending=False)
        parts.append("## E4 dataset identifiability (balanced accuracy of predicting the dataset)\n\n"
                     f"{_md(ident[ident['feature'] == 'ALL'].set_index('class')[['dataset_balanced_acc', 'chance']])}\n\n"
                     f"Most dataset-revealing single features:\n\n{_md(top.head(10).set_index('feature'))}\n")
    e6 = res[res["experiment"] == "E6_ablation"].copy()
    key = ["train", "test", "seed"]
    base = e1[e1["model"] == "lgbm"].set_index(key)
    if len(e6):  # paired with the full-feature model of the SAME train/test/seed
        e6 = e6.join(base[["roc_auc", "pr_auc"]], on=key, rsuffix="_full")
        e6["kind"] = np.where(e6["train"] == e6["test"], "in_domain", "cross")
        e6["d_roc_auc"] = e6["roc_auc"] - e6["roc_auc_full"]
        e6["d_pr_auc"] = e6["pr_auc"] - e6["pr_auc_full"]
        e6 = e6.groupby(["features", "kind", "seed"])[["d_roc_auc", "d_pr_auc"]].mean().reset_index()
        abl = e6.pivot_table(index="features", columns="kind", values=["d_roc_auc", "d_pr_auc"], aggfunc="mean",
                             dropna=False)
        abl.columns = [f"{a}_{b}" for a, b in abl.columns]
        sd = e6.pivot_table(index="features", columns="kind", values="d_roc_auc", aggfunc="std", dropna=False)
        for k in sd.columns:
            abl[f"sd_roc_{k}"] = sd[k]
        parts.append("## E6 ablation (lgbm): change vs the full model when a feature group is removed\n\n"
                     "Shortcut signature: in-domain change ~0, cross-dataset change > 0.\n\n"
                     f"{_md(abl.sort_values('d_roc_auc_cross', ascending=False) if 'd_roc_auc_cross' in abl else abl)}\n")
    e7 = res[res["experiment"] == "E7_da"]
    if len(e7):
        e7 = e7.join(base[["roc_auc", "pr_auc"]], on=key, rsuffix="_none")  # same pair and seed
        tab = e7.groupby("method")[["roc_auc", "roc_auc_none", "pr_auc", "pr_auc_none"]].mean()
        parts.append("## E7 label-free domain adaptation (lgbm, cross-dataset means; *_none = same pairs without DA)"
                     f"\n\n{_md(tab)}\n")
    (out / "report.md").write_text("\n".join(parts))


# ============================================================================================ explain (no training)
EXPLAIN_FEATURES = ("win_init_fwd", "win_init_bwd", "flags_first", "resp_port")


def explain(inputs: Sequence[Path], out: Path, features: Sequence[str] = EXPLAIN_FEATURES, min_count: int = 100,
            purity: float = 0.9, log: Any = print) -> pd.DataFrame:
    """Shortcut mechanism, descriptively: for each source dataset A and feature f, the values that are
    'attack-indicative' in A (>= `purity` of A's flows with that value are attacks, >= `min_count` flows), and the
    share of every dataset's BENIGN and ATTACK flows that carry one of those values. A large share of another
    dataset's benign traffic on A's attack-indicative values means a model trained on A will raise false alarms there
    from that feature alone."""
    data = {}
    for p in inputs:
        df = pd.read_parquet(p)
        data[str(df["dataset"].iloc[0])] = df
    rows, tops = [], []
    for f in features:
        if not all(f in d for d in data.values()):
            log(f"skip {f}: not in every input")
            continue
        for a, da in data.items():
            g = da.groupby(f)["attack"].agg(["mean", "size"])
            ind = g[(g["mean"] >= purity) & (g["size"] >= min_count)]
            vals = set(ind.index)
            # enriched: >= 5x more frequent among the source's attacks than its benign flows, >= 1% of its attacks
            pa = da.loc[da["attack"], f].value_counts(normalize=True)
            pb = da.loc[~da["attack"], f].value_counts(normalize=True).reindex(pa.index).fillna(0.0)
            enr = set(pa[(pa >= 0.01) & (pa >= 5 * pb)].index)
            att, ben = da.loc[da["attack"], f], da.loc[~da["attack"], f]
            cover = float(att.isin(vals).mean()) if len(att) else float("nan")
            for b, db in data.items():
                tb, ta = db.loc[~db["attack"], f], db.loc[db["attack"], f]
                rows.append({"feature": f, "source": a, "target": b, "n_indicative_values": len(vals),
                             "source_attacks_covered": round(cover, 3),
                             "target_benign_on_values": round(float(tb.isin(vals).mean()), 4),
                             "target_attack_on_values": round(float(ta.isin(vals).mean()), 4),
                             "enriched_values": " ".join(f"{v:g}" for v in sorted(enr)),
                             "source_attacks_on_enriched": round(float(att.isin(enr).mean()), 3) if len(att) else None,
                             "source_benign_on_enriched": round(float(ben.isin(enr).mean()), 4) if len(ben) else None,
                             "target_benign_on_enriched": round(float(tb.isin(enr).mean()), 4)})
            for cls, m in (("benign", ~da["attack"]), ("attack", da["attack"])):
                vc = da.loc[m, f].value_counts(normalize=True).head(5)
                tops.append({"feature": f, "dataset": a, "class": cls,
                             "top_values (share)": ", ".join(f"{v:g} ({s:.0%})" for v, s in vc.items())})
    res = pd.DataFrame(rows)
    out.mkdir(parents=True, exist_ok=True)
    res.to_csv(out / "explain_indicative_values.csv", index=False)
    pd.DataFrame(tops).to_csv(out / "explain_top_values.csv", index=False)
    cross = res[res["source"] != res["target"]].set_index(["feature", "source", "target"])
    tp = pd.DataFrame(tops).set_index(["feature", "dataset", "class"])
    (out / "explain.md").write_text(
        "# Shortcut mechanism (descriptive, no model)\n\n"
        f"Attack-indicative value: >= {purity:.0%} of the source's flows with it are attacks, >= {min_count} flows.\n\n"
        + _md(cross) + "\n\n## Most common values per dataset and class\n\n" + _md(tp, "{}") + "\n")
    log(f"wrote {out / 'explain.md'}")
    return res


def _iv_chunk(model_str: str, X: npt.NDArray[np.float32]) -> npt.NDArray[np.float64]:
    import lightgbm as lgb
    import shap

    iv = np.asarray(shap.TreeExplainer(lgb.Booster(model_str=model_str)).shap_interaction_values(X))
    if iv.ndim == 4:  # older shap returns one matrix per class
        iv = iv[-1]
    return np.asarray(iv.sum(axis=0), dtype=np.float64)


def _mean_interactions(booster: Any, X: npt.NDArray[np.float32]) -> npt.NDArray[np.float64]:
    """Mean SHAP interaction matrix over the rows of X (single process: forking after LightGBM's OpenMP threads can
    deadlock; ~0.1 s per flow for a 300-tree model)."""
    return np.asarray(_iv_chunk(booster.model_to_string(), X) / max(len(X), 1), dtype=np.float64)


def _length_groups(df: pd.DataFrame) -> pd.Series:
    """Packets seen inside the window: <5, 5-9, or >=10 (flows that reached W=10)."""
    n = df["fwd_pkts"] + df["bwd_pkts"]
    return pd.Series(np.where(n < 5, "<5", np.where(n < 10, "5-9", ">=10")), index=df.index)


def interact(inputs_dir: Path, out: Path, source: str, target: str, tables: Sequence[str] = ("early_w5", "early_w10"),
             seeds: Sequence[int] = (1337, 7, 42), n_shap: int = 5000, n_interact: int = 1000, model: str = "lgbm",
             target_fpr: float = 0.01, max_train: int = 400_000, log: Any = print) -> dict[str, pd.DataFrame]:
    """Model-based mechanism of the source -> target transfer at several windows, on the SAME flows.

    Files are `{inputs_dir}/{dataset}_{table}.parquet` (fixed population, so every table holds the same flows).
    Flows are grouped by the number of packets they have in the LONGEST window of `tables` (<5, 5-9, >=10), so the
    groups are identical for every table. Per table and seed it reports: target ROC-AUC and mean score per group;
    mean signed TreeSHAP contribution of each feature (log-odds) for target benign/attack and source benign/attack
    (`n_shap` flows per set); and mean signed SHAP interaction of each feature pair for target benign/attack
    (`n_interact` flows per set)."""
    from sklearn.metrics import roc_auc_score

    t0 = time.time()
    out.mkdir(parents=True, exist_ok=True)
    load = {(ds, t): pd.read_parquet(inputs_dir / f"{ds}_{t}.parquet") for ds in (source, target) for t in tables}
    longest = max(tables, key=lambda t: int(t.rsplit("w", 1)[-1]) if t.startswith("early_w") else 10**6)
    if not longest.startswith("early_w"):
        raise SystemExit("interact compares early_w* tables (flow-length groups come from fwd_pkts + bwd_pkts)")
    key = ["capture_file", "first_ts_us", "label"]
    groups = {}
    for ds in (source, target):
        ref = load[(ds, longest)].drop_duplicates(key)
        groups[ds] = ref.assign(len_group=_length_groups(ref))[key + ["len_group"]]
    for (ds, t), df in load.items():
        n0 = len(df)
        df = df.drop_duplicates(key).merge(groups[ds], on=key, how="inner")
        if len(df) < 0.99 * n0:
            log(f"warning: {ds}/{t}: only {len(df)}/{n0} flows matched the {longest} rows (not a fixed population?)")
        load[(ds, t)] = df
    perf, contrib, pairs = [], [], []
    for t in tables:
        src, tgt = load[(source, t)], load[(target, t)]
        feats = sorted(set(src.columns) & set(tgt.columns) - set(ID_COLS) - {"len_group"})
        train = _cap(src[src["split"] == "train"], max_train, SEED)
        tests = {"target": tgt[tgt["split"] == "test"], "source": src[src["split"] == "test"]}
        for seed in seeds:
            m, _ = fit_and_score(train, {}, feats, model, seed, target_fpr)
            te = tests["target"]
            sc = m.predict_proba(te[feats].to_numpy(dtype=np.float32))[:, 1]
            y = te["attack"].to_numpy(dtype=bool)
            for g in ["all", "<5", "5-9", ">=10"]:
                mk = np.ones(len(te), bool) if g == "all" else (te["len_group"] == g).to_numpy()
                yy, ss = y[mk], sc[mk]
                perf.append({"table": t, "seed": seed, "len_group": g, "n": int(mk.sum()),
                             "attack_share": float(yy.mean()) if len(yy) else np.nan,
                             "roc_auc": float(roc_auc_score(yy, ss)) if 0 < yy.sum() < len(yy) else np.nan,
                             "score_benign": float(ss[~yy].mean()) if (~yy).any() else np.nan,
                             "score_attack": float(ss[yy].mean()) if yy.any() else np.nan})
            for side, df in tests.items():
                for cls, cm in (("benign", ~df["attack"]), ("attack", df["attack"])):
                    sub = df[cm.to_numpy()]
                    if sub.empty:
                        continue
                    sub = _cap(sub, n_shap, seed)
                    X = sub[feats].to_numpy(dtype=np.float32)
                    phi = np.asarray(m.booster_.predict(X, pred_contrib=True))[:, :-1]
                    for g in ["all", "<5", "5-9", ">=10"]:
                        mk = np.ones(len(sub), bool) if g == "all" else (sub["len_group"] == g).to_numpy()
                        if mk.any():
                            for f, v in zip(feats, phi[mk].mean(axis=0), strict=True):
                                contrib.append({"table": t, "seed": seed, "set": f"{side}_{cls}", "len_group": g,
                                                "n": int(mk.sum()), "feature": f, "mean_shap": float(v)})
                    if side != "target":  # interactions are slow (~0.1 s/flow); only where the question is
                        continue
                    mean_iv = _mean_interactions(m.booster_, X[:n_interact])
                    for i in range(len(feats)):
                        for j in range(i + 1, len(feats)):
                            pairs.append({"table": t, "seed": seed, "set": f"{side}_{cls}", "f1": feats[i],
                                          "f2": feats[j], "interaction": float(2 * mean_iv[i, j])})
            log(f"{t} seed {seed} done ({time.time() - t0:.0f}s)")
    res = {"perf": pd.DataFrame(perf), "contrib": pd.DataFrame(contrib), "pairs": pd.DataFrame(pairs)}
    for k, v in res.items():
        v.to_csv(out / f"interact_{k}.csv", index=False)
    _interact_report(out, res, source, target, tables)
    log(f"wrote {out / 'interact.md'} ({time.time() - t0:.0f}s)")
    return res


def _interact_report(out: Path, res: dict[str, pd.DataFrame], source: str, target: str, tables: Sequence[str]) -> None:
    perf, contrib, pairs = res["perf"], res["contrib"], res["pairs"]

    def ms(x: pd.Series) -> str:
        return f"{x.mean():.3f} ± {x.std(ddof=1) if len(x) > 1 else 0:.3f}"

    lines = [f"# Transfer mechanism {source} -> {target} (model-based, TreeSHAP)\n",
             "Mean ± sd over seeds. SHAP values are in log-odds; positive pushes a flow towards 'attack'.\n",
             "## Target ROC-AUC and mean score by flow length (packets inside the longest window)\n"]
    agg = perf.groupby(["len_group", "table"]).agg(
        n=("n", "first"), attack_share=("attack_share", "first"), roc_auc=("roc_auc", ms),
        score_benign=("score_benign", ms), score_attack=("score_attack", ms)).unstack("table")
    lines.append(_md(agg))
    lines.append("\n## Features pushing TARGET BENIGN flows towards 'attack' (false-alarm drivers)\n")
    c = contrib[(contrib["set"] == "target_benign") & (contrib["len_group"] == "all")]
    piv = c.groupby(["feature", "table"])["mean_shap"].mean().unstack("table")
    piv = piv.reindex(piv.abs().max(axis=1).sort_values(ascending=False).index).head(10)
    lines.append(_md(piv))
    lines.append("\n## Same, by flow length (target benign, mean over seeds)\n")
    c = contrib[contrib["set"] == "target_benign"]
    top = piv.index[:6]
    pg = c[c["feature"].isin(top)].groupby(["feature", "len_group", "table"])["mean_shap"].mean().unstack("table")
    lines.append(_md(pg))
    lines.append("\n## Feature contributions per set (all lengths, mean over seeds)\n")
    cs = contrib[contrib["len_group"] == "all"].groupby(["feature", "set", "table"])["mean_shap"].mean()
    cs = cs.unstack(["set", "table"])
    cs = cs.reindex(cs.abs().max(axis=1).sort_values(ascending=False).index).head(10)
    lines.append(_md(cs))
    for st in ("target_benign", "target_attack"):
        lines.append(f"\n## Top feature-pair interactions, {st} (mean over seeds; 2 x off-diagonal SHAP)\n")
        p = pairs[pairs["set"] == st].groupby(["f1", "f2", "table"])["interaction"].mean().unstack("table")
        p = p.reindex(p.abs().max(axis=1).sort_values(ascending=False).index).head(10)
        lines.append(_md(p))
    (out / "interact.md").write_text("\n".join(lines) + "\n")


def popcheck(features: Path, dataset: str, table: str, population: str, exclude: Sequence[str] | None = None,
             log: Any = print) -> pd.DataFrame:
    """Flows eligible in `population` that are missing from `table`, or present but not eligible there, per label.
    Both should be ~0 if a fixed-population comparison is exact."""
    import pyarrow.compute as pc
    import pyarrow.parquet as pq

    ds_dir = features / dataset
    excl = list(DEFAULT_EXCLUDE.get(dataset, [])) if exclude is None else list(exclude)
    tot: dict[str, dict[str, int]] = {}
    for pf in sorted(retry_io(lambda: list((ds_dir / population).glob("*.parquet")), what="listing")):
        if any(re.search(x, pf.stem) for x in excl):
            continue
        tf = ds_dir / table / pf.name
        pop = pq.read_table(pf, columns=["flow_uid", "label", "reached_window"]).to_pandas()
        pop = pop[pop["reached_window"].astype(bool)]
        if tf.exists():
            names = pq.read_schema(tf).names
            t = pq.read_table(tf, columns=["flow_uid"] + (["reached_window"] if "reached_window" in names else []))
            uid_all = t.column("flow_uid")
            ok = (pc.filter(uid_all, pc.cast(t.column("reached_window"), "bool"))
                  if "reached_window" in names else uid_all)
            present = pop["flow_uid"].isin(set(uid_all.to_pylist()))
            eligible = pop["flow_uid"].isin(set(ok.to_pylist()))
        else:
            present = eligible = pd.Series(False, index=pop.index)
        for lab, g in pop.assign(present=present, eligible=eligible).groupby("label"):
            d = tot.setdefault(str(lab), {"population": 0, "missing": 0, "present_not_eligible": 0})
            d["population"] += len(g)
            d["missing"] += int((~g["present"]).sum())
            d["present_not_eligible"] += int((g["present"] & ~g["eligible"]).sum())
    res = pd.DataFrame(tot).T
    res["missing_share"] = (res["missing"] / res["population"]).round(4)
    res["not_eligible_share"] = (res["present_not_eligible"] / res["population"]).round(4)
    log(res.to_string())
    return res


# ============================================================================================ CLI
def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m nids.research.xdataset", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare", help="sample/deduplicate/split one dataset's extracted table")
    p.add_argument("--features", type=Path, required=True, help="the 'features' folder of an extraction")
    p.add_argument("--dataset", required=True, help="cic_ids2017 | cse_cic_ids2018 | iot_23 | ...")
    p.add_argument("--table", default="early_w5", help="early_w1..early_w20 or flows")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--benign-cap", type=int, default=600_000)
    p.add_argument("--attack-cap", type=int, default=150_000, help="max rows per attack label")
    p.add_argument("--exclude", nargs="*", help="regexes of capture ids to skip (default: known duplicates)")
    p.add_argument("--population", help="comma-separated tables whose flows eligible in ALL of them define the "
                   "sample, e.g. early_w1,early_w5,early_w10,flows (same value for every table compared)")
    p.add_argument("--name", help="name used in results (default: --dataset), e.g. cic_ids2017_distrinet")
    r = sub.add_parser("run", help="run all experiments on 2+ prepared datasets")
    r.add_argument("--inputs", type=Path, nargs="+", required=True)
    r.add_argument("--out", type=Path, required=True)
    r.add_argument("--table", default="early_w5")
    r.add_argument("--models", nargs="+", default=["lgbm", "kernel"], choices=MODELS)
    r.add_argument("--seeds", type=int, nargs="+", default=[1337, 7, 42])
    r.add_argument("--target-fpr", type=float, default=0.01)
    r.add_argument("--max-train", type=int, default=400_000)
    r.add_argument("--max-test", type=int, default=300_000)
    r.add_argument("--drop-groups", nargs="*", default=[],
                   help="feature groups removed from every experiment, e.g. os_fingerprint port")
    x = sub.add_parser("explain", help="shortcut mechanism: attack-indicative header values across datasets (no training)")
    x.add_argument("--inputs", type=Path, nargs="+", required=True)
    x.add_argument("--out", type=Path, required=True)
    x.add_argument("--features", nargs="+", default=list(EXPLAIN_FEATURES))
    i = sub.add_parser("interact", help="model-based transfer mechanism (TreeSHAP + interactions) across windows")
    i.add_argument("--inputs-dir", type=Path, required=True, help="folder with {dataset}_{table}.parquet files")
    i.add_argument("--out", type=Path, required=True)
    i.add_argument("--source", default="cic_ids2017")
    i.add_argument("--target", default="iot_23")
    i.add_argument("--tables", nargs="+", default=["early_w5", "early_w10"])
    i.add_argument("--seeds", type=int, nargs="+", default=[1337, 7, 42])
    i.add_argument("--n-shap", type=int, default=5000, help="flows per set for SHAP contributions (fast)")
    i.add_argument("--n-interact", type=int, default=1000, help="flows per target set for SHAP interactions (~0.1 s each)")
    i.add_argument("--model", default="lgbm", choices=["lgbm", "kernel"])
    c = sub.add_parser("popcheck", help="check a fixed population: flows eligible in --population missing from --table")
    c.add_argument("--features", type=Path, required=True)
    c.add_argument("--dataset", required=True)
    c.add_argument("--table", required=True)
    c.add_argument("--population", default="early_w10")
    e = sub.add_parser("eligibility", help="per-class counts: all flows, eligible per window, fixed population")
    e.add_argument("--features", type=Path, required=True)
    e.add_argument("--dataset", required=True)
    e.add_argument("--tables", default="early_w1,early_w5,early_w10,flows")
    e.add_argument("--population-cache", type=Path, help="_population_*.parquet written by prepare (else computed)")
    e.add_argument("--out", type=Path, required=True)
    m = sub.add_parser("compare", help="model families: E1, E2 and the E6 ablation run with each model itself")
    m.add_argument("--inputs", type=Path, nargs="+", required=True)
    m.add_argument("--out", type=Path, required=True)
    m.add_argument("--table", required=True)
    m.add_argument("--models", nargs="+", required=True, choices=MODELS)
    m.add_argument("--seeds", type=int, nargs="+", default=[1337, 7, 42])
    m.add_argument("--groups", nargs="*", default=["os_fingerprint", "port", "flags", "size"])
    m.add_argument("--max-train", type=int, default=400_000)
    m.add_argument("--max-test", type=int, default=300_000)
    m.add_argument("--shared-families", action="store_true",
                   help="E15: also train/test each pair on the attack labels both datasets share")
    m.add_argument("--test-inputs", type=Path, nargs="*", default=[],
                   help="E14: test on these tables (another population); flows also in a training table are removed")
    m.add_argument("--no-lodo", action="store_true", help="skip E2 (leave-one-dataset-out)")
    k = sub.add_parser("calibrate", help="E8: target-side threshold recalibration and benign augmentation")
    k.add_argument("--inputs", type=Path, nargs="+", required=True)
    k.add_argument("--out", type=Path, required=True)
    k.add_argument("--table", required=True)
    k.add_argument("--models", nargs="+", default=["lgbm", "kernel"], choices=MODELS)
    k.add_argument("--seeds", type=int, nargs="+", default=[1337, 7, 42])
    k.add_argument("--n-cal", type=int, nargs="+", default=[100, 1000, 10000])
    k.add_argument("--contamination", type=float, nargs="*", default=[0.01, 0.05])
    k.add_argument("--n-aug", type=int, nargs="*", default=[1000, 10000])
    k.add_argument("--max-train", type=int, default=400_000)
    k.add_argument("--max-test", type=int, default=300_000)
    k.add_argument("--in-domain", action="store_true", help="also train and test each dataset on itself")
    k.add_argument("--aug-contamination", type=float, nargs="*", default=[],
                   help="fractions of target attack flows hidden (labelled benign) in the augmentation sample")
    k.add_argument("--aug-weight-total", type=float, help="total weight of the augmentation flows (controlled prior)")
    sc = sub.add_parser("scores", help="save per-flow test scores (source, augmented, target-benign baselines)")
    sc.add_argument("--inputs", type=Path, nargs="+", required=True)
    sc.add_argument("--out", type=Path, required=True)
    sc.add_argument("--table", required=True)
    sc.add_argument("--models", nargs="+", default=["lgbm"], choices=MODELS)
    sc.add_argument("--seeds", type=int, nargs="+", default=[1337, 7, 42])
    sc.add_argument("--n-aug", type=int, default=10_000)
    sc.add_argument("--n-cal", type=int, default=8_000)
    sc.add_argument("--no-baselines", action="store_true")
    sc.add_argument("--groups", nargs="*", default=[], help="E13: also save source models without these groups")
    sc.add_argument("--chrono", action="store_true",
                    help="E11: re-split each target strictly chronologically per capture across labels")
    sm = sub.add_parser("manifest", help="split / leakage manifest of prepared tables")
    sm.add_argument("--inputs", type=Path, nargs="+", required=True)
    sm.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):  # progress visible immediately when run as a subprocess (Colab/Kaggle)
        sys.stdout.reconfigure(line_buffering=True)
    if a.cmd == "calibrate":
        calibrate(a.inputs, a.out, a.table, a.models, a.seeds, a.n_cal, a.contamination, a.n_aug,
                  max_train=a.max_train, max_test=a.max_test, in_domain=a.in_domain,
                  aug_contamination=a.aug_contamination, aug_weight_total=a.aug_weight_total)
    elif a.cmd == "scores":
        scores(a.inputs, a.out, a.table, a.models, a.seeds, a.n_aug, a.n_cal, baselines=not a.no_baselines,
               groups=a.groups, chrono=a.chrono)
    elif a.cmd == "manifest":
        split_manifest(a.inputs, a.out)
    elif a.cmd == "interact":
        interact(a.inputs_dir, a.out, a.source, a.target, a.tables, a.seeds, a.n_shap, a.n_interact, a.model)
    elif a.cmd == "compare":
        compare(a.inputs, a.out, a.table, a.models, a.seeds, a.groups, max_train=a.max_train, max_test=a.max_test,
                shared_families=a.shared_families, test_inputs=a.test_inputs, lodo=not a.no_lodo)
    elif a.cmd == "eligibility":
        eligibility(a.features, a.dataset, [t for t in a.tables.split(",") if t], a.out, a.population_cache)
    elif a.cmd == "popcheck":
        popcheck(a.features, a.dataset, a.table, a.population)
    elif a.cmd == "explain":
        explain(a.inputs, a.out, a.features)
    elif a.cmd == "prepare":
        prepare(a.features, a.dataset, a.table, a.out, a.benign_cap, a.attack_cap, a.exclude, a.name, a.population)
    else:
        run(a.inputs, a.out, a.table, a.models, a.seeds, a.target_fpr, a.max_train, a.max_test, a.drop_groups)
    return 0


if __name__ == "__main__":
    sys.exit(main())
