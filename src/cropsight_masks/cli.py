"""`cropmask` CLI — thin wrapper over the build_polygon API."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from cropsight_masks import build_polygon
from cropsight_masks.api import DEFAULTS, _auto_route, _normalize_country
from cropsight_masks.manifest import read_manifest
from cropsight_masks.verify import check_area_ratio


def _cmd_build(args: argparse.Namespace) -> int:
    kwargs: dict = {"output_path": Path(args.output) if args.output else None}
    if args.source != "auto":
        kwargs["source"] = args.source
    if args.density is not None:
        kwargs["density_threshold"] = args.density
    if args.buffer_km is not None:
        kwargs["buffer_km"] = args.buffer_km
    if args.top_n is not None:
        kwargs["top_n"] = args.top_n
    if args.gaul_dir:
        kwargs["gaul_dir"] = Path(args.gaul_dir)
    if args.worldcereal_tiles_dir:
        kwargs["worldcereal_tiles_dir"] = Path(args.worldcereal_tiles_dir)
    if args.aez_geojson:
        kwargs["aez_geojson_path"] = Path(args.aez_geojson)
    if args.cdl_path:
        kwargs["cdl_path"] = Path(args.cdl_path)
    if args.cdl_state:
        kwargs["cdl_state"] = args.cdl_state
    if args.cdl_year:
        kwargs["cdl_year"] = args.cdl_year
    if args.clip_admin_l1:
        kwargs["clip_admin_l1"] = [n.strip() for n in args.clip_admin_l1.split(",")]
    gdf, manifest = build_polygon(args.country, args.crop, **kwargs)
    if args.output:
        print(f"polygon written: {args.output}")
        print(f"manifest written: {args.output}.manifest.json")
    else:
        print(f"built polygon (not saved): {len(gdf)} feature(s), {manifest.source} source")
    return 0


def _cmd_list_sources(_args: argparse.Namespace) -> int:
    print("Available crop-mask data sources:\n")
    print("  worldcereal  ESA WorldCereal 2021 v100 (global per-pixel, 10 m)")
    print("  cdl          USDA Cropland Data Layer (US per-pixel, 30 m / 10 m from 2024)")
    print("  corine       EEA CORINE Land Cover 2018 (EU vector, 100 m)")
    print("  gaul         FAO GAUL 2015 admin boundaries (global, no crop info)")
    print("\nSee docs/DATA_SOURCES.md for the full catalog.")
    return 0


def _cmd_describe(args: argparse.Namespace) -> int:
    country_norm = _normalize_country(args.country)
    crop_norm = args.crop.strip().lower()
    defaults = DEFAULTS.get((country_norm, crop_norm))
    if defaults is None:
        chosen = _auto_route(country_norm, crop_norm)
        print(f"No locked defaults for ({args.country}, {args.crop}).")
        print(f"Auto-route would pick: {chosen}")
        print("Pass parameters explicitly when calling build_polygon().")
        return 0
    print(f"Locked recipe for ({args.country}, {args.crop}):")
    for k, v in defaults.items():
        print(f"  {k}: {v}")
    return 0


def _cmd_verify(args: argparse.Namespace) -> int:
    import geopandas as gpd
    polygon_path = Path(args.polygon)
    gdf = gpd.read_file(polygon_path)
    manifest_path = polygon_path.with_suffix(polygon_path.suffix + ".manifest.json")
    if manifest_path.exists():
        manifest = read_manifest(manifest_path)
        print(f"manifest: {manifest.source} | recipe={manifest.recipe} | built {manifest.build_date}")
    else:
        print(f"WARNING: no manifest at {manifest_path}")
    if args.reference_ha is not None:
        report = check_area_ratio(
            gdf,
            args.reference_ha,
            recipe=(manifest.recipe if manifest_path.exists() else "pixel_mask"),
        )
        print(report.describe())
        return 0 if report.within_band else 1
    print(f"polygon: {len(gdf)} feature(s), CRS={gdf.crs}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="cropmask", description="CropSight crop-mask toolkit.")
    sub = p.add_subparsers(dest="cmd", required=True)

    pb = sub.add_parser("build", help="Build a polygon for (country, crop).")
    pb.add_argument("country")
    pb.add_argument("crop")
    pb.add_argument("--source", default="auto", choices=["auto", "worldcereal", "cdl", "corine", "gaul"])
    pb.add_argument("--density", type=float, default=None, dest="density")
    pb.add_argument("--buffer-km", type=float, default=None, dest="buffer_km")
    pb.add_argument("--top-n", type=int, default=None, dest="top_n")
    pb.add_argument("--gaul-dir", default=None)
    pb.add_argument("--worldcereal-tiles-dir", default=None)
    pb.add_argument("--aez-geojson", default=None)
    pb.add_argument("--cdl-path", default=None)
    pb.add_argument("--cdl-state", default=None)
    pb.add_argument("--cdl-year", type=int, default=None)
    pb.add_argument("--clip-admin-l1", default=None, help="Comma-separated Level-1 names")
    pb.add_argument("--output", "-o", default=None)
    pb.set_defaults(func=_cmd_build)

    pls = sub.add_parser("list-sources", help="List supported data sources.")
    pls.set_defaults(func=_cmd_list_sources)

    pd = sub.add_parser("describe-recipe", help="Show locked recipe defaults for (country, crop).")
    pd.add_argument("--country", required=True)
    pd.add_argument("--crop", required=True)
    pd.set_defaults(func=_cmd_describe)

    pv = sub.add_parser("verify", help="Sanity-check a built polygon.")
    pv.add_argument("polygon")
    pv.add_argument("--reference-ha", type=float, default=None)
    pv.set_defaults(func=_cmd_verify)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
