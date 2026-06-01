"""Provenance manifests — every built polygon must travel with one.

A manifest records exactly how a polygon was built: source dataset (with
version + URL), recipe + parameters, build date, package version, git commit.
Reading a manifest + re-running with the same params should give bit-identical
output (for raster-based recipes; vector-API recipes depend on EEA backend).
"""
from __future__ import annotations

import json
import subprocess
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class Manifest:
    country: str
    crop: str
    source: str           # e.g. "worldcereal_v100", "cdl_2024", "corine_2018"
    source_url: str
    recipe: str           # "pixel_mask" or "admin_boundary"
    recipe_params: dict[str, Any]
    build_date: str       # ISO 8601, passed in by caller (Date.now is hostile in some contexts)
    package_version: str
    git_commit: str | None = None
    notes: str = ""
    extras: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> Manifest:
        known = {
            "country", "crop", "source", "source_url", "recipe",
            "recipe_params", "build_date", "package_version", "git_commit",
            "notes", "extras",
        }
        kwargs = {k: v for k, v in d.items() if k in known}
        return cls(**kwargs)


def detect_git_commit(cwd: Path | None = None) -> str | None:
    """Return the short git SHA of `cwd`, or None if not a repo / git missing."""
    cwd = cwd or Path.cwd()
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=cwd,
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
        return out or None
    except (FileNotFoundError, subprocess.CalledProcessError):
        return None


def write_manifest(manifest: Manifest, polygon_path: Path) -> Path:
    """Write a sidecar `<polygon_path>.manifest.json`. Returns the manifest path."""
    polygon_path = Path(polygon_path)
    manifest_path = polygon_path.with_suffix(polygon_path.suffix + ".manifest.json")
    manifest_path.write_text(
        json.dumps(manifest.to_dict(), indent=2, sort_keys=False),
        encoding="utf-8",
    )
    return manifest_path


def read_manifest(manifest_path: Path) -> Manifest:
    """Read a sidecar manifest."""
    data = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    return Manifest.from_dict(data)
