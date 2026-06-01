"""Tests for the data-source modules (unit-level, no live network)."""
from __future__ import annotations

import pytest

from cropsight_masks.sources import cdl, corine, gaul, worldcereal

# --- WorldCereal ---

def test_worldcereal_constants_have_known_crops():
    assert "maize" in worldcereal.WC_CROP_TO_PRODUCT
    assert worldcereal.WC_CROP_TO_PRODUCT["maize"] == "tc-maize-main"
    assert worldcereal.MAIZE_PIXEL_VALUE == 100
    assert worldcereal.NODATA_PIXEL_VALUE == 255


def test_worldcereal_find_aez_tiles_for_country(synthetic_aez_geojson, synthetic_country_geom):
    hits = worldcereal.find_aez_tiles_for_country(
        synthetic_country_geom, aez_geojson_path=synthetic_aez_geojson,
    )
    assert hits == [9999]


def test_worldcereal_find_aez_tiles_raises_without_geojson(synthetic_country_geom, tmp_path):
    missing = tmp_path / "missing.geojson"
    with pytest.raises(FileNotFoundError):
        worldcereal.find_aez_tiles_for_country(synthetic_country_geom, aez_geojson_path=missing)


def test_worldcereal_read_density_grid_recovers_maize_block(
    synthetic_worldcereal_tile, synthetic_country_geom,
):
    density, transform = worldcereal.read_density_grid(
        [synthetic_worldcereal_tile],
        synthetic_country_geom,
        coarse_res_deg=0.05,
    )
    assert density.shape == (20, 20)
    assert density.max() > 0.9  # central block was pure maize
    assert density[0, 0] == 0.0  # corner was zero


# --- CDL ---

def test_cdl_resolve_crop_classes_known():
    assert cdl.resolve_crop_classes("corn") == [1]
    assert cdl.resolve_crop_classes("hrw_wheat") == [24]
    assert sorted(cdl.resolve_crop_classes("wheat")) == [22, 23, 24]


def test_cdl_resolve_crop_classes_unknown_raises():
    with pytest.raises(KeyError):
        cdl.resolve_crop_classes("zucchini")


def test_cdl_state_fips_table_is_populated():
    assert cdl.US_STATE_FIPS["KS"] == "20"
    assert cdl.US_STATE_FIPS["TX"] == "48"
    assert len(cdl.US_STATE_FIPS) == 50


# --- CORINE ---

def test_corine_resolve_class_code_known():
    assert corine.resolve_class_code("vineyards") == 221
    assert corine.resolve_class_code("non_irrigated_arable") == 211
    assert corine.resolve_class_code("olive_groves") == 223


def test_corine_resolve_class_code_unknown_raises():
    with pytest.raises(KeyError):
        corine.resolve_class_code("bananas")


def test_corine_country_prefixes_includes_eea():
    assert "BG" in corine.EEA_COUNTRY_PREFIXES
    assert "RO" in corine.EEA_COUNTRY_PREFIXES
    assert "IT" in corine.EEA_COUNTRY_PREFIXES
    assert "US" not in corine.EEA_COUNTRY_PREFIXES


# --- GAUL ---

def test_gaul_get_admin_boundary_reads_synthetic(synthetic_gaul_dir):
    gdf = gaul.get_admin_boundary("Testland", synthetic_gaul_dir, level=0)
    assert len(gdf) == 1
    assert gdf.crs.to_string() == "EPSG:4326"


def test_gaul_get_admin_boundary_unknown_country_raises(synthetic_gaul_dir):
    with pytest.raises(ValueError, match="No GAUL"):
        gaul.get_admin_boundary("Atlantis", synthetic_gaul_dir, level=0)
