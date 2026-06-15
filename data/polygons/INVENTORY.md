# Pre-built polygon inventory

These polygons are shipped with the package so reviewers can see what a built
output looks like without running anything. Each polygon has a sidecar
`.manifest.json` describing exactly how it was built.

| File | Country | Crop | Source | Recipe | Validation session |
|---|---|---|---|---|---|
| `kenya_maize_v1.geojson` | Kenya | maize | WorldCereal v100 | pixel_mask, d=0.10, buf=5 km | `kenya-maize-2026/` |
| `tanzania_maize_v1.geojson` | Tanzania | maize | WorldCereal v100 | pixel_mask, d=0.20, buf=2 km (tight) | `tanzania-maize-2026/` |
| `south_africa_maize_v1.geojson` | South Africa | maize | WorldCereal v100 | pixel_mask, d=0.20, buf=2 km, clip Maize Triangle | `south-africa-maize-2026/` |
| `us_wheat_kansas_v1.geojson` | US (Kansas) | HRW wheat | USDA CDL 2022 | pixel_mask, class 24 | `us-wheat-2022-leadtime/` |
| `italy_wine_sicilia_v1.geojson` | Italy (Sicilia) | wine grapes | CORINE 2018 | vector_clip, class 221, dissolved | `italian-wine-validation-and-first-leadtime-2024-25/` |
| `bulgaria_wheat_v1.geojson` | Bulgaria | wheat | CORINE 2018 | vector_clip, class 211, dissolved + simplified | `wheat-validation/` |
| `romania_wheat_v1.geojson` | Romania | wheat | CORINE 2018 | vector_clip, class 211, dissolved + simplified | `wheat-validation/` |
| `kenya_pineapple_v1.geojson` | Kenya | pineapple | OpenStreetMap (way 296609483) | osm_estate_boundary, Del Monte estate (4,396 ha) | `kenya-pineapple-2026/` ⚠️ stress-test |

> ⚠️ **`kenya_pineapple_v1`** is a real Del Monte estate boundary (4,396 ha ≈ 0.90× the planted estimate), but pineapple was a *stress-test*: a perennial + irrigated + single-operator crop is out of the model's envelope (no epoch budget beat a trailing-3yr baseline — see MBI II.10). The polygon is sound and reusable as a known-label pineapple training site; the crop is just not weather-driven. It uses a new recipe (`osm_estate_boundary`) for single-operator specialty crops with no per-pixel mask.

## Loading a polygon

```python
import geopandas as gpd
from cropsight_masks.manifest import read_manifest

gdf = gpd.read_file("data/polygons/kenya_maize_v1.geojson")
manifest = read_manifest("data/polygons/kenya_maize_v1.geojson.manifest.json")

print(manifest.recipe, manifest.recipe_params)
```

## Rebuilding from scratch

Every shipped polygon can be rebuilt by running the matching example script in
`../../examples/` against the same source data — the example reads the same
defaults and produces (within source-version stability) the same polygon.

## Naming convention

`<country>_<crop>_v<N>.geojson`

The version suffix is bumped when either the source dataset version changes
(e.g. WorldCereal v100 → v200) or the locked recipe parameters change.
