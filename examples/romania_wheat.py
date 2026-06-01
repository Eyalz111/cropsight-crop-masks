"""Reproduce the Romania wheat polygon: CORINE 211.

Same recipe as Bulgaria — large EU country with most wheat falling under
CORINE's non-irrigated arable class.
"""
from __future__ import annotations

from pathlib import Path

from cropsight_masks import build_polygon

OUTPUT = Path(__file__).parent / "out" / "romania_wheat.geojson"


def main() -> None:
    gdf, manifest = build_polygon(
        country="Romania",
        crop="wheat",
        output_path=OUTPUT,
        notes="Reproduces Romania wheat polygon (BG/RO wheat session)",
    )
    print(f"built {len(gdf)} polygon(s), {manifest.source}, recipe={manifest.recipe}")
    print(f"  corine_class: {manifest.recipe_params['corine_class']}")
    print(f"  output: {OUTPUT}")


if __name__ == "__main__":
    main()
