"""Admin-boundary recipe — fallback when a per-pixel source is unavailable.

Useful for: (a) regions where neither WorldCereal nor CDL nor CORINE has a
crop-specific class for the crop in question; (b) sensitivity experiments
comparing a per-pixel polygon to a coarse admin polygon (e.g., Kenya's
highland-belt sensitivity test).
"""
from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

import geopandas as gpd
from shapely.ops import unary_union

from cropsight_masks.sources import gaul

KM_PER_DEG_LAT = 111.0


def build_admin_boundary_polygon(
    country: str,
    gaul_dir: Path,
    *,
    admin_level: int = 1,
    admin_names: Iterable[str] | None = None,
    buffer_km: float = 0.0,
) -> gpd.GeoDataFrame:
    """Build a polygon from FAO GAUL admin units.

    Pass `admin_names` to keep specific Level-1 (or Level-2) units; otherwise
    the full country is used. `buffer_km` optionally inflates the boundary.
    """
    if admin_level == 0:
        gdf = gaul.get_admin_boundary(country, gaul_dir, level=0)
    else:
        gdf = gaul.get_admin_units(
            country, gaul_dir, level=admin_level, names=admin_names
        )
    geom = unary_union(list(gdf.geometry))
    if buffer_km > 0:
        geom = geom.buffer(buffer_km / KM_PER_DEG_LAT)
    return gpd.GeoDataFrame({"name": [f"{country}_L{admin_level}"]}, geometry=[geom], crs="EPSG:4326")
