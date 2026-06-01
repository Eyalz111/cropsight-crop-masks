"""Reproduce the South Africa maize polygon: WorldCereal d20/2km.

Locked recipe from `south-africa-maize-2026/` (Run 05). Clipped to the SA
"Maize Triangle" — Free State + Mpumalanga + North West — via Level-1 admin
filter, then per-pixel density mask.
"""
from __future__ import annotations

import os
from pathlib import Path

from cropsight_masks import build_polygon

OUTPUT = Path(__file__).parent / "out" / "south_africa_maize.geojson"


def main() -> None:
    wc_dir = os.environ.get("CROPMASK_WORLDCEREAL_DIR")
    gaul_dir = os.environ.get("CROPMASK_GAUL_DIR")
    if not wc_dir or not gaul_dir:
        raise SystemExit(
            "Set CROPMASK_WORLDCEREAL_DIR (path to pre-extracted SA AEZ tiles) "
            "and CROPMASK_GAUL_DIR."
        )
    gdf, manifest = build_polygon(
        country="South Africa",
        crop="maize",
        gaul_dir=Path(gaul_dir),
        worldcereal_tiles_dir=Path(wc_dir),
        clip_admin_l1=["Free State", "Mpumalanga", "North West"],
        output_path=OUTPUT,
        notes="Reproduces SA Maize Triangle polygon (June 2026 session, Run 05)",
    )
    print(f"built {len(gdf)} polygon(s), {manifest.source}, recipe={manifest.recipe}")
    print(f"  clip: {manifest.recipe_params['clip_admin_l1']}")
    print(f"  output: {OUTPUT}")


if __name__ == "__main__":
    main()
