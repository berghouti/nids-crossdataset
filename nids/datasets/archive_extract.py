"""Extract features from large capture ARCHIVES (zip / rar) one member at a time, without unpacking them fully.

Built for CSE-CIC-IDS2018 (public S3 bucket, one ~40-60 GB ``pcap.zip`` per capture day holding ~445 per-host
captures, mostly without a file extension; one day is a ``.rar``), and usable for any archive of captures.

Output is identical to Kaggle notebook 03 (same ``process_capture``): ``<out>/<dataset>/<table>/<capture_id>.parquet``,
``<out>/<dataset>/_done/<capture_id>.json`` and ``<out>/extraction_summary.json``, so notebooks 04/05 consume it
unchanged. Labels are NOT joined here (``label`` = ``unknown``): every row keeps its flow key and ``first_ts_us`` so a
label join can be applied afterwards without re-reading the captures.

Design for flaky environments (Colab): per-member resumability (``_done`` markers), atomic publication of each
member's outputs to the persistent output directory, bounded local disk (one archive + ``workers + 1`` extracted
members), and an output budget stop.
"""

from __future__ import annotations

import io
import json
import multiprocessing as mp
import re
import shutil
import subprocess
import time
import urllib.parse
import urllib.request
import zipfile
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from nids.datasets.pipeline import PIPELINE_VERSION, done_marker, process_capture

try:  # network XML: prefer the hardened parser (installed by the Colab notebook)
    from defusedxml import ElementTree as ET  # type: ignore[import-untyped,unused-ignore]
except ImportError:  # stdlib expat >= 2.4.1 limits entity expansion and never fetches external entities
    import xml.etree.ElementTree as ET  # noqa: N814
from nids.features.early import SCHEMA
from nids.features.flows import DEFAULT_ACTIVE_TIMEOUT_US, DEFAULT_IDLE_TIMEOUT_US

PCAP_MAGICS = {bytes.fromhex(m) for m in ("d4c3b2a1", "a1b2c3d4", "4d3cb2a1", "a1b23c4d", "0a0d0d0a")}
ALL_TABLES = ("early_w1", "early_w3", "early_w5", "early_w10", "early_w20", "flows", "seq")
CSE2018_BUCKET = "https://cse-cic-ids2018.s3.ca-central-1.amazonaws.com/"
CSE2018_PREFIX = "Original Network Traffic and Log data/"


# --------------------------------------------------------------------------------------------- S3 listing
@dataclass(frozen=True)
class RemoteObject:
    key: str
    size: int
    url: str

    @property
    def day(self) -> str:
        """Second-to-last path component, e.g. 'Friday-16-02-2018' for '.../Friday-16-02-2018/pcap.zip'."""
        parts = self.key.rstrip("/").split("/")
        return parts[-2] if len(parts) >= 2 else parts[-1]


def list_s3(bucket_url: str = CSE2018_BUCKET, prefix: str = CSE2018_PREFIX,
            name_re: str = r"/pcap\.(zip|rar)$", timeout: float = 60.0) -> list[RemoteObject]:
    """List a PUBLIC S3 bucket with the unsigned ListObjectsV2 REST call (no AWS credentials or CLI needed)."""
    ns = {"s3": "http://s3.amazonaws.com/doc/2006-03-01/"}
    out: list[RemoteObject] = []
    token: str | None = None
    while True:
        q = {"list-type": "2", "prefix": prefix, "max-keys": "1000"}
        if token:
            q["continuation-token"] = token
        with urllib.request.urlopen(bucket_url + "?" + urllib.parse.urlencode(q), timeout=timeout) as r:
            root = ET.fromstring(r.read())
        for c in root.findall("s3:Contents", ns):
            key = c.findtext("s3:Key", "", ns)
            if re.search(name_re, key):
                out.append(RemoteObject(key, int(c.findtext("s3:Size", "0", ns)),
                                        bucket_url + urllib.parse.quote(key)))
        if root.findtext("s3:IsTruncated", "false", ns) != "true":
            break
        token = root.findtext("s3:NextContinuationToken", None, ns)
    return sorted(out, key=lambda o: o.key)


# --------------------------------------------------------------------------------------------- archives
class HttpRangeFile(io.RawIOBase):
    """Read-only, seekable file over HTTP range requests: lets zipfile read single members of a REMOTE archive
    (central directory + the member's bytes only) without downloading the whole archive."""

    def __init__(self, url: str, timeout: float = 120.0) -> None:
        super().__init__()
        self.url, self.timeout, self.pos = url, timeout, 0
        with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=timeout) as r:
            self.size = int(r.headers["Content-Length"])

    def readable(self) -> bool:
        return True

    def seekable(self) -> bool:
        return True

    def tell(self) -> int:
        return self.pos

    def seek(self, offset: int, whence: int = 0) -> int:
        self.pos = offset if whence == 0 else self.pos + offset if whence == 1 else self.size + offset
        return self.pos

    def readinto(self, b: Any) -> int:
        n = min(len(b), self.size - self.pos)
        if n <= 0:
            return 0
        req = urllib.request.Request(self.url, headers={"Range": f"bytes={self.pos}-{self.pos + n - 1}"})
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
            data = r.read()
        b[: len(data)] = data
        self.pos += len(data)
        return len(data)


Archive = Path | str  # local path, or http(s) URL of a remote .zip


def _is_remote(archive: Archive) -> bool:
    return isinstance(archive, str) and archive.startswith(("http://", "https://"))


def _is_zip(archive: Archive) -> bool:
    if _is_remote(archive):
        return urllib.parse.urlparse(str(archive)).path.lower().endswith(".zip")
    return zipfile.is_zipfile(archive)


def _open_zip(archive: Archive) -> zipfile.ZipFile:
    if _is_remote(archive):
        return zipfile.ZipFile(io.BufferedReader(HttpRangeFile(str(archive)), 8 << 20))
    return zipfile.ZipFile(archive)


@dataclass(frozen=True)
class Member:
    name: str  # path inside the archive
    size: int  # uncompressed size (0 if unknown)


def _rar_tool() -> str:
    for t in ("unrar", "7z"):
        if shutil.which(t):
            return t
    raise RuntimeError("RAR archive: install unrar (apt-get install -y unrar) or p7zip-full")


def list_members(archive: Archive) -> list[Member]:
    """Regular files in a zip (local or remote URL) or local rar archive; directories skipped."""
    if _is_zip(archive):
        with _open_zip(archive) as z:
            return [Member(i.filename, i.file_size) for i in z.infolist() if not i.is_dir()]
    archive = Path(archive)
    if archive.suffix.lower() == ".rar":
        tool = _rar_tool()
        if tool == "unrar":
            names = subprocess.run(["unrar", "lb", str(archive)], check=True, capture_output=True,
                                   text=True).stdout.splitlines()
            return [Member(n, 0) for n in names if n and not n.endswith("/")]
        out = subprocess.run(["7z", "l", "-slt", str(archive)], check=True, capture_output=True, text=True).stdout
        members: list[Member] = []
        cur: dict[str, str] = {}
        for line in out.splitlines() + [""]:
            if not line.strip():
                if cur.get("Path") and cur.get("Folder") != "+" and cur.get("Path") != str(archive):
                    members.append(Member(cur["Path"], int(cur.get("Size") or 0)))
                cur = {}
            elif " = " in line:
                k, v = line.split(" = ", 1)
                cur[k] = v
        return members
    raise ValueError(f"unsupported archive type: {archive.name}")


def extract_member(archive: Archive, member: str, dest_dir: Path) -> Path:
    """Extract ONE member to dest_dir (flat file name), streaming; returns the extracted path."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    target = dest_dir / re.sub(r"[^A-Za-z0-9._-]+", "_", Path(member).name)
    tmp = target.with_suffix(target.suffix + ".part")
    if _is_zip(archive):
        with _open_zip(archive) as z, z.open(member) as src, open(tmp, "wb") as dst:
            shutil.copyfileobj(src, dst, 16 << 20)
    elif Path(archive).suffix.lower() == ".rar":
        archive = Path(archive)
        tool = _rar_tool()
        cmd = (["unrar", "p", "-inul", str(archive), member] if tool == "unrar"
               else ["7z", "x", "-so", str(archive), member])
        with open(tmp, "wb") as dst:
            subprocess.run(cmd, check=True, stdout=dst)
    else:
        raise ValueError(f"unsupported archive type: {archive}")
    tmp.replace(target)
    return target


def is_capture(path: Path) -> bool:
    """pcap / pcapng by magic number (CSE-2018 member names have no extension)."""
    with open(path, "rb") as fh:
        return fh.read(4) in PCAP_MAGICS


def capture_id_for(day: str, member: str) -> str:
    """Stable capture id '<day>__<member path>' (same sanitising as nids.datasets.pipeline.capture_id)."""
    return re.sub(r"[^A-Za-z0-9._-]+", "_", "__".join((day, *Path(member).parts)))


# --------------------------------------------------------------------------------------------- processing
@dataclass
class ExtractConfig:
    dataset: str = "cse_cic_ids2018"
    windows: tuple[int, ...] = (1, 3, 5, 10, 20)
    keep_tables: tuple[str, ...] = ALL_TABLES  # drop tables you do not need to save output space
    idle_timeout_us: int = DEFAULT_IDLE_TIMEOUT_US
    active_timeout_us: int = DEFAULT_ACTIVE_TIMEOUT_US
    flush_incomplete: bool = True
    seq_len: int = 32
    rows_per_group: int = 200_000
    max_packets_per_member: int | None = None  # None = whole capture; set e.g. 2_000_000 for a quick trial run
    workers: int = 2
    output_budget_gb: float = 14.0  # stop scheduling members once the published output reaches this size


def _process_one(args: tuple[str, str, str, str, dict[str, Any]]) -> dict[str, Any]:
    """Worker: features for one extracted member into a private staging dir, then publish atomically."""
    path, cap_id, stage_root, out_root, cfg_d = args
    cfg = ExtractConfig(**cfg_d)
    stage = Path(stage_root) / cap_id
    shutil.rmtree(stage, ignore_errors=True)
    try:
        res = process_capture(path, stage, cfg.dataset, cap_id, None, cfg.windows,
                              idle_timeout_us=cfg.idle_timeout_us, active_timeout_us=cfg.active_timeout_us,
                              flush_incomplete=cfg.flush_incomplete, seq_len=cfg.seq_len,
                              rows_per_group=cfg.rows_per_group, max_packets=cfg.max_packets_per_member,
                              extra_metadata={"label_status": "unlabelled: join labels in a later step"})
        publish(stage, Path(out_root) / cfg.dataset, cap_id, cfg.keep_tables)
        return res
    finally:
        shutil.rmtree(stage, ignore_errors=True)
        Path(path).unlink(missing_ok=True)


def publish(stage: Path, dest: Path, cap_id: str, keep_tables: Sequence[str]) -> None:
    """Copy one member's tables to the persistent output, then its _done marker LAST (so a crash mid-copy never
    leaves a marker for incomplete output). Tables not in keep_tables are not copied."""
    for table_dir in sorted(p for p in stage.iterdir() if p.is_dir() and p.name != "_done"):
        if table_dir.name not in keep_tables:
            continue
        for f in table_dir.glob("*.parquet"):
            (dest / table_dir.name).mkdir(parents=True, exist_ok=True)
            tmp = dest / table_dir.name / (f.name + ".part")
            shutil.copyfile(f, tmp)
            tmp.replace(dest / table_dir.name / f.name)
    marker = done_marker(stage, cap_id)
    (dest / "_done").mkdir(parents=True, exist_ok=True)
    tmp = dest / "_done" / (marker.name + ".part")
    shutil.copyfile(marker, tmp)
    tmp.replace(dest / "_done" / marker.name)


def dir_gb(path: Path) -> float:
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file()) / 2**30 if path.exists() else 0.0


def process_archive(archive: Archive, day: str, out_root: Path, work_dir: Path, cfg: ExtractConfig,
                    log: Callable[[str], None] = print, max_members: int | None = None) -> dict[str, Any]:
    """Extract features for every capture member of one archive (local path, or URL of a remote zip: then only
    the members' bytes are fetched). Resumable: members whose _done marker exists in out_root are skipped.
    `max_members` limits the run (trial). Returns a run report for this archive."""
    out_ds = out_root / cfg.dataset
    members = list_members(archive)
    todo = [m for m in members if not done_marker(out_ds, capture_id_for(day, m.name)).exists()]
    if max_members is not None:
        todo = todo[:max_members]
    log(f"{day}: {len(members)} members, {len(members) - len(todo)} already done, {len(todo)} to process")
    extract_dir, stage_dir = work_dir / "extract", work_dir / "stage"
    report: dict[str, Any] = {"day": day, "archive": str(archive).rsplit("/", 1)[-1], "members": len(members), "processed": 0,
                              "skipped_not_capture": [], "errors": [], "budget_stop": None}
    # fork (as notebook 03): forkserver/spawn re-import __main__, which fails for notebooks / stdin programs.
    ctx = mp.get_context("fork")
    with ctx.Pool(max(1, cfg.workers)) as pool:
        pending: list[tuple[str, Any]] = []

        def collect(block: bool) -> None:
            for item in list(pending):
                name, ar = item
                if not block and not ar.ready():
                    continue
                pending.remove(item)
                try:
                    r = ar.get()
                    report["processed"] += 1
                    cs = r["capture_stats"]
                    log(f"  done {name}: {cs['frames']} frames, malformed={cs['malformed']} rows={r['rows'].get('flows', 0)} "
                        f"flows in {r['seconds']}s")
                except Exception as e:  # noqa: BLE001 - one bad member must not stop the archive
                    report["errors"].append({"member": name, "error": f"{type(e).__name__}: {e}"})
                    log(f"  ERROR {name}: {e}")

        for m in todo:
            if dir_gb(out_root) >= cfg.output_budget_gb:
                report["budget_stop"] = f"output reached {cfg.output_budget_gb} GB"
                log("  BUDGET STOP: " + report["budget_stop"])
                break
            while len(pending) >= cfg.workers:  # bound local disk: at most `workers` members extracted + 1
                collect(block=False)
                time.sleep(0.2)
            path = extract_member(archive, m.name, extract_dir)
            if not is_capture(path):
                report["skipped_not_capture"].append(m.name)
                path.unlink(missing_ok=True)
                continue
            cid = capture_id_for(day, m.name)
            pending.append((m.name, pool.apply_async(_process_one, ((str(path), cid, str(stage_dir), str(out_root),
                                                                       cfg.__dict__),))))
        while pending:
            collect(block=False)
            time.sleep(0.2)
    return report


def write_summary(out_root: Path, cfg: ExtractConfig, runs: list[dict[str, Any]], env: dict[str, Any],
                  labels: dict[str, Any] | None = None, notebook: str = "colab_archive_extraction") -> Path:
    """extraction_summary.json in the exact shape notebook 03 writes (aggregated over ALL _done markers)."""
    markers = [json.loads(p.read_text()) for p in sorted(out_root.glob("*/_done/*.json"))]
    agg: dict[str, dict[str, Any]] = {}
    seen: dict[str, set[str]] = {}
    for m in markers:
        a = agg.setdefault(m["dataset"], {"files": 0, "frames": 0, "ok": 0, "malformed": 0, "non_ip": 0,
                                          "fragments": 0, "matched": 0, "unmatched": 0, "rows": {}})
        base = m.get("base_capture") or m["capture_file"]  # a sharded capture counts once
        if base not in seen.setdefault(m["dataset"], set()):
            seen[m["dataset"]].add(base)
            a["files"] += 1
        for k in ("frames", "ok", "malformed", "non_ip", "fragments"):
            a[k] += m["capture_stats"][k]
        a["matched"] += m["label_lookups"]["matched"]
        a["unmatched"] += m["label_lookups"]["unmatched"]
        for t, n in m["rows"].items():
            if t in cfg.keep_tables:
                a["rows"][t] = a["rows"].get(t, 0) + n
    label_cfg = labels or {"kind": "none", "note": "label join pending"}
    summary = {"created": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "notebook": notebook, "env": env,
               "pipeline_version": PIPELINE_VERSION, "schema": {"id": SCHEMA.schema_id, "fingerprint": SCHEMA.fingerprint},
               "config": {"windows": list(cfg.windows), "idle_timeout_us": cfg.idle_timeout_us,
                          "active_timeout_us": cfg.active_timeout_us, "flush_incomplete": cfg.flush_incomplete,
                          "seq_len": cfg.seq_len, "max_packets_per_file": cfg.max_packets_per_member, "seed": 1337,
                          "keep_tables": list(cfg.keep_tables),
                          "datasets": {cfg.dataset: {"labels": {k: v for k, v in label_cfg.items() if k != "calibration"}}}},
               "calibration": label_cfg.get("calibration", {}), "aggregate": agg,
               "errors": [e for r in runs for e in r.get("errors", [])],
               "budget_stop": next((r["budget_stop"] for r in runs if r.get("budget_stop")), None), "smoke": False,
               "archive_runs": runs}
    path = out_root / "extraction_summary.json"
    tmp = path.with_suffix(".json.part")
    tmp.write_text(json.dumps(summary, indent=1, default=str))
    tmp.replace(path)
    return path


def iter_todo_archives(objects: Sequence[RemoteObject], state: dict[str, Any]) -> Iterator[RemoteObject]:
    """Archives not yet marked complete in the run state (resumable across Colab sessions)."""
    for o in objects:
        if not state.get("archives", {}).get(o.key, {}).get("complete"):
            yield o
