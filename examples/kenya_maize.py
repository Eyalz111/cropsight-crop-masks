"""Reproduce the Kenya maize polygon: WorldCereal d10/5km.

Locked recipe from `kenya-maize-2026/` (May 2026). Multi-year LOO mean LT@H 10.22%.
"""
from __future__ import annotations

import os
from pathlib import Path

from cropsight_masks import build_polygon

OUTPUT = Path(__file__).parent / "out" / "kenya_maize.geojson"


def main() -> None:
    wc_dir = os.environ.get("CROPMASK_WORLDCEREAL_DIR")
    gaul_dir = os.environ.get("CROPMASK_GAUL_DIR")
    if not wc_dir or not gaul_dir:
        raise SystemExit(
            "Set CROPMASK_WORLDCEREAL_DIR (path to pre-extracted Kenya AEZ tiles) "
            "and CROPMASK_GAUL_DIR (path to FAO GAUL shapefiles)."
        )
    gdf, manifest = build_polygon(
        country="Kenya",
        crop="maize",
        gaul_dir=Path(gaul_dir),
        worldcereal_tiles_dir=Path(wc_dir),
        output_path=OUTPUT,
        notes="Reproduces Kenya validation polygon (May 2026 session)",
    )
    print(f"built {len(gdf)} polygon(s), {manifest.source}, recipe={manifest.recipe}")
    print(f"  density_threshold={manifest.recipe_params['density_threshold']}")
    print(f"  buffer_km={manifest.recipe_params['buffer_km']}")
    print(f"  output: {OUTPUT}")


if __name__ == "__main__":
    main()
