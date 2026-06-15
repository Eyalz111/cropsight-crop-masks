"""Top-level orchestrator — `build_polygon` is the API most callers use.

Auto-routing rule (when source='auto'):
  US               -> CDL
  EEA-39 + crop in {vineyards, olives, rice}   -> CORINE
  EEA-39 + crop in {maize, wheat, cereals}     -> WorldCereal (CORINE 211 too generic)
  Anywhere else                                 -> WorldCereal
  Fallback (per-pixel unavailable)              -> GAUL admin boundary

Sensible per-(country, crop) defaults live in DEFAULTS below; they're what the
playbook locked in across the 8 validation sessions.
"""
from __future__ import annotations

import datetime as _dt
from pathlib import Path
from typing import Any, Literal

import geopandas as gpd

from cropsight_masks.manifest import Manifest, detect_git_commit, write_manifest
from cropsight_masks.recipes import build_admin_boundary_polygon, build_pixel_mask_polygon
from cropsight_masks.sources import cdl, corine, eucropmap, gaul, worldcereal

SourceName = Literal["auto", "worldcereal", "cdl", "corine", "gaul", "eucropmap"]


COUNTRY_TO_GAUL_NAME: dict[str, str] = {
    "kenya": "Kenya",
    "tanzania": "United Republic of Tanzania",
    "south africa": "South Africa",
    "south_africa": "South Africa",
    "united states": "United States of America",
    "usa": "United States of America",
    "us": "United States of America",
    "italy": "Italy",
    "bulgaria": "Bulgaria",
    "romania": "Romania",
    "moldova": "Republic of Moldova",
}


COUNTRY_TO_NUTS_PREFIX: dict[str, str] = {
    "italy": "IT",
    "bulgaria": "BG",
    "romania": "RO",
    "spain": "ES",
    "france": "FR",
    "germany": "DE",
    "portugal": "PT",
    "greece": "EL",
    "poland": "PL",
}


DEFAULTS: dict[tuple[str, str], dict[str, Any]] = {
    ("kenya", "maize"):         {"source": "worldcereal", "density_threshold": 0.10, "buffer_km": 5.0, "coarse_res_deg": 0.008},
    ("tanzania", "maize"):      {"source": "worldcereal", "density_threshold": 0.20, "buffer_km": 2.0, "coarse_res_deg": 0.008},
    ("south africa", "maize"):  {"source": "worldcereal", "density_threshold": 0.20, "buffer_km": 2.0, "coarse_res_deg": 0.008},
    ("united states", "wheat"): {"source": "cdl", "density_threshold": 0.10, "buffer_km": 5.0},
    ("italy", "wine"):          {"source": "corine", "corine_class": 221},
    ("italy", "wine grapes"):   {"source": "corine", "corine_class": 221},
    ("italy", "vineyards"):     {"source": "corine", "corine_class": 221},
    ("bulgaria", "wheat"):      {"source": "corine", "corine_class": 211},
    ("romania", "wheat"):       {"source": "corine", "corine_class": 211},
    # EUCROPMAP region-level recipes (Italy arable 2026-06). Threshold by crop density (MBI II.11):
    ("italy", "soy"):           {"source": "eucropmap", "density_threshold": 0.05, "buffer_km": 1.0, "mode": "single"},   # sparse -> loose
    ("italy", "soya"):          {"source": "eucropmap", "density_threshold": 0.05, "buffer_km": 1.0, "mode": "single"},
    ("italy", "maize"):         {"source": "eucropmap", "density_threshold": 0.30, "buffer_km": 0.5, "mode": "single"},   # dense -> tight
    ("italy", "durum"):         {"source": "eucropmap", "density_threshold": 0.20, "buffer_km": 0.5, "mode": "single"},   # dense south; use 0.05/1.0 for sparse central
    ("italy", "durum wheat"):   {"source": "eucropmap", "density_threshold": 0.20, "buffer_km": 0.5, "mode": "single"},
}


def _normalize_country(country: str) -> str:
    return country.strip().lower().replace("-", " ").replace("_", " ")


def _auto_route(country_norm: str, crop_norm: str) -> str:
    """Apply the routing rule described in the module docstring."""
    if country_norm in {"united states", "usa", "us"}:
        return "cdl"
    if country_norm in COUNTRY_TO_NUTS_PREFIX:
        if crop_norm in {"vineyards", "wine", "wine grapes", "olives", "olive_groves", "rice"}:
            return "corine"
        return "worldcereal"
    return "worldcereal"


def build_polygon(
    country: str,
    crop: str,
    *,
    source: SourceName = "auto",
    density_threshold: float | None = None,
    buffer_km: float | None = None,
    coarse_res_deg: float = 0.008,
    top_n: int = 1,
    mode: str = "single",
    region_geom: Any = None,
    nuts_id: str | None = None,
    nuts_geojson_path: Path | None = None,
    clip_admin_l1: list[str] | None = None,
    gaul_dir: Path | None = None,
    worldcereal_tiles_dir: Path | None = None,
    aez_geojson_path: Path | None = None,
    cdl_path: Path | None = None,
    cdl_state: str | None = None,
    cdl_year: int = 2023,
    output_path: Path | None = None,
    build_date: str | None = None,
    notes: str = "",
) -> tuple[gpd.GeoDataFrame, Manifest]:
    """Build a crop-mask polygon for any (country, crop).

    The function returns the polygon as a GeoDataFrame plus its provenance
    manifest. If `output_path` is given, the polygon is written to disk and
    a sidecar `<output_path>.manifest.json` is written next to it.

    Defaults come from `DEFAULTS` (per-session locked recipes). Caller can
    override any parameter explicitly.
    """
    country_norm = _normalize_country(country)
    crop_norm = crop.strip().lower()

    defaults = DEFAULTS.get((country_norm, crop_norm), {})
    if source == "auto":
        source = defaults.get("source", _auto_route(country_norm, crop_norm))
    if density_threshold is None:
        density_threshold = defaults.get("density_threshold", 0.10)
    if buffer_km is None:
        buffer_km = defaults.get("buffer_km", 5.0)

    build_date = build_date or _dt.datetime.now(_dt.timezone.utc).isoformat()
    git_commit = detect_git_commit()

    if source == "worldcereal":
        gdf, source_meta = _build_worldcereal(
            country_norm, crop_norm,
            gaul_dir=gaul_dir,
            worldcereal_tiles_dir=worldcereal_tiles_dir,
            aez_geojson_path=aez_geojson_path,
            density_threshold=density_threshold,
            buffer_km=buffer_km,
            coarse_res_deg=coarse_res_deg,
            top_n=top_n,
            clip_admin_l1=clip_admin_l1,
        )
        recipe = "pixel_mask"
        recipe_params = {
            "density_threshold": density_threshold,
            "buffer_km": buffer_km,
            "coarse_res_deg": coarse_res_deg,
            "top_n": top_n,
            "clip_admin_l1": clip_admin_l1,
        }
    elif source == "cdl":
        gdf, source_meta = _build_cdl(
            country_norm, crop_norm,
            cdl_path=cdl_path,
            cdl_state=cdl_state,
            cdl_year=cdl_year,
            density_threshold=density_threshold,
            buffer_km=buffer_km,
            top_n=top_n,
            gaul_dir=gaul_dir,
            clip_admin_l1=clip_admin_l1,
        )
        recipe = "pixel_mask"
        recipe_params = {
            "density_threshold": density_threshold,
            "buffer_km": buffer_km,
            "top_n": top_n,
            "cdl_state": cdl_state,
            "cdl_year": cdl_year,
            "clip_admin_l1": clip_admin_l1,
        }
    elif source == "corine":
        gdf, source_meta = _build_corine(country_norm, crop_norm, defaults)
        recipe = "vector_clip"
        recipe_params = {"corine_class": source_meta["corine_class"]}
    elif source == "gaul":
        gdf, source_meta = _build_gaul(
            country_norm,
            gaul_dir=gaul_dir,
            admin_names=clip_admin_l1,
            buffer_km=buffer_km,
        )
        recipe = "admin_boundary"
        recipe_params = {"admin_names": clip_admin_l1, "buffer_km": buffer_km}
    elif source == "eucropmap":
        eu_mode = defaults.get("mode", mode)
        gdf, source_meta = _build_eucropmap(
            crop_norm,
            region_geom=region_geom,
            nuts_id=nuts_id,
            nuts_geojson_path=nuts_geojson_path,
            density_threshold=density_threshold,
            buffer_km=buffer_km,
            mode=eu_mode,
            top_n=top_n,
        )
        recipe = "eucropmap_density_mask"
        recipe_params = {
            "density_threshold": density_threshold,
            "buffer_m": buffer_km * 1000.0,
            "mode": eu_mode,
            "top_n": top_n,
        }
    else:
        raise ValueError(f"Unknown source '{source}'")

    manifest = Manifest(
        country=country,
        crop=crop,
        source=source_meta["source"],
        source_url=source_meta["source_url"],
        recipe=recipe,
        recipe_params=recipe_params,
        build_date=build_date,
        package_version="0.1.0",
        git_commit=git_commit,
        notes=notes,
    )
    if output_path is not None:
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        gdf.to_file(output_path, driver="GeoJSON")
        write_manifest(manifest, output_path)
    return gdf, manifest


def _build_worldcereal(
    country_norm: str,
    crop_norm: str,
    *,
    gaul_dir: Path | None,
    worldcereal_tiles_dir: Path | None,
    aez_geojson_path: Path | None,
    density_threshold: float,
    buffer_km: float,
    coarse_res_deg: float,
    top_n: int,
    clip_admin_l1: list[str] | None,
):
    if gaul_dir is None or worldcereal_tiles_dir is None:
        raise ValueError(
            "WorldCereal recipe requires both gaul_dir and worldcereal_tiles_dir. "
            "Point them at directories with GAUL shapefiles and pre-extracted "
            "AEZ GeoTIFFs respectively."
        )
    country_name = COUNTRY_TO_GAUL_NAME.get(country_norm, country_norm.title())
    boundary = gaul.get_admin_boundary(country_name, gaul_dir, level=0)
    country_geom = boundary.geometry.iloc[0]
    if clip_admin_l1:
        units = gaul.get_admin_units(country_name, gaul_dir, level=1, names=clip_admin_l1)
        from shapely.ops import unary_union  # local to keep top imports lean
        country_geom = unary_union(list(units.geometry))
    tiles = sorted(Path(worldcereal_tiles_dir).glob("*.tif"))
    if not tiles:
        raise FileNotFoundError(
            f"No AEZ GeoTIFFs found in {worldcereal_tiles_dir}. Use "
            "worldcereal.extract_aez_tile to populate it from the Zenodo ZIP."
        )
    density, transform = worldcereal.read_density_grid(
        tiles, country_geom, coarse_res_deg=coarse_res_deg,
    )
    gdf = build_pixel_mask_polygon(
        density, transform, country_geom,
        density_threshold=density_threshold,
        buffer_km=buffer_km,
        top_n=top_n,
    )
    return gdf, {
        "source": "worldcereal_v100",
        "source_url": worldcereal.ZENODO_RECORD_URL,
    }


def _build_cdl(
    country_norm: str,
    crop_norm: str,
    *,
    cdl_path: Path | None,
    cdl_state: str | None,
    cdl_year: int,
    density_threshold: float,
    buffer_km: float,
    top_n: int,
    gaul_dir: Path | None,
    clip_admin_l1: list[str] | None,
):
    if cdl_path is None:
        if cdl_state is None:
            raise ValueError("CDL recipe requires either cdl_path or cdl_state.")
        cdl_path = cdl.download_state_cdl(cdl_state, cdl_year, Path.cwd() / "cdl_cache")
    crop_classes = cdl.resolve_crop_classes(crop_norm)
    density, transform = cdl.read_density_grid(cdl_path, crop_classes=crop_classes)
    if gaul_dir is not None:
        boundary = gaul.get_admin_boundary("United States of America", gaul_dir, level=0)
        country_geom = boundary.geometry.iloc[0]
        if clip_admin_l1:
            units = gaul.get_admin_units(
                "United States of America", gaul_dir, level=1, names=clip_admin_l1,
            )
            from shapely.ops import unary_union
            country_geom = unary_union(list(units.geometry))
    else:
        import rasterio
        from shapely.geometry import box
        with rasterio.open(cdl_path) as src:
            from rasterio.warp import transform_bounds
            lon_min, lat_min, lon_max, lat_max = transform_bounds(
                src.crs, "EPSG:4326", *src.bounds, densify_pts=21,
            )
        country_geom = box(lon_min, lat_min, lon_max, lat_max)
    gdf = build_pixel_mask_polygon(
        density, transform, country_geom,
        density_threshold=density_threshold,
        buffer_km=buffer_km,
        top_n=top_n,
    )
    return gdf, {
        "source": f"cdl_{cdl_year}",
        "source_url": cdl.NASS_CROPSCAPE_BASE,
    }


def _build_corine(country_norm: str, crop_norm: str, defaults: dict[str, Any]):
    nuts_prefix = COUNTRY_TO_NUTS_PREFIX.get(country_norm)
    if nuts_prefix is None:
        raise ValueError(
            f"CORINE recipe requires a CORINE-covered country; got '{country_norm}'."
        )
    class_code = defaults.get("corine_class") or corine.resolve_class_code(crop_norm)
    raw = corine.pull_corine_polygons(nuts_prefix, class_code)
    gdf = corine.dissolve_polygons(raw, simplify_deg=0.01)
    return gdf, {
        "source": "corine_2018",
        "source_url": corine.EEA_CORINE_REST_URL,
        "corine_class": class_code,
    }


def _build_gaul(
    country_norm: str,
    *,
    gaul_dir: Path | None,
    admin_names: list[str] | None,
    buffer_km: float,
):
    if gaul_dir is None:
        raise ValueError("GAUL recipe requires gaul_dir.")
    country_name = COUNTRY_TO_GAUL_NAME.get(country_norm, country_norm.title())
    gdf = build_admin_boundary_polygon(
        country_name, gaul_dir,
        admin_level=1 if admin_names else 0,
        admin_names=admin_names,
        buffer_km=buffer_km,
    )
    return gdf, {
        "source": "gaul_2015",
        "source_url": gaul.GAUL_FAO_PORTAL,
    }


def _build_eucropmap(
    crop_norm: str,
    *,
    region_geom,
    nuts_id: str | None,
    nuts_geojson_path: Path | None,
    density_threshold: float,
    buffer_km: float,
    mode: str,
    top_n: int,
):
    """EUCROPMAP region-level recipe (Italy arable 2026-06). Needs a region geometry."""
    if region_geom is None:
        if nuts_id is None or nuts_geojson_path is None:
            raise ValueError(
                "EUCROPMAP recipe needs a region: pass region_geom (EPSG:4326 shapely) "
                "OR (nuts_id + nuts_geojson_path)."
            )
        nuts = gpd.read_file(nuts_geojson_path)
        sel = nuts[nuts["NUTS_ID"] == nuts_id]
        if sel.empty:
            raise ValueError(f"NUTS_ID '{nuts_id}' not found in {nuts_geojson_path}")
        region_geom = sel.to_crs("EPSG:4326").geometry.iloc[0]
    gdf = eucropmap.build_eucropmap_polygon(
        region_geom, crop_norm,
        density_threshold=density_threshold,
        buffer_m=buffer_km * 1000.0,
        mode=mode,
        top_n=top_n,
    )
    return gdf, {
        "source": "eucropmap_2018",
        "source_url": eucropmap.EUCROPMAP_PORTAL,
    }
