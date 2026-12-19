"""Unified label taxonomy (configs/labels/taxonomy.yaml)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
TAXONOMY_PATH = REPO_ROOT / "configs" / "labels" / "taxonomy.yaml"
CATEGORIES: tuple[str, ...] = ("benign", "dos", "ddos", "portscan", "bruteforce", "botnet_c2", "web_attack",
                               "infiltration", "exploit", "malware_other", "unknown")
_NON_ALNUM = re.compile(r"[^a-z0-9]+")


def normalize_text(raw: str) -> str:
    return _NON_ALNUM.sub(" ", raw.lower()).strip()


@dataclass(frozen=True)
class _Rules:
    exact: dict[str, str]
    contains: tuple[tuple[frozenset[str], str], ...]


class Taxonomy:
    def __init__(self, raw: dict[str, Any]) -> None:
        cats = tuple(raw["categories"])
        if set(cats) != set(CATEGORIES):
            raise ValueError(f"taxonomy categories {cats} != {CATEGORIES}")
        self.version = int(raw.get("version", 1))
        self.attempted_policy = str(raw.get("attempted_policy", "unknown"))
        if self.attempted_policy not in ("unknown", "category", "benign"):
            raise ValueError(f"bad attempted_policy {self.attempted_policy}")
        self._rules: dict[str, _Rules] = {}
        dsets: dict[str, Any] = raw.get("datasets", {})
        for name, spec in dsets.items():
            spec = spec or {}
            while "inherit" in spec:
                spec = {**dsets[spec["inherit"]], **{k: v for k, v in spec.items() if k != "inherit"}}
                if spec.get("inherit") == name:
                    raise ValueError("taxonomy inherit loop")
            exact = {normalize_text(str(k)): str(v) for k, v in (spec.get("exact") or {}).items()}
            contains = tuple((frozenset(normalize_text(str(t)) for t in toks), str(cat))
                             for toks, cat in (spec.get("contains") or []))
            for cat in [*exact.values(), *(c for _, c in contains)]:
                if cat not in CATEGORIES:
                    raise ValueError(f"taxonomy dataset {name}: unknown category {cat}")
            self._rules[name] = _Rules(exact, contains)

    @classmethod
    def load(cls, path: Path | None = None) -> Taxonomy:
        return cls(yaml.safe_load((path or TAXONOMY_PATH).read_text()))

    @staticmethod
    def is_attempted(raw: str) -> bool:
        return "attempted" in normalize_text(raw).split()

    def _match(self, rules: _Rules, norm: str) -> str | None:
        if norm in rules.exact:
            return rules.exact[norm]
        words = set(norm.split())
        for toks, cat in rules.contains:
            if toks <= words:
                return cat
        return None

    def category(self, dataset: str, raw: str | None) -> str:
        """Map a raw dataset label to a unified category ('unknown' if no rule matches)."""
        if raw is None:
            return "unknown"
        norm = normalize_text(str(raw))
        attempted = "attempted" in norm.split()
        if attempted:
            if self.attempted_policy == "unknown":
                return "unknown"
            if self.attempted_policy == "benign":
                return "benign"
            norm = " ".join(w for w in norm.split() if w != "attempted")
        for name in (dataset, "default"):
            rules = self._rules.get(name)
            if rules is not None:
                cat = self._match(rules, norm)
                if cat is not None:
                    return cat
        return "unknown"

    def is_attack(self, category: str) -> bool | None:
        if category == "unknown":
            return None
        return category != "benign"
