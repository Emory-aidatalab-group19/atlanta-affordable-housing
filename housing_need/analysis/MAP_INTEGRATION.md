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

## Environmental Factor handoff

The team will supply and approve environmental indicators separately. It must use the same tract keys, region, and geometry. A future environmental score must have an explicitly documented direction. To express 'high need and lower environmental harm', define higher environmental suitability as better before combining it with Housing Need.

The proposed later weighting contract is:

```
combined_priority = w * housing_need_score + (1 - w) * environmental_suitability_score
```

Both scores would need a compatible 0-100 scale. At `w=1`, use only Housing Need; at `w=0`, use only environmental suitability. For an interior weight, require both values; do not silently fill or reweight missing data. Environmental metrics, scaling, and this final cross-factor formula still require the team's agreement. No environmental scores or placeholder zero values are added in this project.

Layer opacity and score weighting are different controls. Two translucent layers can visually overlap without calculating a priority score. A weight slider changes the composite values and the map colors. The future website can expose either or both once its design is agreed.

## Existing SiteLine scoring system

The source pack points to https://kmcalist682336.github.io/sitelineLIHTC/ and its separate location/QAP scorer. Housing Need is an additional research layer joined by tract, not a replacement official score. This preparation does not alter SiteLine's scoring rules or grant the four added CHAS counties new QAP eligibility. Parcel/buildability screening and environmental review remain separate work.
