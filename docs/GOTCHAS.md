# Operational gotchas

Cross-source pitfalls we've hit across 8 validation sessions. Read this before
running into them yourself.

## WorldCereal

### AEZ-tile boundaries can split a single country

Kenya needed 3 tiles (12048, 31114, 36124). Tanzania needed 2 (9030, 12048).
South Africa needed 2 (30112, 10162). If you forget to enumerate them all, the
density grid in the missing AEZ becomes zero and your polygon truncates.

**Mitigation:** `worldcereal.find_aez_tiles_for_country` uses the AEZ catalog
to enumerate all tiles intersecting the country bbox. Always call it instead
of hardcoding tile IDs.

### Density-threshold dual effect (MBI II.7)

When you tighten the density threshold from 0.10 → 0.20, the polygon shrinks
AND its centroid may shift. We saw this on Tanzania: d=0.10 captured the
Southern Highlands; d=0.20 collapsed to the Lakes region. Both are real but
represent different micro-climates.

**Mitigation:** when changing density thresholds, render a quick-look plot
(`verify.render_quicklook`) and check the polygon's centroid before re-training.

### Grid resolution sweet spot (MBI II.8)

The downstream weather-sampling step in the model has its own resolution.
We found `res=10` (~36 points per ~10M ha polygon) is the sweet spot; `res=14`
oversamples and `res=6` undersamples. This is a model-side concern, not a
polygon-builder concern, but worth knowing when sizing polygons.

### v100 is a one-off

The full 2021 maize ZIP is 18 GB. Plan disk space accordingly. v200 (in
progress) will bring more crops but the per-product ZIPs will stay large.

## USDA CDL

### State-by-state download required

CDL is distributed per state, not as a single CONUS raster. For a multi-state
polygon (e.g., the US wheat 6-state session), iterate per state and union the
density grids.

### Resolution change at 2024

CDL switched from 30 m to 10 m starting in 2024 (and 2023 for Hawaii). When
mixing years, normalize resolutions explicitly — don't assume 30 m.

### NASS occasionally restructures download URLs

`cdl.download_state_cdl` currently expects the file to be on disk. When
auto-download lands in a future version, expect the URL pattern to drift —
hard-coding it is unwise.

## CORINE

### Outside EEA-39, returns empty

CORINE has no Moldova, no Ukraine, no Russia, no Mediterranean Africa. The
wrapper raises a clear error if you pass an out-of-coverage country — don't
ignore it.

### 211 is a wheat *proxy*, not wheat

CORINE class 211 = "non-irrigated arable land". It includes wheat, but also
sunflower, rapeseed, sugar beet, etc. Validated against ISTAT/NSI wheat-yield
CSVs on BG/RO it still works because the weather signal averages out — but
the polygon is bigger than "wheat".

For *strict* wheat polygons in EU, prefer WorldCereal's `tc-wintercereals`
class (knowing it bundles wheat+barley+rye).

### EEA endpoint paginates at 1000 features

The `fetch_corine_class_in_bbox` helper handles pagination automatically.
If you write a custom query, mind the `exceededTransferLimit` flag.

## FAO GAUL

### Level-2 archives sometimes ship without a `.prj` file

The wrapper sets EPSG:4326 explicitly when CRS is missing. If you read GAUL
shapefiles yourself, do the same.

### Admin names drift over time

GAUL 2015's L1 names for some African countries pre-date 2013 administrative
reorganizations (e.g., Kenya counties post-devolution). Always verify L1
names against a current admin map before trusting them.

### "Tanzania" is "United Republic of Tanzania" in GAUL

Country names follow ISO long-form conventions. The `COUNTRY_TO_GAUL_NAME`
map in `api.py` translates friendly names → GAUL canonical names. Check it
when adding a new country.

## Cross-source

### MAPE loss + kg/ha → vanishing gradient (MBI II.1)

This is a model-side gotcha, not a polygon-builder one, but it bites every
new session: yield CSVs in kg/ha cause the MAPE-loss gradient (1/y_true) to
underflow and the model predicts ~mean for all years. Convert to t/ha
**before** feeding the model. (The polygon-builder does not touch the CSV;
this is documented here as a session-onboarding note.)

### Emoji in print statements crash on Windows cp1252

Operational tweak: every `print` in the package uses ASCII only. If you patch
the code in a session, keep it ASCII or run `python -X utf8`. See the model
code's `open_meteo_api.py:167` emoji patch for context.

### File paths with spaces

The CropSight workspace root has a space in it (`CropSight dev 17.5.26`).
Always quote paths in shell commands. In Python paths, prefer `pathlib.Path`
or raw strings.
