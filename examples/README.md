# Examples

Each script here reproduces one of the validated polygons shipped in
`../data/polygons/`. They are intentionally short — most of the work is done by
the library's `build_polygon` function and the per-(country, crop) defaults
locked into `cropsight_masks.api.DEFAULTS`.

## What you need on disk

Examples expect their source data to be cached locally. Set environment variables
once and all examples pick them up:

```bash
# WorldCereal pre-extracted AEZ tiles + Zenodo ZIP cache + AEZ catalog GeoJSON
export CROPMASK_WORLDCEREAL_DIR="/path/to/worldcereal/native_10m"
export CROPMASK_AEZ_GEOJSON="/path/to/WorldCereal_AEZ.geojson"

# FAO GAUL Level-0/1 shapefiles
export CROPMASK_GAUL_DIR="/path/to/gaul"

# USDA CDL per-state GeoTIFFs
export CROPMASK_CDL_DIR="/path/to/cdl"
```

The example scripts read those env vars and fail with a clear message if anything
is missing. They do **not** download source data automatically — that's
deliberate; source datasets are tens of GB and the user should consent.

## How to run

```bash
python examples/kenya_maize.py
```

Each script writes its output to `examples/out/<region>_<crop>.geojson` alongside
a sidecar `.manifest.json`. CORINE-based examples (Italy/Bulgaria/Romania) hit the
EEA WMS endpoint live — expect ~1 minute per run.
