"""Reproduce the Sicilia vineyards polygon: CORINE 221.

CORINE class 221 = "vineyards". The cleanest source for EU wine validation —
WorldCereal does not have a dedicated vineyards class. Outputs the dissolved
NUTS-2 region polygon for Sicilia (ITG1).
"""
from __future__ import annotations

from pathlib import Path

from cropsight_masks.sources import corine

OUTPUT = Path(__file__).parent / "out" / "italy_wine_sicilia.geojson"


def main() -> None:
    raw = corine.pull_corine_polygons("ITG1", class_code=221)
    if raw.empty:
        raise SystemExit("No CORINE 221 features returned for Sicilia (ITG1).")
    gdf = corine.dissolve_polygons(raw, simplify_deg=0.005)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    gdf.to_file(OUTPUT, driver="GeoJSON")
    print("built dissolved CORINE 221 footprint for Sicilia (ITG1)")
    print(f"  features fetched: {len(raw)}")
    print(f"  output: {OUTPUT}")
    print("Note: this example calls the CORINE recipe directly because Sicilia")
    print("is a single NUTS-2 region (ITG1); use build_polygon('Italy', 'wine')")
    print("to dissolve over all of Italy instead.")


if __name__ == "__main__":
    main()
