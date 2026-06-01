"""USDA Cropland Data Layer — US per-state crop classification.

30 m resolution for 2008–2023, 10 m from 2024 (and Hawaii from 2023). Annual.
Distributed via NASS CropScape (per-state GeoTIFFs) and Earth Engine.

The CDL recipe mirrors the WorldCereal pattern: read native-res raster in
chunks, build a coarse density grid, then hand off to recipes.pixel_mask.
"""
from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

import numpy as np
import rasterio
from rasterio.transform import Affine, from_origin

NASS_CROPSCAPE_BASE = "https://www.nass.usda.gov/Research_and_Science/Cropland/Release/"

CDL_CLASS_CODES: dict[str, int] = {
    "corn": 1,
    "cotton": 2,
    "rice": 3,
    "sorghum": 4,
    "soybeans": 5,
    "sunflower": 6,
    "winter_wheat": 24,
    "hrw_wheat": 24,
    "srw_wheat": 24,
    "spring_wheat": 23,
    "hrs_wheat": 23,
    "durum_wheat": 22,
    "barley": 21,
    "oats": 28,
    "rye": 27,
    "millet": 29,
    "canola": 31,
    "vineyards": 69,
    "grapes": 69,
    "alfalfa": 36,
}

US_STATE_FIPS: dict[str, str] = {
    "KS": "20", "OK": "40", "TX": "48", "ND": "38", "MT": "30",
    "NE": "31", "SD": "46", "IA": "19", "IL": "17", "IN": "18",
    "OH": "39", "MN": "27", "WI": "55", "MI": "26", "MO": "29",
    "AR": "05", "LA": "22", "MS": "28", "AL": "01", "GA": "13",
    "FL": "12", "SC": "45", "NC": "37", "VA": "51", "TN": "47",
    "KY": "21", "WV": "54", "PA": "42", "NY": "36", "ME": "23",
    "VT": "50", "NH": "33", "MA": "25", "CT": "09", "RI": "44",
    "NJ": "34", "DE": "10", "MD": "24", "WA": "53", "OR": "41",
    "CA": "06", "NV": "32", "ID": "16", "UT": "49", "AZ": "04",
    "NM": "35", "CO": "08", "WY": "56", "HI": "15", "AK": "02",
}


def download_state_cdl(state: str, year: int, cache_dir: Path) -> Path:
    """Return the path to a CDL GeoTIFF for (state, year), downloading if needed.

    The CDL download URL pattern is documented in NASS publications. Because
    NASS occasionally restructures the path, this function currently expects
    the file to be present in cache_dir; if missing, it raises with a clear
    pointer to where the user must place it. Resolving the live download URL
    automatically is left for a future enhancement.
    """
    cache_dir = Path(cache_dir)
    candidates = list(cache_dir.glob(f"CDL_{year}_{US_STATE_FIPS.get(state, state)}.tif"))
    if candidates:
        return candidates[0]
    raise FileNotFoundError(
        f"CDL raster for state={state} year={year} not found in {cache_dir}. "
        f"Download from {NASS_CROPSCAPE_BASE} and place at "
        f"{cache_dir / f'CDL_{year}_{US_STATE_FIPS.get(state, state)}.tif'}"
    )


def read_density_grid(
    cdl_path: Path,
    *,
    crop_classes: Iterable[int],
    coarse_res_deg: float = 0.0087,
    chunk_native: int = 4096,
) -> tuple[np.ndarray, Affine]:
    """Aggregate a single CDL state raster to a coarse density grid in EPSG:4326.

    The state raster is reprojected on the fly in a single pass: we walk the
    coarse cells (in lat/lon), look up the corresponding native window in the
    raster's CRS, count pixels matching `crop_classes`, divide by valid pixels.

    Because reprojection is per-cell, this works for any state CRS and crop set.
    """
    crop_classes = {int(c) for c in crop_classes}
    with rasterio.open(cdl_path) as src:
        src_bounds = src.bounds
        src_crs = src.crs
        from rasterio.warp import transform_bounds  # local import (heavy)
        lon_min, lat_min, lon_max, lat_max = transform_bounds(
            src_crs, "EPSG:4326", *src_bounds, densify_pts=21
        )
        ncols = int(np.ceil((lon_max - lon_min) / coarse_res_deg))
        nrows = int(np.ceil((lat_max - lat_min) / coarse_res_deg))
        target_transform = from_origin(lon_min, lat_max, coarse_res_deg, coarse_res_deg)
        density = np.zeros((nrows, ncols), dtype=np.float32)
        native_data = src.read(1)
        crop_mask = np.isin(native_data, list(crop_classes)).astype(np.uint8)
        valid_mask = (native_data != 0).astype(np.uint8)
        native_transform = src.transform
        from rasterio.warp import Resampling, reproject
        crop_coarse = np.zeros((nrows, ncols), dtype=np.float32)
        valid_coarse = np.zeros((nrows, ncols), dtype=np.float32)
        reproject(
            source=crop_mask.astype(np.float32),
            destination=crop_coarse,
            src_transform=native_transform,
            src_crs=src_crs,
            dst_transform=target_transform,
            dst_crs="EPSG:4326",
            resampling=Resampling.average,
        )
        reproject(
            source=valid_mask.astype(np.float32),
            destination=valid_coarse,
            src_transform=native_transform,
            src_crs=src_crs,
            dst_transform=target_transform,
            dst_crs="EPSG:4326",
            resampling=Resampling.average,
        )
        density = np.where(valid_coarse > 0, crop_coarse / np.maximum(valid_coarse, 1e-9), 0.0).astype(np.float32)
        return density, target_transform


def resolve_crop_classes(crop: str) -> list[int]:
    """Translate a friendly crop name into CDL integer class codes."""
    crop = crop.lower().replace(" ", "_")
    if crop in CDL_CLASS_CODES:
        return [CDL_CLASS_CODES[crop]]
    if crop == "wheat":
        return [22, 23, 24]
    raise KeyError(
        f"Unknown CDL crop '{crop}'. Known: {sorted(CDL_CLASS_CODES.keys())}"
    )
