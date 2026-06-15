# Data sources

Detailed catalog of the four upstream datasets this package consumes. Each
entry includes coverage, resolution, access path, license, and the wrapper
module in `cropsight_masks.sources` that talks to it.

---

## 1. ESA WorldCereal 2021 v100

**What:** Global, per-pixel cropland and crop-type classification at 10 m,
produced by an ESA-funded consortium (VITO et al.). Distributed in 106
Agro-Ecological Zone (AEZ) tiles per product, with one product per crop class.

**Coverage:** Global. 106 AEZ tiles cover all crop-relevant land.

**Crop products (relevant to current sessions):**
- `tc-maize-main` — main maize season
- `tc-maize-second` — second maize season (relay/secondary)
- `tc-wintercereals` — winter wheat + barley + rye (bundled as cereals)
- `tc-springcereals` — spring cereals
- `tc-annual` — active cropland (all temporary crops)
- `irrigation` — irrigation mask

**Resolution:** Native 10 m (uint8 GeoTIFF: 0 = not-class, 100 = class, 255 = NODATA).

**Update cadence:** v100 covers reference year 2021 (one-off release). The v200
release is in production for 2023/2024 data and is expected to add **sunflower,
rapeseed, millet, sorghum, barley, rye, soybean** as dedicated classes.

**Access paths:**
- **Zenodo (canonical):** one ZIP per crop product, each ~18 GB containing 106
  GeoTIFFs. Record: <https://zenodo.org/records/7875105>
- **Google Earth Engine:** `ESA/WorldCereal/2021/MODELS/v100` —
  programmatic access without local downloads.
- **VITO Terrascope / Digital Earth Africa:** alternative mirrors.

**License:** Creative Commons Attribution 4.0 International (CC BY 4.0).

**Wrapper:** `cropsight_masks.sources.worldcereal`
- `find_aez_tiles_for_country(country_geom, aez_geojson_path)` — resolve which
  AEZ tile IDs cover a country.
- `extract_aez_tile(zip_path, aez_id, output_dir)` — pull one tile out of the
  Zenodo ZIP.
- `read_density_grid(tile_paths, country_geom, coarse_res_deg)` — aggregate
  native 10 m pixels to a coarse density grid (this is the function used by
  Kenya / Tanzania / SA recipes).

**Gotchas:** see [GOTCHAS.md](GOTCHAS.md).

---

## 2. USDA Cropland Data Layer (CDL)

**What:** US-only per-pixel crop classification produced annually by NASS.

**Coverage:** Continental US, full state coverage from 2008 onwards. Hawaii
added in 2023 (HCDL). 85 possible categories (most states use 10–20).

**Resolution:** 30 m for 2008–2023 rasters; **10 m from 2024** onwards.

**Update cadence:** Annual. Final release typically ~6 months after harvest.

**Class codes (selected, full list at NASS metadata):**

| Code | Crop |
|---|---|
| 1 | Corn |
| 2 | Cotton |
| 3 | Rice |
| 4 | Sorghum |
| 5 | Soybeans |
| 6 | Sunflower |
| 21 | Barley |
| 22 | Durum wheat |
| 23 | Spring wheat (HRS) |
| 24 | Winter wheat (HRW / SRW) |
| 27 | Rye |
| 28 | Oats |
| 31 | Canola |
| 36 | Alfalfa |
| 69 | Grapes |

**Access paths:**
- **NASS CropScape:** per-state GeoTIFF download at
  <https://www.nass.usda.gov/Research_and_Science/Cropland/Release/>
- **Earth Engine:** `USDA/NASS/CDL` collection.

**License:** Public domain (NASS data is US Government work).

**Wrapper:** `cropsight_masks.sources.cdl`
- `resolve_crop_classes(crop_name)` — friendly-name → integer class codes.
- `download_state_cdl(state, year, cache_dir)` — locate or download a state
  GeoTIFF. (Currently expects local file; auto-download is a v0.2 task.)
- `read_density_grid(cdl_path, crop_classes, coarse_res_deg)` — aggregate to a
  coarse density grid in EPSG:4326.

---

## 3. CORINE Land Cover 2018

**What:** EEA harmonized land-cover product for Europe. 44 classes in a
3-level hierarchy.

**Coverage:** **EEA-39** — EU27 + Iceland, Norway, Liechtenstein, Switzerland +
Western Balkans (BA, ME, MK, RS, AL, XK) + Turkey. **Not** the UK
(UK separately maintained), **not** Moldova, **not** Ukraine.

**Resolution:** 100 m raster + vector. Minimum mapping unit 25 ha,
minimum mapping width 100 m.

**Update cadence:** 6-yearly (2000, 2006, 2012, 2018, 2024 pending).

**Agricultural classes (Level 3):**

| Code | Class |
|---|---|
| 211 | Non-irrigated arable land |
| 212 | Permanently irrigated land |
| 213 | Rice fields |
| 221 | Vineyards |
| 222 | Fruit trees and berry plantations |
| 223 | Olive groves |
| 231 | Pastures |
| 241 | Annual crops with permanent crops |
| 242 | Complex cultivation patterns |
| 243 | Land principally occupied by agriculture |

**Access paths:**
- **EEA ArcGIS REST endpoint:**
  <https://image.discomap.eea.europa.eu/arcgis/rest/services/Corine/CLC2018_WM/MapServer/0/query>
  Supports paginated vector queries by `Code_18` (class) and bbox.
- **Copernicus Land Monitoring Service:** bulk vector + raster downloads.
- **Earth Engine:** `COPERNICUS/CORINE/V20/100m`.

**License:** Free re-use with attribution (Copernicus terms).

**Wrapper:** `cropsight_masks.sources.corine`
- `resolve_class_code(crop_name)` — friendly-name → CLC class.
- `fetch_nuts_regions(country_prefix, level)` — pull NUTS-2 (or other level)
  boundaries from GISCO.
- `fetch_corine_class_in_bbox(class_code, bbox)` — paginated query against EEA
  endpoint.
- `pull_corine_polygons(country_prefix, class_code, nuts_level)` — orchestrator
  that fetches per-NUTS-region polygons and clips them.
- `dissolve_polygons(gdf, simplify_deg)` — collapse to a single footprint.

---

## 4. FAO GAUL 2015

**What:** Global Administrative Unit Layers — admin boundaries at Levels
0/1/2 maintained by FAO.

**Coverage:** Global. Universal at L0/L1/L2; deeper levels (3, 4+) available
selectively per country.

**Resolution:** Vector polygons.

**Update cadence:** 2015 snapshot (the canonical version this package uses).
Newer FAO admin products exist but GAUL 2015 remains the most widely-used
reference.

**Access paths:**
- **FAO portal:** <https://data.apps.fao.org/catalog/iso/>
- **Earth Engine:** `FAO/GAUL/2015/level0`, `…/level1`, `…/level2`.

**License:** Available under the FAO data use terms.

**Wrapper:** `cropsight_masks.sources.gaul`
- `find_shapefile(gaul_dir, level)` — locate a level's .shp file.
- `get_admin_boundary(country, gaul_dir, level)` — single-country boundary.
- `get_admin_units(country, gaul_dir, level, names)` — pick specific L1/L2
  units (e.g., the SA Maize Triangle states).

**Gotchas:** Level-2 archives sometimes ship without a `.prj` file. The
wrapper forces EPSG:4326 when CRS is missing. See [GOTCHAS.md](GOTCHAS.md).

---

## 5. OpenStreetMap — estate boundaries (manual / standalone)

**What:** Crowd-sourced geodata. Used here for one narrow but important case:
**single-operator specialty crops that have no per-pixel mask** (pineapple,
most tropical fruit — WorldCereal is cereals-only, CORINE is EU-only, CDL is
US-only). When one operator is the large majority of a country's output, the
operator's mapped estate boundary is the right polygon.

**Coverage:** Wherever the estate is mapped in OSM (well-mapped for large named
plantations; absent for smallholders).

**Access paths:**
- **OSM API (single known feature):**
  `https://api.openstreetmap.org/api/0.6/way/{id}/full.json` — returns the way +
  all its nodes; assemble nodes → Polygon. **Reliable** even when Overpass is down.
- **Overpass (discovery by tag):**
  `https://overpass-api.de/api/interpreter` — POST a query (e.g. `landuse=farmland`
  with `name`/`operator` matching the operator). **Requires a `User-Agent` header**
  (else HTTP 406) and frequently returns 504 under load — fall back to the OSM API.

**License:** ODbL (attribution + share-alike on derived geodata).

**Wrapper:** *none yet* — fetched via the standalone example
`examples/kenya_pineapple.py`. Promoting this to a `cropsight_masks.sources.osm`
module + an `osm_estate_boundary` recipe is a tracked follow-up.

**Worked example:** Kenya pineapple — Del Monte (OSM way 296609483,
`landuse=farmland`, 4,396 ha ≈ 0.90× the planted estimate). Shipped as
`data/polygons/kenya_pineapple_v1.geojson`. ⚠️ stress-test crop (out of the
model's envelope — see INVENTORY note + MBI II.10).

---

## Source × crop coverage matrix

See [DECISION_TREE.md](DECISION_TREE.md) for the live decision rule. Quick
summary of what each source can deliver:

| Crop family | WorldCereal v100 | CDL (US) | CORINE (EU) | OSM estate |
|---|---|---|---|---|
| Maize / corn | ✅ dedicated | ✅ class 1 | ⚠️ 211 (generic) | — |
| Pineapple / tropical fruit (single-operator) | ❌ | ❌ | ❌ | ✅ estate boundary |
| Wheat | ✅ "winter cereals" | ✅ 22/23/24 | ⚠️ 211 | — |
| Vineyards | ❌ | ✅ 69 | ✅ 221 | — |
| Olive groves | ❌ | n/a | ✅ 223 | — |
| Rice | ⚠️ in temp crops | ✅ 3 | ✅ 213 | — |
| Soybeans | ❌ (v200) | ✅ 5 | ⚠️ 211 | — |
| Sunflower | ❌ (v200) | ✅ 6 | ⚠️ 211 | — |
| Cotton | ❌ | ✅ 2 | ⚠️ 211 | — |
