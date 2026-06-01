"""ESA WorldCereal 2021 v100 — global per-pixel crop classification at 10 m.

Distribution: Zenodo (one ZIP per crop class) and Google Earth Engine.
This module uses the Zenodo ZIP path — each ZIP contains up to 106 GeoTIFFs,
one per Agro-Ecological Zone (AEZ). To build a polygon for a country, you:

  1. Resolve which AEZ tiles cover the country (find_aez_tiles_for_country)
  2. Extract those tiles from the ZIP (extract_aez_tile)
  3. Aggregate native 10 m pixels to a coarse density grid (read_density_grid)

The downstream `recipes.pixel_mask` consumes the density grid.
"""
from __future__ import annotations

import zipfile
from collections.abc import Iterable
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
from rasterio.transform import Affine, from_origin
from rasterio.windows import Window, from_bounds

ZENODO_RECORD_URL = "https://zenodo.org/records/7875105"
AEZ_GEOJSON_URL = "https://artifactory.vgt.vito.be/auxdata-public/worldcereal/WorldCereal_AEZ.geojson"

WC_CROP_TO_PRODUCT = {
    "maize": "tc-maize-main",
    "maize_second": "tc-maize-second",
    "wheat": "tc-wintercereals",
    "winter_cereals": "tc-wintercereals",
    "spring_cereals": "tc-springcereals",
    "active_cropland": "tc-annual",
}

MAIZE_PIXEL_VALUE = 100
NODATA_PIXEL_VALUE = 255

CHUNK_NATIVE = 8192


def find_aez_tiles_for_country(
    country_geom,
    aez_geojson_path: Path | None = None,
) -> list[int]:
    """Return AEZ tile IDs whose bounding box intersects the country.

    Pass the country polygon (shapely geometry, EPSG:4326) and the path to the
    WorldCereal_AEZ.geojson catalog. Without a local file, fetch from
    AEZ_GEOJSON_URL once and cache it.
    """
    if aez_geojson_path is None or not Path(aez_geojson_path).exists():
        raise FileNotFoundError(
            "WorldCereal_AEZ.geojson not found. Download from "
            f"{AEZ_GEOJSON_URL} and pass its path as aez_geojson_path."
        )
    aez = gpd.read_file(aez_geojson_path)
    if aez.crs is None:
        aez = aez.set_crs("EPSG:4326")
    elif str(aez.crs).upper() != "EPSG:4326":
        aez = aez.to_crs("EPSG:4326")
    hits = aez[aez.geometry.intersects(country_geom)]
    aez_col = "aez_id" if "aez_id" in hits.columns else "AEZ_ID"
    return sorted(int(x) for x in hits[aez_col].tolist())


def extract_aez_tile(
    zip_path: Path,
    aez_id: int,
    output_dir: Path,
) -> Path:
    """Extract one AEZ GeoTIFF from a WorldCereal ZIP. Skips if already present."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    existing = list(output_dir.glob(f"{aez_id}_*.tif"))
    if existing:
        return existing[0]
    with zipfile.ZipFile(zip_path) as zf:
        for name in zf.namelist():
            base = Path(name).name
            if base.startswith(f"{aez_id}_") and base.endswith(".tif"):
                target = output_dir / base
                with zf.open(name) as src, open(target, "wb") as dst:
                    dst.write(src.read())
                return target
    raise FileNotFoundError(f"AEZ tile {aez_id} not found in {zip_path}")


def read_density_grid(
    tile_paths: Iterable[Path],
    country_geom,
    *,
    coarse_res_deg: float = 0.008,
    crop_pixel_value: int = MAIZE_PIXEL_VALUE,
    chunk_native: int = CHUNK_NATIVE,
) -> tuple[np.ndarray, Affine]:
    """Aggregate native 10 m WorldCereal tiles to a coarse density grid.

    For each coarse cell: density = (crop-class pixels) / (valid pixels).
    Pixels with NODATA (255) are excluded from `valid`.

    Returns
    -------
    density : np.ndarray, shape (rows, cols), float32 in [0, 1]
    transform : rasterio.Affine for EPSG:4326
    """
    xmin, ymin, xmax, ymax = country_geom.bounds
    ncols = int(np.ceil((xmax - xmin) / coarse_res_deg))
    nrows = int(np.ceil((ymax - ymin) / coarse_res_deg))
    target_transform = from_origin(xmin, ymax, coarse_res_deg, coarse_res_deg)

    master_crop = np.zeros((nrows, ncols), dtype=np.float64)
    master_valid = np.zeros((nrows, ncols), dtype=np.float64)

    for tp in tile_paths:
        with rasterio.open(tp) as src:
            tb = src.bounds
            ov_xmin = max(tb.left, xmin)
            ov_ymin = max(tb.bottom, ymin)
            ov_xmax = min(tb.right, xmax)
            ov_ymax = min(tb.top, ymax)
            if ov_xmin >= ov_xmax or ov_ymin >= ov_ymax:
                continue
            win = from_bounds(ov_xmin, ov_ymin, ov_xmax, ov_ymax, src.transform)
            win_col_off = int(win.col_off)
            win_row_off = int(win.row_off)
            win_w = int(win.width)
            win_h = int(win.height)
            native_res_lat = -src.transform.e
            native_res_lon = src.transform.a
            npx_lat = int(round(coarse_res_deg / native_res_lat))
            npx_lon = int(round(coarse_res_deg / native_res_lon))
            for r0 in range(0, win_h, chunk_native):
                r1 = min(r0 + chunk_native, win_h)
                for c0 in range(0, win_w, chunk_native):
                    c1 = min(c0 + chunk_native, win_w)
                    chunk_win = Window(win_col_off + c0, win_row_off + r0, c1 - c0, r1 - r0)
                    data = src.read(1, window=chunk_win)
                    if data.size == 0:
                        continue
                    crop_mask = (data == crop_pixel_value).astype(np.uint8)
                    valid_mask = (data != NODATA_PIXEL_VALUE).astype(np.uint8)
                    chunk_left = tb.left + (win_col_off + c0) * native_res_lon
                    chunk_top = tb.top - (win_row_off + r0) * native_res_lat
                    col_off_master = int(round((chunk_left - xmin) / coarse_res_deg))
                    row_off_master = int(round((ymax - chunk_top) / coarse_res_deg))
                    pad_h = (npx_lat - data.shape[0] % npx_lat) % npx_lat
                    pad_w = (npx_lon - data.shape[1] % npx_lon) % npx_lon
                    if pad_h or pad_w:
                        crop_mask = np.pad(crop_mask, ((0, pad_h), (0, pad_w)), constant_values=0)
                        valid_mask = np.pad(valid_mask, ((0, pad_h), (0, pad_w)), constant_values=0)
                    ch_rows = crop_mask.shape[0] // npx_lat
                    ch_cols = crop_mask.shape[1] // npx_lon
                    crop_coarse = (
                        crop_mask[: ch_rows * npx_lat, : ch_cols * npx_lon]
                        .reshape(ch_rows, npx_lat, ch_cols, npx_lon)
                        .sum(axis=(1, 3))
                        .astype(np.float64)
                    )
                    valid_coarse = (
                        valid_mask[: ch_rows * npx_lat, : ch_cols * npx_lon]
                        .reshape(ch_rows, npx_lat, ch_cols, npx_lon)
                        .sum(axis=(1, 3))
                        .astype(np.float64)
                    )
                    r_end = min(row_off_master + ch_rows, nrows)
                    c_end = min(col_off_master + ch_cols, ncols)
                    r_use = r_end - row_off_master
                    c_use = c_end - col_off_master
                    if r_use <= 0 or c_use <= 0:
                        continue
                    master_crop[row_off_master:r_end, col_off_master:c_end] = np.maximum(
                        master_crop[row_off_master:r_end, col_off_master:c_end],
                        crop_coarse[:r_use, :c_use],
                    )
                    master_valid[row_off_master:r_end, col_off_master:c_end] = np.maximum(
                        master_valid[row_off_master:r_end, col_off_master:c_end],
                        valid_coarse[:r_use, :c_use],
                    )

    density = np.where(
        master_valid > 0,
        master_crop / np.maximum(master_valid, 1),
        0.0,
    ).astype(np.float32)
    return density, target_transform
