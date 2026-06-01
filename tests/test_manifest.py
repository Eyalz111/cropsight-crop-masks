"""Tests for the provenance manifest layer."""
from __future__ import annotations

import json

from cropsight_masks.manifest import Manifest, read_manifest, write_manifest


def test_manifest_round_trip(tmp_path):
    m = Manifest(
        country="Kenya",
        crop="maize",
        source="worldcereal_v100",
        source_url="https://zenodo.org/records/7875105",
        recipe="pixel_mask",
        recipe_params={"density_threshold": 0.10, "buffer_km": 5.0},
        build_date="2026-06-01T00:00:00+00:00",
        package_version="0.1.0",
        git_commit="abc1234",
        notes="round-trip test",
    )
    polygon_path = tmp_path / "kenya_maize.geojson"
    polygon_path.write_text('{"type": "FeatureCollection", "features": []}')
    manifest_path = write_manifest(m, polygon_path)
    assert manifest_path == polygon_path.with_suffix(".geojson.manifest.json")
    assert manifest_path.exists()
    loaded = read_manifest(manifest_path)
    assert loaded == m


def test_manifest_serializes_to_json(tmp_path):
    m = Manifest(
        country="Italy",
        crop="wine",
        source="corine_2018",
        source_url="https://image.discomap.eea.europa.eu/...",
        recipe="vector_clip",
        recipe_params={"corine_class": 221},
        build_date="2026-06-01T00:00:00+00:00",
        package_version="0.1.0",
    )
    p = tmp_path / "italy.geojson"
    p.write_text("{}")
    mp = write_manifest(m, p)
    data = json.loads(mp.read_text())
    assert data["country"] == "Italy"
    assert data["recipe_params"]["corine_class"] == 221
