"""EUCROPMAP 2018 (JRC) — EU 10 m crop-type map. Single EU-wide Cloud-Optimized
GeoTIFF (EPSG:3035, ~6.2 GB) on the JRC open-data FTP. We STREAM a region window
directly with rasterio `/vsicurl/` — no download needed; windowed reads on the
internally-tiled COG fetch only the region's bytes.

Validated across Italy soy / grain maize / durum wheat (2026-06), 19 NUTS-2 regions.

Classes (legend in EuroCropMap.qml):
  211 common/soft wheat · 212 durum wheat · 216 maize (incl. SILAGE — over-detects
  vs grain area) · 233 soya · (others: barley 213, sunflower 231, …)

Density-vs-tightness rule (MBI II.11 — the key recipe insight from this campaign):
  * DENSE / dominant crop (maize; southern durum — EUCROPMAP recall ≥ ~80%):
    the loose mask grabs the whole agricultural plain and dilutes the weather
    sample → use a TIGHT crop-core mask (density ≥ 0.20–0.30, small ~0.5 km buffer).
  * SPARSE / niche crop (soy ~14% recall; central durum 14–30%): a tight threshold
    STARVES the mask (collapses to a sliver / 0 zones) → keep it LOOSE
    (density ≥ 0.05, larger ~1 km buffer).
  Check recall first: detected_ha / official_planted_ha. ≥0.8 → tight, ≤0.3 → loose.

Gotchas: `rasterio.DatasetReader.index(x, y)` returns **(row, col)**, not (col, row);
the COG is EPSG:3035 so buffers are in METRES; save the coarse density grid if you
want to re-threshold for free (no re-stream).
"""
from __future__ import annotations

import os

import geopandas as gpd
import numpy as np
import rasterio
from rasterio import features
from rasterio.windows import Window
from shapely.geometry import shape
from shapely.ops import unary_union

EUCROPMAP_COG = "/vsicurl/https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/EUCROPMAP/2018/EUCROPMAP_2018.tif"
EUCROPMAP_PORTAL = "https://data.jrc.ec.europa.eu/dataset/15f86c84-eae1-4723-8e00-c1b35c8f56b9"
EUCROPMAP_EPSG = 3035

CROP_TO_CLASS: dict[str, int] = {
    "common_wheat": 211, "soft_wheat": 211, "wheat": 211,
    "durum_wheat": 212, "durum": 212,
    "maize": 216, "grain_maize": 216, "corn": 216,
    "soy": 233, "soya": 233, "soybean": 233, "soybeans": 233, "soya_beans": 233,
}

# vsicurl tuning for efficient remote windowed reads
_VSICURL_ENV = {
    "GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR",
    "CPL_VSIL_CURL_ALLOWED_EXTENSIONS": ".tif",
    "GDAL_HTTP_MULTIRANGE": "YES",
    "GDAL_HTTP_VERSION": "2",
    "VSI_CACHE": "TRUE",
    "GDAL_HTTP_MAX_RETRY": "5",
    "GDAL_HTTP_RETRY_DELAY": "3",
}


def resolve_class(crop: str) -> int:
    """Map a crop name to its EUCROPMAP pixel value."""
    key = crop.strip().lower().replace(" ", "_")
    if key not in CROP_TO_CLASS:
        raise ValueError(
            f"Unknown EUCROPMAP crop '{crop}'. Known: {sorted(set(CROP_TO_CLASS))}"
        )
    return CROP_TO_CLASS[key]


def stream_density_grid(
    region_geom_3035,
    crop: str,
    *,
    coarse_m: int = 500,
    strip_coarse_rows: int = 40,
    cog: str = EUCROPMAP_COG,
):
    """Stream the region window from the EU COG → coarse crop-density grid.

    Parameters
    ----------
    region_geom_3035 : shapely geometry in EPSG:3035
    crop : crop name (resolved to a class via CROP_TO_CLASS)
    coarse_m : coarse cell size in metres (default 500 = 50 native px)

    Returns
    -------
    density : (rows, cols) float32 in [0, 1] — crop-class pixels / valid pixels
    region_mask : (rows, cols) bool — cells whose centre is inside the region
    transform : rasterio.Affine in EPSG:3035
    """
    cls = resolve_class(crop)
    coarse_px = int(round(coarse_m / 10))  # native resolution is 10 m
    env = {**_VSICURL_ENV, **{k: os.environ[k] for k in os.environ if k.startswith(("GDAL", "CPL", "VSI"))}}
    with rasterio.Env(**env):
        with rasterio.open(cog) as src:
            minx, miny, maxx, maxy = region_geom_3035.bounds
            r0, c0 = src.index(minx, maxy)  # NB: index() returns (row, col)
            r1, c1 = src.index(maxx, miny)
            row_off, col_off = min(r0, r1), min(c0, c1)
            h = (abs(r1 - r0) // coarse_px + 1) * coarse_px
            w = (abs(c1 - c0) // coarse_px + 1) * coarse_px
            nrc, ncc = h // coarse_px, w // coarse_px
            x0, y0 = src.xy(row_off, col_off, offset="ul")
            transform = rasterio.Affine(coarse_px * 10, 0, x0, 0, -coarse_px * 10, y0)
            crop_c = np.zeros((nrc, ncc), np.int32)
            valid_c = np.zeros((nrc, ncc), np.int32)
            strip = strip_coarse_rows * coarse_px
            for sr in range(0, h, strip):
                sh = min(strip, h - sr)
                sh -= sh % coarse_px
                if sh == 0:
                    continue
                a = src.read(1, window=Window(col_off, row_off + sr, w, sh))
                cr = sh // coarse_px
                rr = sr // coarse_px
                crop_c[rr:rr + cr] += (a == cls).astype(np.int32).reshape(cr, coarse_px, ncc, coarse_px).sum((1, 3))
                valid_c[rr:rr + cr] += (a != 0).astype(np.int32).reshape(cr, coarse_px, ncc, coarse_px).sum((1, 3))
    density = np.where(valid_c > 0, crop_c / np.maximum(valid_c, 1), 0.0).astype(np.float32)
    region_mask = features.rasterize(
        [(region_geom_3035, 1)], out_shape=(nrc, ncc), transform=transform, fill=0, dtype="uint8"
    ).astype(bool)
    return density, region_mask, transform


def build_eucropmap_polygon(
    region_geom_4326,
    crop: str,
    *,
    density_threshold: float = 0.20,
    buffer_m: float = 500.0,
    mode: str = "single",
    top_n: int = 1,
    min_part_ha: float = 1000.0,
    coarse_m: int = 500,
    cog: str = EUCROPMAP_COG,
) -> gpd.GeoDataFrame:
    """Build a EUCROPMAP crop-mask polygon for ONE region (NUTS-2 etc.).

    Streams the region (reprojected to EPSG:3035), thresholds the crop-class
    density, buffers (metres) + dissolves, keeps top-N (mode='single') or the
    top zones covering ≥80% area / max 8 (mode='multi'), and returns a
    GeoDataFrame in EPSG:4326.

    Pick density_threshold/buffer_m by crop density (see module docstring):
    dense → 0.20–0.30 / 500; sparse → 0.05 / 1000.
    """
    reg3035 = gpd.GeoSeries([region_geom_4326], crs=4326).to_crs(EUCROPMAP_EPSG).iloc[0]
    density, reg_mask, transform = stream_density_grid(reg3035, crop, coarse_m=coarse_m, cog=cog)
    sel = (density >= density_threshold) & reg_mask
    geoms = [shape(g) for g, v in features.shapes(sel.astype(np.uint8), mask=sel, transform=transform) if v == 1]
    if not geoms:
        raise ValueError(
            f"No cells ≥ density {density_threshold} for crop '{crop}'. The crop is "
            "likely SPARSE here — lower the threshold / raise the buffer (MBI II.11)."
        )
    merged = unary_union(geoms).buffer(buffer_m).buffer(0)
    parts = sorted(
        (merged.geoms if merged.geom_type == "MultiPolygon" else [merged]),
        key=lambda p: -p.area,
    )
    big = [p for p in parts if p.area / 1e4 >= min_part_ha]
    parts = big or parts[:1]
    if mode == "multi":
        total = sum(p.area for p in parts)
        kept, cum = [], 0.0
        for p in parts:
            kept.append(p)
            cum += p.area
            if cum / total >= 0.80 or len(kept) >= 8:
                break
    else:
        kept = parts[: max(1, top_n)]
    names = [f"zone{i + 1}" for i in range(len(kept))]
    return gpd.GeoDataFrame(
        {"name": names, "crop": [crop] * len(kept)}, geometry=kept, crs=EUCROPMAP_EPSG
    ).to_crs(4326)
