from __future__ import annotations

import io
import json
import zipfile
from pathlib import Path
from typing import Any

import pyarrow.parquet as pq
import pytest

from nids.datasets import archive_extract as ax
from nids.datasets.pipeline import process_capture
from nids.features.pcap import write_pcap
from nids.testing.packets import ACK, PSH, SYN, Pkt


def capture_bytes(tmp: Path, host: str, n: int, t0: int) -> bytes:
    pk, t, srv = [], t0, "172.31.69.25"
    for i in range(n):
        sp = 40000 + i
        for p in (Pkt(host, srv, 6, sp, 80, SYN, 64240), Pkt(srv, host, 6, 80, sp, SYN | ACK, 65160),
                  Pkt(host, srv, 6, sp, 80, ACK, 502), Pkt(host, srv, 6, sp, 80, PSH | ACK, 502, 100)):
            pk.append((t, p.to_bytes()))
            t += 10_000
    f = tmp / f"_{host}.pcap"
    write_pcap(f, pk)
    return f.read_bytes()


def make_zip(tmp: Path) -> Path:
    z = tmp / "pcap.zip"
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("pcap/", b"")
        zf.writestr("pcap/capPC1-172.31.64.31", capture_bytes(tmp, "172.31.64.31", 30, 1_518_790_000_000_000))  # no ext
        zf.writestr("pcap/UCAP172.31.69.25-part1.pcap", capture_bytes(tmp, "172.31.64.40", 20, 1_518_790_100_000_000))
        zf.writestr("pcap/readme.txt", b"not a capture")
    return z


def test_members_magic_and_ids(tmp_path: Path) -> None:
    z = make_zip(tmp_path)
    names = [m.name for m in ax.list_members(z)]
    assert names == ["pcap/capPC1-172.31.64.31", "pcap/UCAP172.31.69.25-part1.pcap", "pcap/readme.txt"]
    p = ax.extract_member(z, "pcap/capPC1-172.31.64.31", tmp_path / "x")
    assert ax.is_capture(p) and not ax.is_capture(ax.extract_member(z, "pcap/readme.txt", tmp_path / "x"))
    assert ax.capture_id_for("Friday-16-02-2018", "pcap/capPC1-172.31.64.31") == "Friday-16-02-2018__pcap__capPC1-172.31.64.31"


def test_process_archive_matches_notebook03_layout_and_resumes(tmp_path: Path) -> None:
    z = make_zip(tmp_path)
    out, work = tmp_path / "out", tmp_path / "work"
    cfg = ax.ExtractConfig(workers=2, keep_tables=("early_w5", "flows"))
    rep = ax.process_archive(z, "Friday-16-02-2018", out, work, cfg, log=lambda s: None)
    assert rep["processed"] == 2 and rep["errors"] == [] and rep["skipped_not_capture"] == ["pcap/readme.txt"]
    ds = out / "cse_cic_ids2018"
    cid = "Friday-16-02-2018__pcap__capPC1-172.31.64.31"
    assert sorted(p.name for p in ds.iterdir()) == ["_done", "early_w5", "flows"]  # dropped tables not published
    assert (ds / "_done" / f"{cid}.json").exists() and not list(work.rglob("*.pcap*"))  # local scratch cleaned
    # identical rows to a direct process_capture run (what notebook 03 would produce)
    direct = tmp_path / "direct"
    raw = tmp_path / "raw"
    raw.write_bytes(zipfile.ZipFile(z).read("pcap/capPC1-172.31.64.31"))
    process_capture(raw, direct, "cse_cic_ids2018", cid, None)
    a = pq.read_table(ds / "flows" / f"{cid}.parquet").to_pandas()
    b = pq.read_table(direct / "flows" / f"{cid}.parquet").to_pandas()
    assert len(a) == len(b) == 30 and a.drop(columns=[]).equals(b) and set(a["label"]) == {"unknown"}
    rep2 = ax.process_archive(z, "Friday-16-02-2018", out, work, cfg, log=lambda s: None)
    assert rep2["processed"] == 0  # resumed: everything already done
    summ = json.loads(ax.write_summary(out, cfg, [rep], {"platform": "test"}).read_text())
    agg = summ["aggregate"]["cse_cic_ids2018"]
    assert agg["files"] == 2 and agg["rows"] == {"early_w5": 50, "flows": 50} and summ["schema"]["fingerprint"]


def test_budget_stop(tmp_path: Path) -> None:
    z = make_zip(tmp_path)
    rep = ax.process_archive(z, "D", tmp_path / "o", tmp_path / "w", ax.ExtractConfig(workers=1, output_budget_gb=0.0),
                             log=lambda s: None)
    assert rep["budget_stop"] and rep["processed"] == 0


def test_list_s3_parses_and_paginates(monkeypatch: pytest.MonkeyPatch) -> None:
    pages = [
        b'<?xml version="1.0"?><ListBucketResult xmlns="http://s3.amazonaws.com/doc/2006-03-01/"><IsTruncated>true</IsTruncated>'
        b"<NextContinuationToken>T1</NextContinuationToken><Contents><Key>P/Friday-16-02-2018/pcap.zip</Key><Size>38535667707</Size></Contents>"
        b"<Contents><Key>P/Friday-16-02-2018/logs.zip</Key><Size>1</Size></Contents></ListBucketResult>",
        b'<?xml version="1.0"?><ListBucketResult xmlns="http://s3.amazonaws.com/doc/2006-03-01/"><IsTruncated>false</IsTruncated>'
        b"<Contents><Key>P/Tuesday-20-02-2018/pcap.rar</Key><Size>44391980380</Size></Contents></ListBucketResult>"]
    seen: list[str] = []

    def fake(url: str, timeout: float = 0) -> Any:
        seen.append(url)
        return io.BytesIO(pages[len(seen) - 1])

    monkeypatch.setattr(ax.urllib.request, "urlopen", fake)
    objs = ax.list_s3("https://b/", "P/")
    assert [(o.day, o.size) for o in objs] == [("Friday-16-02-2018", 38535667707), ("Tuesday-20-02-2018", 44391980380)]
    assert "continuation-token=T1" in seen[1] and objs[1].url.endswith("Tuesday-20-02-2018/pcap.rar")


def test_remote_zip_via_http_range(tmp_path: Path) -> None:
    """Trial path: members read straight from a remote zip with Range requests (no archive download)."""
    import http.server
    import threading

    z = make_zip(tmp_path)
    data = z.read_bytes()
    ranges: list[str] = []

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a: Any) -> None:
            pass

        def do_HEAD(self) -> None:
            self.send_response(200)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()

        def do_GET(self) -> None:
            rng = self.headers.get("Range")
            assert rng, "full download attempted"
            ranges.append(rng)
            a, b = (int(x) for x in rng.split("=")[1].split("-"))
            chunk = data[a:b + 1]
            self.send_response(206)
            self.send_header("Content-Length", str(len(chunk)))
            self.end_headers()
            self.wfile.write(chunk)

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        url = f"http://127.0.0.1:{srv.server_port}/x/Friday-16-02-2018/pcap.zip"
        assert [m.name for m in ax.list_members(url)][:1] == ["pcap/capPC1-172.31.64.31"]
        rep = ax.process_archive(url, "Friday-16-02-2018", tmp_path / "o", tmp_path / "w", ax.ExtractConfig(workers=1),
                                 log=lambda s: None, max_members=1)
        assert rep["processed"] == 1 and ranges
        assert (tmp_path / "o" / "cse_cic_ids2018" / "_done" / "Friday-16-02-2018__pcap__capPC1-172.31.64.31.json").exists()
    finally:
        srv.shutdown()
