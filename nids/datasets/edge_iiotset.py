"""Edge-IIoTset labelling (per capture file + attacker hosts).

Layout of the Kaggle copy (verified 2026-11-19):
    Edge-IIoTset dataset/Normal traffic/<sensor>/<sensor>.pcap (+ .csv)     -> benign
    Edge-IIoTset dataset/Attack traffic/<attack name>.pcap (+ <attack>.csv)  -> one attack type per file

The CSVs cannot label individual flows: `frame.time` has lost its date, UDP has a single `udp.port`
column, and every row of an attack CSV carries the file's attack label. Attack captures also contain the
normal sensor traffic that kept running during the attack. Therefore:

* flows in a NORMAL capture are benign;
* in an ATTACK capture, a flow is labelled with the file's attack type iff one endpoint is an *attacker
  host*: an address seen in that attack file's CSV but never in any normal-traffic CSV (unicast only);
* any other flow in an attack capture is `unknown` (excluded from training/evaluation, never assumed
  benign or malicious).

These are weak labels (PROJECT CHOICE): a device that only talks during an attack window would be counted as
an attacker. `attacker_report()` lists the inferred attacker hosts per file for review in notebook 04, and
`overrides` can pin them manually.
"""

from __future__ import annotations

import csv
import ipaddress
import re
from collections.abc import Iterable, Mapping
from pathlib import Path

from nids.datasets.labels import LabelMatch
from nids.datasets.taxonomy import Taxonomy

DATASET = "edge_iiotset"
_IP_COLS = ("ip.src_host", "ip.dst_host")


def _usable(addr: str) -> str | None:
    """Normalised unicast address, or None for junk / broadcast / multicast / unspecified values."""
    try:
        ip = ipaddress.ip_address(addr.strip())
    except ValueError:
        return None
    if ip.is_multicast or ip.is_unspecified or ip.is_loopback or str(ip) == "255.255.255.255":
        return None
    if ip.version == 4 and str(ip).endswith(".255"):
        return None  # subnet broadcast in the /24 testbed
    return str(ip)


def csv_hosts(path: str | Path, max_rows: int | None = None) -> set[str]:
    """Unicast addresses in ip.src_host / ip.dst_host. Rows whose columns are shifted (e.g. an unquoted
    comma in frame.time) simply fail address parsing and are skipped."""
    hosts: set[str] = set()
    with open(path, newline="", encoding="utf-8", errors="replace") as fh:
        reader = csv.reader(fh)
        header = next(reader, [])
        idx = [header.index(c) for c in _IP_COLS if c in header]
        if not idx:
            return hosts
        for n, row in enumerate(reader):
            if max_rows is not None and n >= max_rows:
                break
            for i in idx:
                if i < len(row):
                    h = _usable(row[i])
                    if h is not None:
                        hosts.add(h)
    return hosts


def attack_name(capture: Path) -> str:
    """Raw label from an attack capture file name: 'XSS attacks.pcap' -> 'XSS attacks'."""
    return re.sub(r"\s+", " ", capture.stem.replace("_", " ")).strip()


def matching_csv(capture: Path) -> Path | None:
    """The CSV that belongs to a capture: same stem, or same stem with '_' instead of ' ' (the Kaggle copy names
    'XSS attacks.pcap' / 'XSS_attack.csv'), compared on a normalised key."""
    def key(p: Path) -> str:
        k = re.sub(r"[^a-z0-9]", "", p.stem.lower())
        return re.sub(r"(attacks?)$", "", k)

    want = key(capture)
    csvs = sorted(capture.parent.glob("*.csv"))
    for c in csvs:
        if key(c) == want:
            return c
    # e.g. 'MITM (ARP spoofing + DNS) Attack.pcap' <-> 'MITM_attack.csv': accept a UNIQUE prefix match
    pref = [c for c in csvs if key(c) and (want.startswith(key(c)) or key(c).startswith(want))]
    return pref[0] if len(pref) == 1 else None


class FileLabel:
    """LabelIndex for one capture file."""

    def __init__(self, raw: str, category: str, source: str, attackers: frozenset[str] | None) -> None:
        self.raw, self.category, self.source, self.attackers = raw, category, source, attackers

    def lookup(self, flow_key: tuple[object, ...], first_ts_us: int) -> LabelMatch | None:
        if self.attackers is None:  # normal capture: everything benign
            return LabelMatch(self.raw, self.category, self.source)
        _, a, b = flow_key
        ips = {str(a[0]), str(b[0])}  # type: ignore[index]
        if ips & self.attackers:
            return LabelMatch(self.raw, self.category, self.source)
        return None  # background traffic inside an attack capture -> unknown


def build_indexes(captures: Iterable[Path], taxonomy: Taxonomy,
                  overrides: Mapping[str, Iterable[str]] | None = None,
                  max_csv_rows: int | None = None) -> tuple[dict[str, FileLabel], dict[str, object]]:
    """Return ({capture path: FileLabel}, report). `overrides` maps an attack capture file name to attacker IPs."""
    caps = [Path(c) for c in captures]
    normal = [c for c in caps if "normal traffic" in str(c).lower()]
    attack = [c for c in caps if "attack traffic" in str(c).lower()]
    normal_hosts: set[str] = set()
    for c in normal:
        csvp = matching_csv(c)
        if csvp is not None:
            normal_hosts |= csv_hosts(csvp, max_csv_rows)
    out: dict[str, FileLabel] = {}
    report: dict[str, object] = {"normal_files": len(normal), "normal_hosts": sorted(normal_hosts), "attack_files": {}}
    for c in normal:
        out[str(c)] = FileLabel("normal", "benign", c.name, None)
    for c in attack:
        raw = attack_name(c)
        cat = taxonomy.category(DATASET, raw)
        if overrides and c.name in overrides:
            attackers = {h for h in (_usable(x) for x in overrides[c.name]) if h}
            how = "override"
        else:
            csvp = matching_csv(c)
            attackers = (csv_hosts(csvp, max_csv_rows) - normal_hosts) if csvp is not None else set()
            how = f"csv:{csvp.name}" if csvp is not None else "no csv -> all flows unknown"
        out[str(c)] = FileLabel(raw, cat, c.name, frozenset(attackers))
        report["attack_files"][c.name] = {  # type: ignore[index]
            "label": raw, "category": cat, "attackers": sorted(attackers), "n_attackers": len(attackers), "source": how}
    return out, report
