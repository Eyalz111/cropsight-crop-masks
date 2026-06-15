"""Reproduce the Kenya pineapple polygon: Del Monte estate boundary from OSM.

Recipe: `osm_estate_boundary` — for single-operator specialty crops that have
NO per-pixel mask (WorldCereal = cereals only; CORINE = EU only). When one
operator is the large majority of national output, the real estate boundary is
the right polygon, not an admin boundary or a density-thresholded mask.

This is a *standalone* fetch: OSM is not yet a package `sources/` module, so we
hit the OSM API directly here (the reliable fallback when public Overpass is
overloaded). Promoting this to `cropsight_masks.sources.osm` + an
`osm_estate_boundary` recipe is a tracked follow-up.

⚠️ Kenya pineapple was a STRESS-TEST. The boundary is sound, but the crop
(perennial + irrigated + single-operator) is out of the weather-yield model's
envelope — no epoch budget beat a trailing-3yr baseline. See
`crop-yield-validation/kenya-pineapple-2026/` and MBI II.10.
"""
from __future__ import annotations

from pathlib import Path

OUTPUT = Path(__file__).parent / "out" / "kenya_pineapple.geojson"
OSM_WAY_ID = 296609483  # "Del Monte Kenya Pinneapple Farm", landuse=farmland
HEADERS = {"User-Agent": "cropsight-crop-masks/0.1 (research; contact eyalz111@gmail.com)"}


def fetch_osm_way_polygon(way_id: int):
    """Fetch a single OSM way's geometry and return a shapely Polygon."""
    import requests
    from shapely.geometry import Polygon

    url = f"https://api.openstreetmap.org/api/0.6/way/{way_id}/full.json"
    r = requests.get(url, headers=HEADERS, timeout=60)
    r.raise_for_status()
    els = r.json()["elements"]
    nodes = {e["id"]: (e["lon"], e["lat"]) for e in els if e["type"] == "node"}
    way = next(e for e in els if e["type"] == "way")
    coords = [nodes[n] for n in way["nodes"]]
    if coords[0] != coords[-1]:
        coords.append(coords[0])
    return Polygon(coords), way.get("tags", {})


def main() -> None:
    import geopandas as gpd

    poly, tags = fetch_osm_way_polygon(OSM_WAY_ID)
    gdf = gpd.GeoDataFrame(
        {"name": [tags.get("name")], "operator": ["Del Monte Kenya Ltd"], "crop": ["pineapple"]},
        geometry=[poly], crs=4326,
    )
    area_ha = gdf.to_crs(6933).area.iloc[0] / 1e4
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    gdf.to_file(OUTPUT, driver="GeoJSON")
    print(f"built Del Monte estate boundary: {area_ha:,.0f} ha (OSM way {OSM_WAY_ID})")
    print(f"  output: {OUTPUT}")


if __name__ == "__main__":
    main()
