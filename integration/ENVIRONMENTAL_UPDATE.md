# Environmental input refresh

## Scope and provenance

The teammate upload `0816652` changed only five files under `environmental_factors/`: its README, HTML and three candidate-parcel CSVs. It did not edit the root README, Housing Need or integration files. This refresh consumes that upload without modifying any environmental component files. The original Housing Need source/output files and score definition remain unchanged.

## Grid differences

Both inputs contain the same 54,528 grid centres. The only changed grid JSON fields are `bits`, `cat`, `canHigh` and `canMod`. SiteLine scores, environmental risk values, coordinates, tract keys, and flood/hazard/canopy/heat measurements are identical. The dense-canopy cutoff changes from 65 to 50 percent. The former moderate-canopy advisory threshold is disabled in the new configuration (`canMod=101`). Consequently, 8,694 flag bitmasks and 2,109 category labels change. These are source-defined screening choices, not new thresholds invented by the integration.

The integration still requires zero environmental flags, source Prime/Viable category, SiteLine >=29 and source risk <60. It uses source flags directly; it does not independently recompute or alter source risk scores.

## Before and after

| Measure | Previous grid | Latest grid |
|---|---:|---:|
| All grid cells | 54,528 | 54,528 |
| Passing SiteLine/environment screens | 18,034 | 12,379 |
| Passing with valid Housing Need | 17,914 | 12,259 |
| Distinct ranked tracts | 166 | 165 |
| Eligible cells in rank 1, tract 120 | 49 | 43 |
| Eligible cells in rank 2, tract 78.08 | 55 | 36 |
| Eligible cells in rank 3, tract 80 | 47 | 20 |

Exactly 5,655 previously qualifying grid cells no longer qualify; none are newly added. The top three tract scores remain 97.33, 92.33 and 90.58 in the same order. The blue Housing Need layer, source environmental exclusion layer and missing-Housing-Need layer remain unchanged. The qualifying yellow point layer changes, including within the top three tracts; numbered marker positions can shift because they follow qualifying-cell geometry.

## Active analysis and figure handoff

The environmental upload also restores candidate-parcel, ownership, zoning and vacant/underused functionality. Those files remain the environmental authors' responsibility. Their presence does not reintroduce site reuse into the final grid-only analysis.

The rebuilt PNG/PDF/SVG map is in `outputs/integrated_priority_map.*`; the separate ranking chart is also refreshed. The map uses the approved bright-yellow markers with thin dark outlines, at the unchanged 8 x 10.5-inch size (300 dpi PNG; labels at least 18 pt at that size). Supporting data, validation and SHA-256 fingerprints are rebuilt together. The shared poster is not changed by this update.
