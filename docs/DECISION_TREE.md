# Decision tree — which source for (country, crop)?

The `build_polygon` API auto-routes based on the rules below. This page
explains *why*, so future maintainers can extend it confidently.

## The rule

```
1. Country == United States?                       -> CDL
2. Country in EEA-39 AND crop in
   {vineyards, olives, rice}?                      -> CORINE (dedicated class)
3. Country in EEA-39 AND crop in
   {maize, wheat, cereals, soy, ...}?              -> WorldCereal
                                                       (CORINE 211 is too generic)
4. Anywhere else (Africa, Asia, S. America)?       -> WorldCereal
4b. Single-operator specialty crop with NO
    per-pixel mask (pineapple, tropical fruit)?    -> OSM estate boundary (manual)
5. No per-pixel source for this (country, crop)?   -> GAUL admin-boundary fallback
```

## Why each branch

### Branch 1 — US → CDL

CDL is the gold standard for US: 30 m (10 m from 2024), annually refreshed,
~85 dedicated classes including specific wheat subtypes (HRW=24, HRS=23,
durum=22). Beats WorldCereal in resolution, frequency, and granularity within
the US.

### Branch 2 — EEA + permanent crop → CORINE

For permanent crops in Europe (vineyards class 221, olive groves class 223,
rice fields class 213), CORINE is the cleanest source because:
- WorldCereal has no dedicated class for vineyards or olives.
- The 25 ha minimum mapping unit is fine for permanent-crop validation, where
  smallholders are the exception.
- CORINE is the **canonical EU agricultural reference** — Paolo's network
  consumes it; using it keeps us aligned with EU partners.

### Branch 3 — EEA + cereals → WorldCereal

For cereals/maize in Europe, CORINE class 211 ("non-irrigated arable land")
groups ALL temporary crops together, so a polygon built from 211 picks up
sunflower, rapeseed, sugar beet, etc., not just the crop you want. We've used
211 successfully for BG/RO wheat *because the model only sees aggregate
weather*, but for crop-specific analysis WorldCereal's "winter cereals"
class is more honest about what's in the polygon.

### Branch 4 — Rest of world → WorldCereal

For Africa, Asia, South America: no equivalent of CDL or CORINE exists at
continental scale. WorldCereal is the only global per-pixel source with
crop-specific (rather than land-cover) classes. The 10 m native resolution
matters in regions with fragmented smallholder agriculture.

### Branch 4b — single-operator specialty crop → OSM estate boundary

Some crops have **no per-pixel mask anywhere** — WorldCereal is cereals-only,
CORINE is EU-only, CDL is US-only. Pineapple and most tropical fruit fall here.
When ~90% of a country's output comes from **one operator**, an admin boundary
is hopelessly diluted and the right polygon is the **operator's real estate
boundary from OpenStreetMap** (see [DATA_SOURCES.md](DATA_SOURCES.md) §5).
Fetch a known way via the OSM API (`/way/{id}/full.json`) or discover by
`operator`/`name` tag via Overpass. Currently a manual recipe (no `sources/osm`
module yet) — see `examples/kenya_pineapple.py`. Worked example: Kenya pineapple
/ Del Monte (4,396 ha). ⚠️ Note such crops are often *out of the model's
envelope* (perennial/irrigated) — build the polygon, but expect a stress-test,
not a deployable region (MBI II.10).

### Branch 5 — Fallback → GAUL admin boundary

When no per-pixel data is available (new crop classes pre-v200, or regions
where WorldCereal's confidence is low), fall back to the GAUL admin recipe:
take L1 or L2 admin units known to be cropping regions and use those as the
polygon. Less precise but always available.

## Examples by country

| Country | Maize | Wheat | Vineyards | Olives | Rice |
|---|---|---|---|---|---|
| United States | CDL (1) | CDL (24/23/22) | CDL (69) | n/a | CDL (3) |
| Kenya / Tanzania / SA | WC | WC | n/a | n/a | WC |
| Italy | WC | WC (cereals) | **CORINE (221)** | **CORINE (223)** | **CORINE (213)** |
| Bulgaria / Romania | WC | CORINE (211)\* | (rare) | n/a | n/a |
| France / Spain | WC | WC (cereals) | CORINE (221) | CORINE (223) | CORINE (213) |
| Brazil / Argentina | WC | WC | (none yet) | n/a | WC |
| India | WC | WC | (none yet) | n/a | WC |

\* Romania/Bulgaria wheat used CORINE 211 historically; for new sessions, prefer
WorldCereal "winter cereals" for cleaner crop specificity.

## When to override the auto-router

`build_polygon` accepts `source="..."` explicitly. Common overrides:

- **Comparing recipes.** When evaluating "what does the polygon look like with
  CORINE 211 vs WorldCereal cereals?" — pass `source` explicitly.
- **Sensitivity tests.** When testing the admin-boundary fallback in a region
  that has per-pixel data — pass `source="gaul"`.
- **Source unavailable.** When a Zenodo or NASS download isn't possible from
  the current network — pass `source="gaul"` for a quick but coarse polygon.

## Adding a new (country, crop) row

When you add a new validated pair:

1. Build the polygon following the locked recipe.
2. Append a `DEFAULTS[(country, crop)] = {...}` entry to `src/cropsight_masks/api.py`.
3. Add an example to `examples/<country>_<crop>.py`.
4. Ship the polygon under `data/polygons/<country>_<crop>_v1.geojson` with a
   manifest.
5. Update [INVENTORY.md](../data/polygons/INVENTORY.md) and the README support matrix.
6. Note any surprises in [GOTCHAS.md](GOTCHAS.md).
