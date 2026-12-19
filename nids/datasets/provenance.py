"""Provenance helpers for notebooks 02 and 05: manifests, checksums, disk budget, resumable download."""

from __future__ import annotations

import hashlib
import os
import shutil
import urllib.request
from collections.abc import Iterable
from pathlib import Path
from typing import Any

import yaml

CAPTURE_SUFFIXES = (".pcap", ".pcapng", ".cap", ".pcap.gz", ".pcapng.gz", ".pcap.xz")


def sha256_file(path: str | Path, chunk: int = 8 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def load_manifests(directory: str | Path) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for p in sorted(Path(directory).glob("*.yaml")):
        d = yaml.safe_load(p.read_text())
        if isinstance(d, dict) and "slug" in d:
            out[str(d["slug"])] = d
    return out


def is_capture(path: Path) -> bool:
    n = path.name.lower()
    return n.endswith(CAPTURE_SUFFIXES) or (n.startswith(("pcap", "dump")) and "." not in n)


def find_captures(root: str | Path) -> list[Path]:
    return sorted(p for p in Path(root).rglob("*") if p.is_file() and is_capture(p))


def dir_size(path: str | Path) -> int:
    return sum(p.stat().st_size for p in Path(path).rglob("*") if p.is_file())


def free_bytes(path: str | Path) -> int:
    return shutil.disk_usage(path).free


def check_budget(path: str | Path, budget_bytes: int, min_free_bytes: int) -> tuple[bool, str]:
    """True if ``path`` (a directory we write into) is within budget and the filesystem keeps a reserve."""
    used = dir_size(path) if Path(path).exists() else 0
    free = free_bytes(Path(path) if Path(path).exists() else Path(path).parent)
    if used > budget_bytes:
        return False, f"used {used / 2**30:.2f} GiB > budget {budget_bytes / 2**30:.2f} GiB"
    if free < min_free_bytes:
        return False, f"free {free / 2**30:.2f} GiB < reserve {min_free_bytes / 2**30:.2f} GiB"
    return True, f"used {used / 2**30:.2f} GiB, free {free / 2**30:.2f} GiB"


def download_resumable(url: str, dest: str | Path, chunk: int = 8 << 20, timeout: float = 60.0,
                       user_agent: str = "nids-dataset-fetch/1") -> Path:
    """Download ``url`` to ``dest`` resuming from ``dest + '.part'`` with an HTTP Range request.

    If the server ignores Range (status 200), the download restarts from zero. The final file appears only when
    complete (rename from .part). Verify the checksum separately when the publisher provides one.
    """
    dest = Path(dest)
    part = dest.with_name(dest.name + ".part")
    have = part.stat().st_size if part.exists() else 0
    req = urllib.request.Request(url, headers={"User-Agent": user_agent})
    if have:
        req.add_header("Range", f"bytes={have}-")
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 - URLs come from reviewed manifests
        status = getattr(resp, "status", 200)
        mode = "ab" if have and status == 206 else "wb"
        with open(part, mode) as f:
            while True:
                b = resp.read(chunk)
                if not b:
                    break
                f.write(b)
    os.replace(part, dest)
    return dest


def provenance_records(paths: Iterable[Path], root: Path, with_sha: bool = True) -> list[dict[str, Any]]:
    rows = []
    for p in paths:
        st = p.stat()
        rows.append({"path": str(p.relative_to(root)), "bytes": st.st_size, "mtime": int(st.st_mtime),
                     "sha256": sha256_file(p) if with_sha else None})
    return rows


_CONTAINERS = ("datasets", "notebooks", "competitions", "models")


def kaggle_input_dirs(root: str | Path) -> dict[str, Path]:
    """Map attached Kaggle inputs to their directories, for both mount layouts:

    * legacy:  /kaggle/input/<slug>
    * current: /kaggle/input/datasets/<owner>/<slug>, /kaggle/input/notebooks/<owner>/<slug>,
               /kaggle/input/competitions/<slug>

    Each input is reachable by its bare slug and by "<owner>/<slug>" (the bare slug maps to the first one found
    if two owners publish the same slug)."""
    root = Path(root)
    out: dict[str, Path] = {}
    if not root.is_dir():
        return out

    def add(owner: str | None, d: Path) -> None:
        out.setdefault(d.name, d)
        if owner:
            out.setdefault(f"{owner}/{d.name}", d)

    for top in sorted(p for p in root.iterdir() if p.is_dir()):
        if top.name not in _CONTAINERS:
            add(None, top)
        elif top.name == "competitions":
            for d in sorted(p for p in top.iterdir() if p.is_dir()):
                add(None, d)
        else:
            for owner in sorted(p for p in top.iterdir() if p.is_dir()):
                for d in sorted(p for p in owner.iterdir() if p.is_dir()):
                    add(owner.name, d)
    return out
