"""Load and fingerprint feature schemas (configs/features/*.yaml)."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
SCHEMA_DIR = REPO_ROOT / "configs" / "features"


@dataclass(frozen=True)
class FeatureSchema:
    schema_id: str
    version: int
    max_window: int
    names: tuple[str, ...]

    @property
    def num_features(self) -> int:
        return len(self.names)

    def index(self, name: str) -> int:
        return self.names.index(name)

    @property
    def fingerprint(self) -> str:
        """Stable hash of the parts of the schema that affect model compatibility."""
        canon = json.dumps(
            {"schema_id": self.schema_id, "version": self.version, "names": list(self.names)},
            sort_keys=True,
        )
        return hashlib.sha256(canon.encode()).hexdigest()[:16]


def load_schema(schema_id: str = "early_v1", directory: Path | None = None) -> FeatureSchema:
    path = (directory or SCHEMA_DIR) / f"{schema_id}.yaml"
    raw = yaml.safe_load(path.read_text())
    feats = sorted(raw["features"], key=lambda f: f["index"])
    for expected, f in enumerate(feats):
        if f["index"] != expected:
            raise ValueError(f"{path}: feature indices must be contiguous from 0 (got {f['index']})")
    names = tuple(str(f["name"]) for f in feats)
    if len(set(names)) != len(names):
        raise ValueError(f"{path}: duplicate feature names")
    if raw["schema_id"] != schema_id:
        raise ValueError(f"{path}: schema_id mismatch")
    return FeatureSchema(
        schema_id=raw["schema_id"],
        version=int(raw["version"]),
        max_window=int(raw["max_window"]),
        names=names,
    )
