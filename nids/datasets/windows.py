"""Rule-based labelling: attacker/victim hosts + attack time windows.

Used where flow CSVs lack identifiers (most CSE-CIC-IDS2018 days; the CNS2022 relabelling logic by Liu, Engelen
et al. is of this form) and as the documented fallback for CIC-IDS2017. The rules themselves (IPs, windows) must
come from the dataset documentation or the CNS2022 code; NONE are shipped here because they are UNVERIFIED.

Rule dict fields: ``label`` (raw label), ``attackers`` (IPs/CIDRs, required), ``victims`` (optional IPs/CIDRs),
``start`` / ``end`` (epoch seconds or timestamps parsed by :func:`parse_timestamp`, naive = UTC),
``proto`` (optional), ``resp_ports`` (optional list; matched against either endpoint port of the key).
"""

from __future__ import annotations

import ipaddress
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from nids.datasets.labels import LabelMatch, parse_proto, parse_timestamp
from nids.datasets.taxonomy import Taxonomy

Net = ipaddress.IPv4Network | ipaddress.IPv6Network


@dataclass(frozen=True)
class WindowRule:
    label: str
    category: str
    attackers: tuple[Net, ...]
    victims: tuple[Net, ...]
    start_us: int
    end_us: int
    proto: int | None
    resp_ports: frozenset[int]
    index: int


def _nets(v: object) -> tuple[Net, ...]:
    items = v if isinstance(v, list | tuple) else ([] if v is None else [v])
    return tuple(ipaddress.ip_network(str(x).strip(), strict=False) for x in items)


def _time(v: object) -> int:
    pt = parse_timestamp(str(v))
    if pt is None:
        raise ValueError(f"bad time {v!r}")
    return pt.us


def _in(addr: str, nets: tuple[Net, ...]) -> bool:
    a = ipaddress.ip_address(addr)
    return any(a.version == n.version and a in n for n in nets)


class AttackWindowIndex:
    def __init__(self, rules: Iterable[Mapping[str, object]], dataset: str, taxonomy: Taxonomy | None = None,
                 benign_otherwise: bool = False, name: str = "rules") -> None:
        tax = taxonomy or Taxonomy.load()
        self.name = name
        self.benign_otherwise = benign_otherwise
        self.rules: list[WindowRule] = []
        for i, r in enumerate(rules):
            label = str(r["label"])
            proto = r.get("proto")
            ports = r.get("resp_ports") or []
            assert isinstance(ports, list | tuple)
            self.rules.append(WindowRule(label, tax.category(dataset, label), _nets(r["attackers"]),
                                         _nets(r.get("victims")), _time(r["start"]), _time(r["end"]),
                                         parse_proto(proto) if proto is not None else None,
                                         frozenset(int(p) for p in ports), i))

    def lookup(self, flow_key: tuple[object, ...], first_ts_us: int) -> LabelMatch | None:
        proto, a, b = flow_key
        assert isinstance(a, tuple) and isinstance(b, tuple)
        for r in self.rules:
            if not (r.start_us <= first_ts_us <= r.end_us):
                continue
            if r.proto is not None and r.proto != proto:
                continue
            if r.resp_ports and a[1] not in r.resp_ports and b[1] not in r.resp_ports:
                continue
            for att, oth in ((a, b), (b, a)):
                if _in(str(att[0]), r.attackers) and (not r.victims or _in(str(oth[0]), r.victims)):
                    return LabelMatch(r.label, r.category, f"{self.name}:{r.index}")
        if self.benign_otherwise:
            return LabelMatch("Benign", "benign", f"{self.name}:default")
        return None
