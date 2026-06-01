"""Reproduce the Kansas HRW wheat polygon: USDA CDL.

Locked recipe from `us-wheat-2022-leadtime/`. CDL class 24 (winter wheat) is
the HRW-relevant class in the High Plains.
"""
from __future__ import annotations

import os
from pathlib import Path

from cropsight_masks import build_polygon

OUTPUT = Path(__file__).parent / "out" / "us_wheat_kansas.geojson"


def main() -> None:
    cdl_dir = os.environ.get("CROPMASK_CDL_DIR")
    gaul_dir = os.environ.get("CROPMASK_GAUL_DIR")
    if not cdl_dir:
        raise SystemExit(
            "Set CROPMASK_CDL_DIR (path containing CDL_<year>_<fips>.tif files)."
        )
    cdl_path = next(Path(cdl_dir).glob("CDL_2023_20.tif"), None)
    if cdl_path is None:
        raise SystemExit(
            f"CDL_2023_20.tif (Kansas 2023) not found in {cdl_dir}. "
            "Download from https://www.nass.usda.gov/Research_and_Science/Cropland/Release/"
        )
    gdf, manifest = build_polygon(
        country="United States",
        crop="hrw_wheat",
        source="cdl",
        cdl_path=cdl_path,
        cdl_state="KS",
        cdl_year=2023,
        gaul_dir=Path(gaul_dir) if gaul_dir else None,
        output_path=OUTPUT,
        notes="Reproduces Kansas HRW polygon (US wheat 2022 lead-time session)",
    )
    print(f"built {len(gdf)} polygon(s), {manifest.source}, recipe={manifest.recipe}")
    print(f"  output: {OUTPUT}")


if __name__ == "__main__":
    main()
