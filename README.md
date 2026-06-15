# cropsight-crop-masks

Internal toolkit for building crop-mask polygons that feed CropSight's yield-prediction model. Consolidates the polygon-extraction patterns we've developed across 8 validation sessions (BG/RO wheat, Italy wine, US wheat, Kenya/Tanzania/SA maize) into one parameterized Python package with sensible per-region defaults.

**Status:** v0.1.0. Internal use only. Upstream of Roye's model — does not modify the model itself.

---

## What's in this repo

| Piece | Purpose |
|---|---|
| `src/cropsight_masks/` | The package: 5 source modules (WorldCereal, CDL, CORINE, GAUL, EUCROPMAP), 2 recipes (pixel-mask, admin-boundary) + EUCROPMAP density-mask, CLI |
| `examples/` | One reproducible script per validated region |
| `data/polygons/` | 7 pre-built polygons with provenance manifests (see [INVENTORY](data/polygons/INVENTORY.md)) |
| `docs/` | Source catalog, decision tree, gotchas, contribution guide |

---

## 30-second quick start

```bash
# 1. Install
git clone <repo-url> cropsight-crop-masks
cd cropsight-crop-masks
pip install -e .[dev]

# 2. Build a polygon
cropmask build kenya maize --output kenya_maize.geojson

# 3. Or use the Python API
python -c "from cropsight_masks import build_polygon; build_polygon('Kenya', 'maize', output_path='ke.geojson')"
```

The `cropmask build` call auto-routes to the right source (WorldCereal for Kenya), applies the locked recipe (density ≥10%, 5 km buffer), and writes both the polygon and its `.manifest.json` sidecar.

---

## Support matrix

What's tested and shipped with pre-built polygons in this repo:

| Country | Crop | Source | Recipe | Validation MAPE | Tested |
|---|---|---|---|---|---|
| Kenya | maize | WorldCereal | d10/5km | LOO 10.22% | ✅ |
| Tanzania | maize | WorldCereal | d20/2km tight | LOO 24.2% (excl. 2003) | ✅ |
| South Africa | maize | WorldCereal | d20/2km res10 | LOO 18.36% | ✅ |
| United States (KS) | HRW wheat | CDL | per-pixel d10/5km | n/a | ✅ |
| Italy (Sicilia) | wine grapes | CORINE 221 | vector-clip | LT@H 5.8% | ✅ |
| Bulgaria | wheat | CORINE 211 | vector-clip | per session | ✅ |
| Romania | wheat | CORINE 211 | vector-clip | per session | ✅ |
| Italy (5 N regions) | soy | EUCROPMAP 233 | d05 loose (sparse) | LOO best ~12.5% | ✅ |
| Italy (5 N regions) | maize | EUCROPMAP 216 | d30 tight (dense) | LOO mean 15.2% | ✅ |
| Italy (9 S regions) | durum wheat | EUCROPMAP 212 | d20 tight / d05 sparse | LOO mean 9.0% | ✅ |
| Kenya | pineapple | OpenStreetMap | osm_estate_boundary | ⚠️ stress-test (n/a) | ✅ polygon only |

⚠️ **Kenya pineapple** is a polygon-only entry: the Del Monte estate boundary is real and reusable, but the crop is out of the model's envelope (perennial + irrigated + single-operator → no epoch budget beat a trailing-3yr baseline). See `data/polygons/INVENTORY.md` and MBI II.10.

For new (country, crop) pairs not in the matrix above, the package picks defaults via the auto-routing rule (see Coverage Matrix appendix below). Treat the first run as best-effort and verify with `cropmask verify <output.geojson>`.

---

## Where to read next

- **[docs/DATA_SOURCES.md](docs/DATA_SOURCES.md)** — full source catalog (URLs, license, resolution, access)
- **[docs/DECISION_TREE.md](docs/DECISION_TREE.md)** — which source for which (country, crop)?
- **[docs/GOTCHAS.md](docs/GOTCHAS.md)** — known cross-source operational gotchas
- **[docs/EXTENDING.md](docs/EXTENDING.md)** — adding a new source, region, or crop

---

## Migration from per-session scripts

The 16 polygon-extraction scripts under `crop-yield-validation/<session>/scripts/` in the parent workspace **are the immutable audit trail** of how specific session polygons were built. **Do not modify them.**

This package is the canonical implementation **for new work going forward**. When future sessions need a polygon:

```python
from cropsight_masks import build_polygon
poly, manifest = build_polygon("<country>", "<crop>", output_path="<path>.geojson")
```

No more script copy-paste. No more parameter drift between sessions.

---

## Coverage matrix (appendix)

Generalized reference for "which source gives me crop X in country Y?"

### Sources at a glance

| Source | Geographic coverage | Resolution | Update cadence | What you get |
|---|---|---|---|---|
| **ESA WorldCereal v100 (2021)** | Global (106 AEZ tiles) | 10 m | One-off (v200 in pipeline) | Per-pixel crop masks |
| **USDA CDL** | US only (CONUS from 2008; HI from 2023) | 30 m → 10 m (2024+) | Annual | Per-pixel crop masks, 85 classes |
| **CORINE Land Cover 2018** | EEA-39 (EU27 + EFTA + W. Balkans + Turkey) | 100 m / vector (≥25 ha MMU) | 6-yearly | Land-cover polygons, 44 classes |
| **EUCROPMAP 2018 (JRC)** | EU27 + UK | 10 m raster (single EU COG, EPSG:3035) | one-off (2018; 2022 exists) | Per-CROP classes incl. soya 233 / durum 212 / maize 216 / common wheat 211 — streamed via `/vsicurl/`, no download. Density-threshold by crop density: dense→tight, sparse→loose (MBI II.11) |
| **FAO GAUL 2015** | Global (L0/L1/L2 universal) | Vector | Static | Admin boundaries (no crop info) |

### Crops × sources

| Crop | WorldCereal v100 | CDL (US) | CORINE (EU) |
|---|---|---|---|
| Maize / corn | ✅ dedicated class | ✅ class 1 | ⚠️ class 211 (generic arable) |
| Wheat (any) | ✅ "winter cereals" (bundles wheat+barley+rye) | ✅ HRW=24, HRS=23, durum=22 | ⚠️ class 211 |
| Spring cereals | ✅ dedicated class | ✅ per-crop codes | ⚠️ class 211 |
| Vineyards / wine | ❌ | ✅ class 69 | ✅ **class 221** |
| Olive groves | ❌ | n/a | ✅ **class 223** |
| Rice | ⚠️ within temp. crops | ✅ class 3 | ✅ **class 213** |
| Soybeans | ❌ (v200 will add) | ✅ class 5 | ⚠️ class 211 |
| Sunflower | ❌ (v200 will add) | ✅ class 6 | ⚠️ class 211 |
| Cotton | ❌ | ✅ class 2 | ⚠️ class 211 |
| Active cropland (any) | ✅ "active cropland" | ✅ union of crop classes | ✅ union of 211–243 |

Legend: ✅ = dedicated class. ⚠️ = recoverable from a generic class (loses crop specificity). ❌ = source can't help.

### Region × source decision rule

```
If country is United States                        → CDL
If country in EEA-39 AND crop in {vineyards, olives, rice}  → CORINE
If country in EEA-39 AND crop in {maize, wheat, cereals}    → WorldCereal (CORINE 211 too generic)
Otherwise                                          → WorldCereal
Fallback (per-pixel unavailable)                   → GAUL admin boundary recipe
```

This is what `api.py`'s auto-router implements. See `docs/DECISION_TREE.md` for the full reasoning.

### Forward-looking

**ESA WorldCereal v200** (in production for 2023/2024 data, expected 2024–2025) will add **sunflower, rapeseed, millet, sorghum, barley, rye, soybean** as dedicated classes. When it ships, the package upgrades by updating constants in `sources/worldcereal.py` — no API change for callers.

---

## Methodology firewall

This package is **upstream** of the yield-prediction model. It produces polygons. The model consumes them. The firewall:

> **Do not modify Roye's model code.** (Lesson 8 in `crop-yield-validation/MODEL_BEHAVIOR_INSIGHTS.md`.) Polygon construction lives here; model training and inference live in `weather-yield-model-leadtime/`. The two evolve independently.
