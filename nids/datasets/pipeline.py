"""Per-capture-file processing used by notebook 03 (PCAP -> labelled Parquet tables).

``process_capture`` streams one capture through ``nids.features.pcap.iter_packets`` and
``nids.features.flows.extract_capture`` and writes, under ``out_dir``::

    early_w{W}/<capture_id>.parquet   for each W
    flows/<capture_id>.parquet
    seq/<capture_id>.parquet
    _done/<capture_id>.json            written LAST (resumability marker + per-file statistics)

A capture whose ``_done`` marker exists is skipped by the notebook. Every file is written atomically
(``.tmp`` + rename), so an interrupted run leaves no partial table under its final name.
"""

from __future__ import annotations

import json
import re
import time
from collections.abc import Iterator, Sequence
from pathlib import Path
from typing import Any

from nids.datasets.labels import LabelIndex, LabelMatch, key_hash
from nids.datasets.tables import ChunkedParquetWriter
from nids.features.early import SCHEMA, flow_key
from nids.features.flows import (
    DEFAULT_ACTIVE_TIMEOUT_US,
    DEFAULT_IDLE_TIMEOUT_US,
    DEFAULT_SEQ_LEN,
    DEFAULT_WINDOWS,
    ExtractorStats,
    FullFlowRecord,
    WindowRecord,
    extract_capture,
    flow_uid,
    responder_of,
)
from nids.features.pcap import CaptureStats, PacketRecord, iter_packets

PIPELINE_VERSION = "1"


def capture_id(path: str | Path, root: str | Path | None = None) -> str:
    """Filesystem-safe id of a capture file: path relative to ``root`` with separators -> '__'."""
    p = Path(path)
    rel = p.relative_to(root) if root is not None else Path(p.name)
    return re.sub(r"[^A-Za-z0-9._-]+", "_", "__".join(rel.parts))


def done_marker(out_dir: str | Path, cap_id: str) -> Path:
    return Path(out_dir) / "_done" / f"{cap_id}.json"


def is_done(out_dir: str | Path, cap_id: str) -> bool:
    return done_marker(out_dir, cap_id).exists()


def sample_flows(path: str | Path, max_flows: int = 5000, max_packets: int = 2_000_000) -> list[tuple[tuple[object, ...], int]]:
    """(flow_key, first_ts_us) of the first ``max_flows`` distinct 5-tuples (for label clock calibration)."""
    seen: dict[tuple[object, ...], int] = {}
    for i, p in enumerate(iter_packets(path)):
        k = flow_key(p)
        if k not in seen:
            seen[k] = p.ts_us
            if len(seen) >= max_flows:
                break
        if i >= max_packets:
            break
    return list(seen.items())


class _LabelCache:
    def __init__(self, index: LabelIndex | None, max_size: int = 1 << 20) -> None:
        self.index = index
        self.cache: dict[tuple[tuple[object, ...], int], LabelMatch | None] = {}
        self.max = max_size
        self.matched = 0
        self.unmatched = 0

    def get(self, key: tuple[object, ...], ts: int) -> LabelMatch | None:
        if self.index is None:
            return None
        ck = (key, ts)
        if ck in self.cache:
            return self.cache[ck]
        m = self.index.lookup(key, ts)
        if m is None:
            self.unmatched += 1
        else:
            self.matched += 1
        if len(self.cache) >= self.max:
            self.cache.clear()
        self.cache[ck] = m
        return m


def _limited(it: Iterator[PacketRecord], n: int | None) -> Iterator[PacketRecord]:
    if n is None:
        yield from it
        return
    for i, p in enumerate(it):
        if i >= n:
            return
        yield p


def process_capture(pcap: str | Path, out_dir: str | Path, dataset: str, cap_id: str,
                    label_index: LabelIndex | None, windows: Sequence[int] = DEFAULT_WINDOWS, *,
                    idle_timeout_us: int = DEFAULT_IDLE_TIMEOUT_US, active_timeout_us: int = DEFAULT_ACTIVE_TIMEOUT_US,
                    flush_incomplete: bool = True, seq_len: int = DEFAULT_SEQ_LEN, rows_per_group: int = 200_000,
                    max_packets: int | None = None, extra_metadata: dict[str, str] | None = None,
                    shard: tuple[int, int] | None = None, capture_file: str | None = None) -> dict[str, Any]:
    """Extract all tables for one capture file. Returns the summary also stored in the ``_done`` marker.

    ``shard=(i, n)``: keep only flows whose key hash is i mod n (all packets of a flow land in the same shard, so the
    union of the n shard outputs equals an unsharded run). Output files and the marker are named ``cap_id`` (make it
    shard-specific); ``capture_file`` (default ``cap_id``) is what goes into the rows. Packet counters are reported by
    shard 0 only, so sums over markers stay correct."""
    out = Path(out_dir)
    t0 = time.time()
    cf = capture_file or cap_id
    meta = {"dataset": dataset, "capture_file": cf, "schema_id": SCHEMA.schema_id,
            "schema_fp": SCHEMA.fingerprint, "pipeline_version": PIPELINE_VERSION,
            "idle_timeout_us": str(idle_timeout_us), "active_timeout_us": str(active_timeout_us),
            "flush_incomplete": str(flush_incomplete), **(extra_metadata or {})}
    writers: dict[str, ChunkedParquetWriter] = {}
    for w in windows:
        writers[f"early_w{w}"] = ChunkedParquetWriter(out / f"early_w{w}" / f"{cap_id}.parquet", "early",
                                                      rows_per_group, {**meta, "window": str(w)})
    writers["flows"] = ChunkedParquetWriter(out / "flows" / f"{cap_id}.parquet", "flows", rows_per_group, meta)
    writers["seq"] = ChunkedParquetWriter(out / "seq" / f"{cap_id}.parquet", "seq", rows_per_group, meta)
    labels = _LabelCache(label_index)
    cstats = CaptureStats()
    xstats = ExtractorStats()
    label_counts: dict[str, dict[str, int]] = {}

    def ident_and_label(table: str, key: tuple[object, ...], init: tuple[str, int], resp: tuple[str, int],
                        first_ts: int) -> dict[str, Any]:
        proto = int(str(key[0]))
        m = labels.get(key, first_ts)
        cat = m.attack_category if m is not None else "unknown"
        lc = label_counts.setdefault(table, {})
        lc[cat] = lc.get(cat, 0) + 1
        return {"dataset": dataset, "capture_file": cf,
                "flow_uid": flow_uid(dataset, cf, init, resp, proto, first_ts), "id_proto": proto,
                "id_init_addr": init[0], "id_init_port": init[1], "id_resp_addr": resp[0], "id_resp_port": resp[1],
                "first_ts_us": first_ts, "label_raw": m.label if m else None, "label": cat,
                "label_source": m.source_row if m else None, "label_matched": m is not None}

    try:
        pkts = _limited(iter_packets(pcap, cstats), max_packets)
        keep = None
        if shard is not None:
            si, sn = shard

            def keep(k: tuple[object, ...]) -> bool:
                return key_hash(k) % sn == si

        for rec in extract_capture(pkts, windows, idle_timeout_us=idle_timeout_us, active_timeout_us=active_timeout_us,
                                   flush_incomplete=flush_incomplete, seq_len=seq_len, stats=xstats, keep=keep):
            if isinstance(rec, WindowRecord):
                r = rec.record
                name = f"early_w{rec.window}"
                row = ident_and_label(name, r.key, r.initiator, responder_of(r.key, r.initiator), r.first_ts_us)
                row.update(window=rec.window, window_pkts=r.window_pkts, terminated=r.terminated,
                           reached_window=r.window_pkts >= rec.window or r.terminated)
                row.update(zip(SCHEMA.names, (min(v, 0xFFFFFFFF) for v in r.features), strict=True))
                writers[name].append(row)
            else:
                assert isinstance(rec, FullFlowRecord)
                base = ident_and_label("flows", rec.key, rec.initiator, rec.responder, rec.first_ts_us)
                row = dict(base)
                row.update(last_ts_us=rec.last_ts_us, end_reason=rec.end_reason)
                row.update(rec.stats)
                writers["flows"].append(row)
                srow = dict(base)
                srow.update(seq_n=len(rec.seq_len), seq_len=rec.seq_len, seq_iat_us=rec.seq_iat_us,
                            seq_flags=rec.seq_flags, seq_win=rec.seq_win)
                writers["seq"].append(srow)
        rows = {name: wr.close() for name, wr in writers.items()}
    except BaseException:
        for wr in writers.values():
            wr.abort()
        raise
    cs = cstats.as_dict()
    if shard is not None and shard[0] != 0:  # every shard reads all packets: count them once (shard 0)
        cs = {k: (0 if isinstance(v, int | float) else v) for k, v in cs.items()}
    summary: dict[str, Any] = {
        "dataset": dataset, "capture_file": cap_id, "base_capture": cf, "shard": list(shard) if shard else None,
        "source_path": str(pcap), "rows": rows, "capture_stats": cs, "extractor_stats": {
            "packets": xstats.packets, "out_of_order": xstats.out_of_order, "full_flows": xstats.full_flows,
            "max_live_flows": xstats.max_live_flows, "early_records": {str(k): v for k, v in xstats.early_records.items()}},
        "label_lookups": {"matched": labels.matched, "unmatched": labels.unmatched},
        "label_counts": label_counts, "seconds": round(time.time() - t0, 2), "max_packets": max_packets,
        "metadata": meta,
    }
    marker = done_marker(out, cap_id)
    marker.parent.mkdir(parents=True, exist_ok=True)
    tmp = marker.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(summary, indent=1))
    tmp.replace(marker)
    return summary
