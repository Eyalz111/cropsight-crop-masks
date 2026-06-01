"""Polygon-area sanity gates — Step 3.1 of the validation playbook.

A built polygon should be in the right order of magnitude relative to the
official cropped area reported by the national statistics service. Bands:

  per-pixel recipe:  0.8x – 2.0x of reference (tight, native-res masks)
  admin-boundary:    1.5x – 5.0x of reference (loose, includes non-cropped)
"""
from __future__ import annotations

from dataclasses import dataclass

import geopandas as gpd


@dataclass(frozen=True)
class AreaRatioReport:
    polygon_area_ha: float
    reference_area_ha: float
    ratio: float
    band: tuple[float, float]
    within_band: bool

    def describe(self) -> str:
        marker = "PASS" if self.within_band else "WARN"
        return (
            f"[{marker}] polygon={self.polygon_area_ha:,.0f} ha, "
            f"reference={self.reference_area_ha:,.0f} ha, "
            f"ratio={self.ratio:.2f}x (expected band {self.band[0]:.1f}-{self.band[1]:.1f}x)"
        )


def polygon_area_ha(gdf: gpd.GeoDataFrame, equal_area_epsg: int = 6933) -> float:
    """Compute polygon area in hectares using a global equal-area projection."""
    return float(gdf.to_crs(epsg=equal_area_epsg).area.sum() / 1e4)


def check_area_ratio(
    gdf: gpd.GeoDataFrame,
    reference_area_ha: float,
    *,
    recipe: str = "pixel_mask",
) -> AreaRatioReport:
    """Compare polygon area to a reference cropped area; return a verdict."""
    if recipe == "pixel_mask":
        band = (0.8, 2.0)
    elif recipe == "admin_boundary":
        band = (1.5, 5.0)
    else:
        band = (0.5, 5.0)
    area_ha = polygon_area_ha(gdf)
    ratio = area_ha / reference_area_ha if reference_area_ha > 0 else float("nan")
    return AreaRatioReport(
        polygon_area_ha=area_ha,
        reference_area_ha=reference_area_ha,
        ratio=ratio,
        band=band,
        within_band=band[0] <= ratio <= band[1],
    )
