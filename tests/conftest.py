"""Shared test fixtures — tiny synthetic data generated at session start.

We do NOT ship binary fixture blobs. Instead each fixture builds its own
in-memory data with known properties, so tests are deterministic and the
CI doesn't need to download or unpack anything.
"""
from __future__ import annotations

import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin
from shapely.geometry import Polygon, box, mapping


@pytest.fixture(scope="session")
def synthetic_country_geom() -> Polygon:
    """A 1-degree square 'country' from (0, 0) to (1, 1)."""
    return box(0.0, 0.0, 1.0, 1.0)


@pytest.fixture(scope="session")
def synthetic_density_grid():
    """A 10x10 density grid where a 5x5 block in the corner has high density.

    Returns (density_array, rasterio.Affine).
    """
    density = np.zeros((10, 10), dtype=np.float32)
    density[2:7, 2:7] = 0.5  # high-density block
    transform = from_origin(0.0, 1.0, 0.1, 0.1)  # 0.1-deg cells over (0,0)-(1,1)
    return density, transform


@pytest.fixture(scope="session")
def synthetic_worldcereal_tile(tmp_path_factory) -> Path:
    """Write a tiny synthetic WorldCereal-style GeoTIFF and return its path.

    100x100 cells; the central 50x50 region contains value 100 (= maize); the
    surrounding cells contain value 0 (= not-maize, valid).
    """
    tmp = tmp_path_factory.mktemp("worldcereal_fixture")
    data = np.zeros((100, 100), dtype=np.uint8)
    data[25:75, 25:75] = 100  # maize cells
    transform = from_origin(0.0, 1.0, 0.01, 0.01)
    out = tmp / "9999_synthetic_wc.tif"
    with rasterio.open(
        out, "w", driver="GTiff",
        height=100, width=100, count=1, dtype="uint8",
        crs="EPSG:4326", transform=transform,
    ) as dst:
        dst.write(data, 1)
    return out


@pytest.fixture(scope="session")
def synthetic_gaul_dir(tmp_path_factory) -> Path:
    """Create a tiny GAUL-like Level-0 directory with one country."""
    tmp = tmp_path_factory.mktemp("gaul_fixture")
    sub = tmp / "g2015_2014_0" / "g2015_2014_0"
    sub.mkdir(parents=True)
    country_poly = box(0.0, 0.0, 1.0, 1.0)
    gdf = gpd.GeoDataFrame(
        {"ADM0_NAME": ["Testland"]},
        geometry=[country_poly],
        crs="EPSG:4326",
    )
    gdf.to_file(sub / "g2015_2014_0.shp")
    return tmp


@pytest.fixture(scope="session")
def synthetic_aez_geojson(tmp_path_factory) -> Path:
    """A tiny AEZ catalog with one tile covering the test country."""
    tmp = tmp_path_factory.mktemp("aez_fixture")
    out = tmp / "WorldCereal_AEZ.geojson"
    fc = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {"aez_id": 9999},
                "geometry": mapping(box(-0.5, -0.5, 1.5, 1.5)),
            }
        ],
    }
    out.write_text(json.dumps(fc), encoding="utf-8")
    return out
