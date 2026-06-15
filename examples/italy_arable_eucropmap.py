"""Build Italy arable-crop masks from EUCROPMAP 2018 — streamed, no download.

Demonstrates the dense-vs-sparse density-threshold rule (MBI II.11), validated on
19 NUTS-2 regions across soy / maize / durum (Italy arable 2026-06):
  * SPARSE crop (soy, ~14% recall)        -> LOOSE mask  (density 0.05, buffer 1 km)
  * DENSE crop (maize, southern durum)    -> TIGHT mask  (density 0.20-0.30, 0.5 km)

The per-crop defaults in api.DEFAULTS already encode this; just pass the crop.
Needs a NUTS-2 boundary GeoJSON with a 'NUTS_ID' field (Eurostat GISCO, or the
cached one used in validation). EUCROPMAP itself is streamed via /vsicurl/.
"""
from __future__ import annotations

from pathlib import Path

from cropsight_masks import build_polygon

# Point this at a NUTS-2 (level-2) GeoJSON with a 'NUTS_ID' column.
NUTS_GEOJSON = Path("nuts2.geojson")
OUT = Path(__file__).parent / "out"

JOBS = [
    # (label, NUTS_ID, crop) — per-crop DEFAULTS pick the right tightness automatically
    ("Veneto soy",   "ITH3", "soy"),     # sparse -> loose d05
    ("Veneto maize", "ITH3", "maize"),   # dense  -> tight d30
    ("Puglia durum", "ITF4", "durum"),   # dense south -> tight d20
]


def main() -> None:
    if not NUTS_GEOJSON.exists():
        raise SystemExit(f"Provide a NUTS-2 GeoJSON at {NUTS_GEOJSON} (needs a NUTS_ID field).")
    OUT.mkdir(parents=True, exist_ok=True)
    for label, nuts_id, crop in JOBS:
        gdf, manifest = build_polygon(
            "Italy", crop,
            source="eucropmap",
            nuts_id=nuts_id,
            nuts_geojson_path=NUTS_GEOJSON,
            output_path=OUT / f"{label.replace(' ', '_').lower()}.geojson",
        )
        area_ha = gdf.to_crs(3035).area.sum() / 1e4
        print(f"{label:14s}: {len(gdf)} part(s), {area_ha:,.0f} ha  (recipe {manifest.recipe})")


if __name__ == "__main__":
    main()
