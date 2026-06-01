# Extending the toolkit

How to add a new (country, crop), a new data source, or a new recipe.

## Adding a new (country, crop)

This is the common case — you've just validated a new region and want to
land its polygon in the package.

### Step 1 — Build the polygon manually first

Don't skip the validation session. Build a polygon with the existing
recipes, run it through the model, confirm a sane MAPE. Lock the recipe
parameters (`density_threshold`, `buffer_km`, etc.). See the
`crop-yield-validation/<session>/scripts/` for examples of session-specific
builders.

### Step 2 — Add the defaults

Edit `src/cropsight_masks/api.py`. Append to the `DEFAULTS` dict:

```python
DEFAULTS[("ghana", "maize")] = {
    "source": "worldcereal",
    "density_threshold": 0.15,
    "buffer_km": 3.0,
    "coarse_res_deg": 0.008,
}
```

If the country isn't in `COUNTRY_TO_GAUL_NAME` or `COUNTRY_TO_NUTS_PREFIX`,
add it there too.

### Step 3 — Add an example

Create `examples/ghana_maize.py` following the pattern of an existing example.
Keep it short: import `build_polygon`, set the env-var-driven paths, call it.

### Step 4 — Ship a pre-built polygon

Place the validated polygon at
`data/polygons/ghana_maize_v1.geojson` and write a
`data/polygons/ghana_maize_v1.geojson.manifest.json` sidecar following the
schema of existing manifests.

### Step 5 — Update the support matrix

Add a row to the README "Support matrix" table and to
[`data/polygons/INVENTORY.md`](../data/polygons/INVENTORY.md).

### Step 6 — Test

Add a parametrize entry in `tests/test_examples_smoke.py` so the new example
gets a smoke-import test. If the new (country, crop) exercises a code path
not covered today, add a `tests/test_api.py` assertion.

---

## Adding a new data source

Less common — only needed when the existing four (WorldCereal, CDL, CORINE,
GAUL) don't cover a region. Examples of plausible additions: ESA Sentinel-2
GLOBAL cropland (when published), India's Bhuvan AGRI, China NLD.

### Step 1 — Implement the source module

Create `src/cropsight_masks/sources/<source_name>.py`. Mirror the interface
of an existing module:

- Constants block at the top (URLs, class codes, sentinel pixel values).
- `resolve_<thing>(crop_or_class_name)` — friendly-name resolver.
- `read_density_grid(...)` — if per-pixel; returns `(np.ndarray, Affine)`.
- `pull_<source>_polygons(...)` — if vector-native.

Add the module to `sources/__init__.py`.

### Step 2 — Wire into the API

Add a `_build_<source_name>(...)` helper to `src/cropsight_masks/api.py` and
extend the `source` Literal type and the `_auto_route` function.

### Step 3 — Document

Add a new section to [DATA_SOURCES.md](DATA_SOURCES.md), update the matrix in
[DECISION_TREE.md](DECISION_TREE.md), and add any source-specific gotchas to
[GOTCHAS.md](GOTCHAS.md).

### Step 4 — Tests

Add a test module `tests/test_sources_<source>.py` covering at minimum the
resolver and one mock-data integration test.

---

## Adding a new recipe

Even rarer — recipes are the algorithm that turns source output into a
polygon. Today we have two (`pixel_mask`, `admin_boundary`). A plausible
addition: `seasonal_composite` — blend two crop products across seasons.

### Step 1 — Implement

Add `src/cropsight_masks/recipes/<recipe_name>.py` exposing a single
`build_<recipe>_polygon(...)` function that returns a `gpd.GeoDataFrame` in
EPSG:4326.

### Step 2 — Wire into the API

Extend the routing in `api.build_polygon` to call the new recipe. Update
the manifest's `recipe` field schema.

### Step 3 — Tests

Add coverage in `tests/test_recipes.py` against synthetic data.

---

## Updating a data source version

When WorldCereal ships v200 (2024 data, new crop classes), the upgrade is:

1. Add new crop product entries to `WC_CROP_TO_PRODUCT`.
2. Bump `source` field in manifests written by the API to `worldcereal_v200`.
3. Re-build shipped polygons with v200 data; bump `v1` → `v2` in filenames.
4. Update [DATA_SOURCES.md](DATA_SOURCES.md) to reflect new resolution / classes.
5. Bump package version (`pyproject.toml`) — 0.1.x → 0.2.0.

The `build_polygon` API does **not** change. Callers just get richer results.

---

## Contribution flow

1. Branch from `main`: `git checkout -b feature/ghana-maize`.
2. Implement following the steps above.
3. Run tests: `pytest`. Run lint: `ruff check .`.
4. Open a PR. Include the manifest's `notes` field (one-paragraph context).
5. CI must pass before merge.
6. Tag a release if any shipped polygon or public API changed:
   `git tag v0.1.1 && git push --tags`.
