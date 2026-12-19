"""Parquet table schemas and a chunked, atomic writer (pyarrow is imported lazily).

Tables written per capture file by notebook 03 (``nids.datasets.pipeline.process_capture``):

* ``early_w{W}`` — one row per flow per window W (kernel semantics), early_v1 features as uint32.
* ``flows``      — one row per full flow (L3 statistics).
* ``seq``        — first N packets of each full flow as list columns.

All three share the identity + label columns so they can be joined on ``flow_uid`` (equal ids mean the same
initiator, responder, protocol and first-packet time in the same capture file).
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from nids.features.early import SCHEMA
from nids.features.flows import FLOAT_STATS, FULL_FLOW_STATS

# (name, arrow type string). Types are parsed by _arrow_type.
IDENTITY_COLUMNS: list[tuple[str, str]] = [
    ("dataset", "string"),
    ("capture_file", "string"),
    ("flow_uid", "int64"),
    ("id_proto", "int16"),
    ("id_init_addr", "string"),
    ("id_init_port", "int32"),
    ("id_resp_addr", "string"),
    ("id_resp_port", "int32"),
    ("first_ts_us", "int64"),
]
LABEL_COLUMNS: list[tuple[str, str]] = [
    ("label_raw", "string"),  # null when unmatched
    ("label", "string"),  # unified taxonomy category ('unknown' when unmatched)
    ("label_source", "string"),  # "<file>:<row>" of the ground-truth row, null when unmatched
    ("label_matched", "bool"),
]
EARLY_META_COLUMNS: list[tuple[str, str]] = [
    ("window", "int8"),
    ("window_pkts", "int8"),
    ("terminated", "bool"),  # classified early because of TCP FIN/RST
    ("reached_window", "bool"),  # False => emitted only because flush_incomplete=True (kernel never classifies)
]
EARLY_FEATURE_COLUMNS: list[tuple[str, str]] = [(n, "uint32") for n in SCHEMA.names]
FLOW_META_COLUMNS: list[tuple[str, str]] = [("last_ts_us", "int64"), ("end_reason", "string")]
FLOW_STAT_COLUMNS: list[tuple[str, str]] = [(n, "float64" if n in FLOAT_STATS else "int64") for n in FULL_FLOW_STATS]
SEQ_COLUMNS: list[tuple[str, str]] = [
    ("seq_n", "int16"),
    ("seq_len", "list<int32>"),  # +L3 length fwd, -L3 length bwd
    ("seq_iat_us", "list<int64>"),
    ("seq_flags", "list<uint8>"),
    ("seq_win", "list<int32>"),
]

TABLE_COLUMNS: dict[str, list[tuple[str, str]]] = {
    "early": IDENTITY_COLUMNS + LABEL_COLUMNS + EARLY_META_COLUMNS + EARLY_FEATURE_COLUMNS,
    "flows": IDENTITY_COLUMNS + LABEL_COLUMNS + FLOW_META_COLUMNS + FLOW_STAT_COLUMNS,
    "seq": IDENTITY_COLUMNS + LABEL_COLUMNS + SEQ_COLUMNS,
}


def _arrow_type(t: str) -> Any:
    import pyarrow as pa

    if t.startswith("list<") and t.endswith(">"):
        return pa.list_(_arrow_type(t[5:-1]))
    return {"string": pa.string(), "bool": pa.bool_(), "int8": pa.int8(), "int16": pa.int16(), "int32": pa.int32(),
            "int64": pa.int64(), "uint8": pa.uint8(), "uint32": pa.uint32(), "float64": pa.float64()}[t]


def arrow_schema(table: str, metadata: dict[str, str] | None = None) -> Any:
    import pyarrow as pa

    return pa.schema([pa.field(n, _arrow_type(t)) for n, t in TABLE_COLUMNS[table]],
                     metadata={k.encode(): v.encode() for k, v in (metadata or {}).items()})


def table_kind(name: str) -> str:
    return "early" if name.startswith("early_w") else name


class ChunkedParquetWriter:
    """Buffer rows column-wise and write a row group every ``rows_per_group`` rows.

    Writes to ``<path>.tmp`` and renames on :meth:`close`, so a crashed run never leaves a partial file under the
    final name (resumability relies on this). Compression: zstd.
    """

    def __init__(self, path: str | Path, table: str, rows_per_group: int = 200_000,
                 metadata: dict[str, str] | None = None, compression: str = "zstd") -> None:
        import pyarrow.parquet as pq

        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.tmp = self.path.with_name(self.path.name + ".tmp")
        self.schema = arrow_schema(table, metadata)
        self.names = [n for n, _ in TABLE_COLUMNS[table]]
        self.rows_per_group = rows_per_group
        self.buf: dict[str, list[Any]] = {n: [] for n in self.names}
        self.n_buf = 0
        self.rows = 0
        self._writer = pq.ParquetWriter(str(self.tmp), self.schema, compression=compression)

    def append(self, row: dict[str, Any]) -> None:
        for n in self.names:
            self.buf[n].append(row[n])
        self.n_buf += 1
        if self.n_buf >= self.rows_per_group:
            self._flush()

    def _flush(self) -> None:
        import pyarrow as pa

        if not self.n_buf:
            return
        tbl = pa.Table.from_pydict(self.buf, schema=self.schema)
        self._writer.write_table(tbl, row_group_size=self.n_buf)
        self.rows += self.n_buf
        self.buf = {n: [] for n in self.names}
        self.n_buf = 0

    def close(self) -> int:
        self._flush()
        self._writer.close()
        os.replace(self.tmp, self.path)
        return self.rows

    def abort(self) -> None:
        try:
            self._writer.close()
        finally:
            self.tmp.unlink(missing_ok=True)
