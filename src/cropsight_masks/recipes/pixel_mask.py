"""Per-pixel density-mask recipe.

Shared algorithm extracted from the Kenya/Tanzania/SA/US-wheat builder scripts:

    density grid (any source) --threshold--> binary mask --polygonize-->
        --clip to country--> --buffer + dissolve--> --top-N largest--> polygon

This is the function that replaces ~50 lines of duplicated logic in 6 scripts.
"""
from __future__ import annotations

import geopandas as gpd
import numpy as np
from rasterio.features import shapes
from rasterio.transform import Affine
from shapely.geometry import shape
from shapely.ops import unary_union

KM_PER_DEG_LAT = 111.0  # close enough at mid-latitudes for buffer sizing


def build_pixel_mask_polygon(
    density: np.ndarray,
    transform: Affine,
    country_geom,
    *,
    density_threshold: float = 0.10,
    buffer_km: float = 5.0,
    top_n: int = 1,
    crs: str = "EPSG:4326",
) -> gpd.GeoDataFrame:
    """Build the final crop-mask polygon from a coarse density grid.

    Parameters
    ----------
    density : (rows, cols) float array in [0, 1]
    transform : rasterio.Affine mapping pixel -> world coords
    country_geom : shapely geometry (in `crs`) used to clip the polygon
    density_threshold : minimum cell-level density to keep (default 0.10)
    buffer_km : isotropic buffer in km applied after polygonize (default 5.0)
    top_n : keep this many largest contiguous polygons (default 1)
    """
    mask = (density >= density_threshold).astype(np.uint8)
    polys = [
        shape(g) for g, v in shapes(mask, mask=mask > 0, transform=transform) if v == 1
    ]
    if not polys:
        raise ValueError(
            f"No cells passed the density threshold {density_threshold}. "
            "Try lowering the threshold or check the source data extent."
        )
    in_country = []
    for p in polys:
        try:
            clipped = p.intersection(country_geom)
        except Exception:
            clipped = p.buffer(0).intersection(country_geom)
        if not clipped.is_empty and clipped.geom_type in ("Polygon", "MultiPolygon"):
            in_country.append(clipped)
    if not in_country:
        raise ValueError("No density-passing cells fall inside the country clip.")
    buffer_deg = buffer_km / KM_PER_DEG_LAT
    dissolved = unary_union([p.buffer(buffer_deg) for p in in_country])
    if dissolved.geom_type == "MultiPolygon":
        parts = sorted(dissolved.geoms, key=lambda g: -g.area)
        kept = parts[: max(1, top_n)]
    else:
        kept = [dissolved]
    names = [f"top{i + 1}" for i in range(len(kept))]
    return gpd.GeoDataFrame({"name": names}, geometry=kept, crs=crs)
