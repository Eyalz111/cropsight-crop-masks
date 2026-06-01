"""Reproduce the Bulgaria wheat polygon: CORINE 211.

CORINE class 211 = "non-irrigated arable land" — the most relevant proxy for
wheat in EU countries. The model has been validated against this proxy in the
BG/RO wheat session.
"""
from __future__ import annotations

from pathlib import Path

from cropsight_masks import build_polygon

OUTPUT = Path(__file__).parent / "out" / "bulgaria_wheat.geojson"


def main() -> None:
    gdf, manifest = build_polygon(
        country="Bulgaria",
        crop="wheat",
        output_path=OUTPUT,
        notes="Reproduces Bulgaria wheat polygon (BG/RO wheat session)",
    )
    print(f"built {len(gdf)} polygon(s), {manifest.source}, recipe={manifest.recipe}")
    print(f"  corine_class: {manifest.recipe_params['corine_class']}")
    print(f"  output: {OUTPUT}")


if __name__ == "__main__":
    main()
