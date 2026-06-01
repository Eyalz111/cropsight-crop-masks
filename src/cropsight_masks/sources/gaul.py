"""FAO GAUL 2015 — global administrative boundary database.

Three universal levels:
  Level 0: country boundaries
  Level 1: states/provinces/regions
  Level 2: districts/counties

Distributed by FAO as zipped shapefiles. Level 2 in particular sometimes ships
without a `.prj` file — we handle that by assigning EPSG:4326 explicitly.

GAUL gives boundaries, not crops. Pair it with `recipes.admin_boundary` for
admin-defined polygons, or use it as a country clip mask for per-pixel recipes.
"""
from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

import geopandas as gpd

GAUL_FAO_PORTAL = "https://data.apps.fao.org/catalog/iso/"


def find_shapefile(gaul_dir: Path, level: int) -> Path:
    """Locate the GAUL shapefile for a level inside `gaul_dir`.

    Accepts the canonical FAO directory layout `g2015_2014_<level>/...*.shp`
    or any subdirectory containing a single .shp matching the level pattern.
    """
    gaul_dir = Path(gaul_dir)
    candidates = sorted(gaul_dir.glob(f"**/g2015_2014_{level}*/**/*.shp"))
    if candidates:
        return candidates[0]
    candidates = sorted(gaul_dir.glob("**/*.shp"))
    if not candidates:
        raise FileNotFoundError(f"No GAUL shapefile found under {gaul_dir}")
    return candidates[0]


def _read_gaul(shp_path: Path) -> gpd.GeoDataFrame:
    """Read a GAUL shapefile, force EPSG:4326 if the .prj is missing."""
    gdf = gpd.read_file(shp_path)
    if gdf.crs is None:
        gdf = gdf.set_crs("EPSG:4326")
    elif str(gdf.crs).upper() != "EPSG:4326":
        gdf = gdf.to_crs("EPSG:4326")
    return gdf


def get_admin_boundary(
    country: str,
    gaul_dir: Path,
    *,
    level: int = 0,
) -> gpd.GeoDataFrame:
    """Return the boundary for `country` at the requested admin level.

    `country` matches the `ADM0_NAME` field exactly (e.g. "Kenya", "United Republic of Tanzania").
    """
    shp = find_shapefile(gaul_dir, level)
    gdf = _read_gaul(shp)
    name_col = "ADM0_NAME" if "ADM0_NAME" in gdf.columns else gdf.columns[0]
    out = gdf[gdf[name_col] == country].copy()
    if out.empty:
        available = sorted(gdf[name_col].unique())[:20]
        raise ValueError(
            f"No GAUL Level {level} entries match {name_col}='{country}'. "
            f"First 20 names available: {available}"
        )
    return out


def get_admin_units(
    country: str,
    gaul_dir: Path,
    *,
    level: int = 1,
    names: Iterable[str] | None = None,
) -> gpd.GeoDataFrame:
    """Return GAUL Level-1 (or deeper) units, optionally filtered by name.

    `names` matches against `ADM1_NAME` (Level 1) or `ADM2_NAME` (Level 2).
    """
    shp = find_shapefile(gaul_dir, level)
    gdf = _read_gaul(shp)
    if "ADM0_NAME" in gdf.columns:
        gdf = gdf[gdf["ADM0_NAME"] == country].copy()
    if names is not None:
        name_col = f"ADM{level}_NAME"
        if name_col not in gdf.columns:
            raise KeyError(f"GAUL shapefile has no {name_col} field")
        names = list(names)
        gdf = gdf[gdf[name_col].isin(names)].copy()
        if gdf.empty:
            raise ValueError(
                f"No GAUL Level {level} units match names={names} in {country}"
            )
    return gdf
