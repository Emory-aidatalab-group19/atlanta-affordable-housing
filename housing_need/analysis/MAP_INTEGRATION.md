# Handoff for the future interactive map

## What is ready

`outputs/housing_need/housing_need.geojson` provides one feature for each of the 1,248 ARC tracts. Each feature has a stable string `id` equal to `properties.geoid`, valid Polygon/MultiPolygon geometry, and Housing Need values. All layers share the same boundaries, EPSG:4326 coordinates, and tract keys.

The map should read `layers.json` for field names, legends, population definitions, and source periods. The default Housing Need field is `housing_need_score` (0-100, higher need is darker). It should be possible to inspect the count and auxiliary rate fields separately without recomputing or overwriting the score.

These are polygon data layers for an interactive choropleth, not screenshot images. No website, UI layout, map library, external tiles, or hosting decision is implemented here.

## Required visible year notice

Use the exact English notice stored in `map_contract.json`:

> Housing Need combines HUD CHAS 2018-2022 with ACS 2020-2024 five-year estimates. These are different, overlapping survey periods, not a single-year snapshot or a measure of change over time.

Also show the active layer's period in its legend or information panel. A tooltip should show tract/county, raw value, relevant numerator/denominator, and source period. Format stored 0-1 rates as percentages, but show 0-100 scores as scores, not household percentages.

## Missing data

Gray is reserved for missing data. JSON `null` is missing, while numeric zero remains a valid value. The status and availability fields distinguish undefined ratios from missing source estimates. There are no unmatched tracts in this validated vintage.

Do not infer data availability from truthiness: zero evaluates as false in many languages but is valid. Use an explicit null check. The 81 undefined CHAS severe rates do not imply 81 missing composite scores; the chosen composite uses the count plus ACS burden, so it has 12 missing scores.

## Current static integration

The current final map is implemented in `../../integration/`. It uses all City of Atlanta environmental grid cells, spatially validates their tract keys, applies the existing SiteLine and environmental screens, and ranks distinct eligible tracts by the unchanged ARC Housing Need score. See the integration README for current counts and missing-data treatment.

The source city SiteLine cutoff is 29. Source environmental exclusions and all four environmental flags remain screening gates. At least one eligible grid centre is required for a tract to enter the ranking. A cell that fails screening does not become eligible merely because its tract has a high Housing Need score.

No cross-factor weighted score, slider or new interactive map is implemented. The final map and separate ranking chart are static exports. Point symbols represent grid cells, not households or confirmed buildable sites. Housing Need retains its original ARC percentile reference distribution and its two source periods.

## Existing SiteLine scoring system

The source pack points to https://kmcalist682336.github.io/sitelineLIHTC/ and its separate location/QAP scorer. Housing Need is an additional research layer joined by tract, not a replacement official score. This preparation does not alter SiteLine's scoring rules or grant the four added CHAS counties new QAP eligibility. Parcel/buildability screening and environmental review remain separate work.
