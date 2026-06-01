"""Tests for the polygon-construction recipes."""
from __future__ import annotations

import pytest

from cropsight_masks.recipes import build_pixel_mask_polygon


def test_pixel_mask_extracts_high_density_block(synthetic_density_grid, synthetic_country_geom):
    density, transform = synthetic_density_grid
    gdf = build_pixel_mask_polygon(
        density,
        transform,
        synthetic_country_geom,
        density_threshold=0.25,
        buffer_km=1.0,
        top_n=1,
    )
    assert len(gdf) == 1
    assert gdf.crs.to_string() == "EPSG:4326"
    polygon = gdf.geometry.iloc[0]
    assert not polygon.is_empty
    assert polygon.area > 0


def test_pixel_mask_raises_when_no_cells_pass(synthetic_density_grid, synthetic_country_geom):
    density, transform = synthetic_density_grid
    with pytest.raises(ValueError, match="No cells passed"):
        build_pixel_mask_polygon(
            density,
            transform,
            synthetic_country_geom,
            density_threshold=0.99,  # impossibly high
        )


def test_pixel_mask_top_n_preserves_order(synthetic_density_grid, synthetic_country_geom):
    density, transform = synthetic_density_grid
    gdf = build_pixel_mask_polygon(
        density, transform, synthetic_country_geom,
        density_threshold=0.25, buffer_km=1.0, top_n=3,
    )
    areas = [g.area for g in gdf.geometry]
    assert areas == sorted(areas, reverse=True)
