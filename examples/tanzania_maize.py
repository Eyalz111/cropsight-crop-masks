"""Reproduce the Tanzania maize polygon: WorldCereal d20/2km TIGHT.

Locked recipe from `tanzania-maize-2026/`. The tighter density threshold and
smaller buffer were necessary because Tanzania's broader low-density swathes
washed out the Lakes-region signal at the Kenya recipe.
"""
from __future__ import annotations

import os
from pathlib import Path

from cropsight_masks import build_polygon

OUTPUT = Path(__file__).parent / "out" / "tanzania_maize.geojson"


def main() -> None:
    wc_dir = os.environ.get("CROPMASK_WORLDCEREAL_DIR")
    gaul_dir = os.environ.get("CROPMASK_GAUL_DIR")
    if not wc_dir or not gaul_dir:
        raise SystemExit(
            "Set CROPMASK_WORLDCEREAL_DIR (path to pre-extracted Tanzania AEZ tiles) "
            "and CROPMASK_GAUL_DIR."
        )
    gdf, manifest = build_polygon(
        country="Tanzania",
        crop="maize",
        gaul_dir=Path(gaul_dir),
        worldcereal_tiles_dir=Path(wc_dir),
        output_path=OUTPUT,
        notes="Reproduces Tanzania validation polygon (May 2026 session)",
    )
    print(f"built {len(gdf)} polygon(s), {manifest.source}, recipe={manifest.recipe}")
    print(f"  density_threshold={manifest.recipe_params['density_threshold']}")
    print(f"  buffer_km={manifest.recipe_params['buffer_km']}")
    print(f"  output: {OUTPUT}")


if __name__ == "__main__":
    main()
