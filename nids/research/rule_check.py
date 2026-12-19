"""Inspect the flows that one relabelling rule decided (e.g. why every DDoS-LOIC-HTTP flow became Attempted).

    python -m nids.research.rule_check --features D:/cse2018/features_cns2022/cse_cic_ids2018 --label "DDoS-LOIC-HTTP"

Prints, for flows whose ``label_raw`` contains ``--label``: counts per label_raw, summary statistics of the fields
the CNS2022 rules use, the most common ``fwd_len_max`` values, and the most common initiator/responder pairs.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

import pandas as pd

COLS = ["label_raw", "id_proto", "id_init_addr", "id_init_port", "id_resp_addr", "id_resp_port", "duration_us",
        "fwd_pkts", "bwd_pkts", "fwd_bytes", "bwd_bytes", "fwd_len_max", "bwd_len_max", "syn_cnt", "fin_cnt",
        "rst_cnt", "end_reason"]


def check(features: Path, label: str, max_rows: int = 2_000_000) -> pd.DataFrame:
    import pyarrow.compute as pc
    import pyarrow.parquet as pq

    parts, n = [], 0
    for f in sorted((features / "flows").glob("*.parquet")):
        pf = pq.ParquetFile(f)
        cols = [c for c in COLS if c in pf.schema_arrow.names]
        for b in pf.iter_batches(batch_size=2_000_000, columns=cols):
            m = pc.fill_null(pc.match_substring(b.column(0), label), False)
            if pc.any(m).as_py():
                t = b.filter(m).to_pandas()
                t["file"] = f.stem
                parts.append(t)
                n += len(t)
        if n >= max_rows:
            break
    if not parts:
        raise SystemExit(f"no flow with label_raw containing {label!r} under {features / 'flows'}")
    d = pd.concat(parts, ignore_index=True)
    pd.set_option("display.width", 200)
    print(f"{len(d):,} flows\n\nper label_raw:\n{d['label_raw'].value_counts().to_string()}")
    num = [c for c in COLS[6:] if c in d and c != "end_reason"]
    print(f"\nstatistics:\n{d[num].describe(percentiles=[.05, .5, .95]).T.round(1).to_string()}")
    print(f"\nfwd_len_max (top 10):\n{d['fwd_len_max'].value_counts().head(10).to_string()}")
    print(f"\nbwd_pkts==0 share: {(d['bwd_pkts'] == 0).mean():.3f}")
    if "end_reason" in d:
        print(f"\nend_reason:\n{d['end_reason'].value_counts().to_string()}")
    print(f"\ntop pairs:\n{d.groupby(['id_init_addr', 'id_resp_addr', 'id_resp_port']).size().nlargest(10).to_string()}")
    print(f"\nfiles:\n{d['file'].value_counts().head(10).to_string()}")
    return d


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--features", type=Path, required=True)
    ap.add_argument("--label", required=True)
    a = ap.parse_args(argv)
    check(a.features, a.label)
    return 0


if __name__ == "__main__":
    sys.exit(main())
