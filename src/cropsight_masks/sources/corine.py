"""CORINE Land Cover 2018 — EEA vector land-cover product.

Coverage: EEA-39 (EU27 + EFTA + Western Balkans + Turkey). 44 classes in a
3-level hierarchy, minimum mapping unit 25 ha. Updated every 6 years.

We use the EEA ArcGIS REST endpoint for vector queries by land-cover class.
The natural recipe for CORINE is a **vector clip + dissolve**, not the
per-pixel density grid used for WorldCereal/CDL.
"""
from __future__ import annotations

import time

import geopandas as gpd
import requests
from shapely import make_valid
from shapely.geometry import shape
from shapely.ops import unary_union

EEA_CORINE_REST_URL = (
    "https://image.discomap.eea.europa.eu/arcgis/rest/services/"
    "Corine/CLC2018_WM/MapServer/0/query"
)
NUTS_REST_URL_TEMPLATE = (
    "https://gisco-services.ec.europa.eu/distribution/v2/nuts/geojson/"
    "NUTS_RG_10M_2024_4326_LEVL_{level}.geojson"
)
HEADERS = {"User-Agent": "cropsight-crop-masks/0.1"}

CORINE_CLASSES: dict[str, int] = {
    "non_irrigated_arable": 211,
    "arable": 211,
    "wheat": 211,
    "permanently_irrigated": 212,
    "rice": 213,
    "vineyards": 221,
    "wine": 221,
    "fruit_trees": 222,
    "olive_groves": 223,
    "olives": 223,
    "pastures": 231,
    "complex_cultivation": 242,
    "agriculture_natural_vegetation": 243,
}

EEA_COUNTRY_PREFIXES = {
    "BG", "RO", "HU", "PL", "CZ", "SK", "AT", "DE", "FR", "ES", "IT", "PT",
    "EL", "HR", "SI", "BE", "NL", "LU", "DK", "SE", "FI", "EE", "LV", "LT",
    "IE", "CY", "MT", "NO", "IS", "LI", "CH", "UK", "TR",
}


def fetch_nuts_regions(country_prefix: str, level: int = 2) -> list[dict]:
    """Return all NUTS features whose ID begins with `country_prefix`."""
    url = NUTS_REST_URL_TEMPLATE.format(level=level)
    r = requests.get(url, headers=HEADERS, timeout=180)
    r.raise_for_status()
    nuts = r.json()
    out = [f for f in nuts["features"] if f["properties"]["NUTS_ID"].startswith(country_prefix)]
    out.sort(key=lambda f: f["properties"]["NUTS_ID"])
    return out


def fetch_corine_class_in_bbox(
    class_code: int,
    minx: float,
    miny: float,
    maxx: float,
    maxy: float,
    *,
    page_size: int = 1000,
    max_retries: int = 3,
) -> list[dict]:
    """Page through CORINE features of a class inside an EPSG:4326 bbox."""
    all_features: list[dict] = []
    offset = 0
    while True:
        params = {
            "where": f"Code_18='{class_code}'",
            "geometry": f"{minx},{miny},{maxx},{maxy}",
            "geometryType": "esriGeometryEnvelope",
            "spatialRel": "esriSpatialRelIntersects",
            "inSR": 4326,
            "outSR": 4326,
            "outFields": "Code_18,Area_Ha",
            "returnGeometry": "true",
            "f": "geojson",
            "resultOffset": offset,
            "resultRecordCount": page_size,
        }
        last_err: Exception | None = None
        for attempt in range(max_retries):
            try:
                r = requests.get(EEA_CORINE_REST_URL, params=params, headers=HEADERS, timeout=300)
                r.raise_for_status()
                last_err = None
                break
            except Exception as e:
                last_err = e
                time.sleep(5 * (attempt + 1))
        if last_err is not None:
            raise last_err
        j = r.json()
        feats = j.get("features", [])
        all_features.extend(feats)
        if not j.get("exceededTransferLimit") or not feats:
            break
        offset += len(feats)
    return all_features


def pull_corine_polygons(
    country_prefix: str,
    class_code: int,
    *,
    nuts_level: int = 2,
) -> gpd.GeoDataFrame:
    """Pull CORINE class polygons for one country, clipped to each NUTS region.

    Returns a GeoDataFrame in EPSG:4326 with one row per CORINE polygon and
    an additional 'nuts_id' column attributing each polygon to a region.
    """
    if country_prefix not in EEA_COUNTRY_PREFIXES:
        raise ValueError(
            f"Country prefix '{country_prefix}' is not in CORINE coverage "
            f"(EEA-39). Known: {sorted(EEA_COUNTRY_PREFIXES)}"
        )
    regions = fetch_nuts_regions(country_prefix, level=nuts_level)
    rows: list[dict] = []
    for feat in regions:
        nid = feat["properties"]["NUTS_ID"]
        region_geom = make_valid(shape(feat["geometry"]))
        minx, miny, maxx, maxy = region_geom.bounds
        feats = fetch_corine_class_in_bbox(class_code, minx, miny, maxx, maxy)
        for f in feats:
            try:
                poly = make_valid(shape(f["geometry"]))
            except Exception:
                continue
            if poly.is_empty:
                continue
            try:
                clipped = poly.intersection(region_geom)
            except Exception:
                try:
                    clipped = poly.buffer(0).intersection(region_geom)
                except Exception:
                    continue
            if clipped.is_empty:
                continue
            rows.append({"nuts_id": nid, "corine_class": class_code, "geometry": clipped})
        time.sleep(0.5)
    return gpd.GeoDataFrame(rows, geometry="geometry", crs="EPSG:4326")


def dissolve_polygons(
    gdf: gpd.GeoDataFrame,
    *,
    simplify_deg: float = 0.0,
) -> gpd.GeoDataFrame:
    """Dissolve a GeoDataFrame into a single (Multi)Polygon; optional simplify."""
    dissolved = unary_union([make_valid(g) for g in gdf.geometry])
    if simplify_deg > 0:
        dissolved = dissolved.simplify(simplify_deg, preserve_topology=True)
    return gpd.GeoDataFrame({"name": ["dissolved"]}, geometry=[dissolved], crs="EPSG:4326")


def resolve_class_code(crop: str) -> int:
    """Translate a friendly crop name into a CORINE class code."""
    crop = crop.lower().replace(" ", "_")
    if crop in CORINE_CLASSES:
        return CORINE_CLASSES[crop]
    raise KeyError(
        f"Unknown CORINE crop '{crop}'. Known: {sorted(CORINE_CLASSES.keys())}"
    )
