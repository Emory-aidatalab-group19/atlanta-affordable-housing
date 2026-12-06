# Housing Need and Environmental Screening

The current project combines **Housing Need, environmental conditions and the existing SiteLine score**. It uses the full City of Atlanta environmental grid. The earlier site-reuse scope and its outputs are retired in `archive/reuse_v1/` and are not inputs to this analysis.

## Current figures

- **[Map only (PNG)](outputs/integrated_priority_map.png)**, [PDF](outputs/integrated_priority_map.pdf), [SVG](outputs/integrated_priority_map.svg): 8 x 10.5 inches, 300 dpi PNG, all text at least 18 pt at that width.
- **[Separate ranking chart (PNG)](outputs/priority_ranking_chart.png)**, [PDF](outputs/priority_ranking_chart.pdf), [SVG](outputs/priority_ranking_chart.svg): 8 x 5.7 inches.
- [All grid records](outputs/integrated_grid.csv), [eligible grid records](outputs/screened_grid.csv), [eligible cell polygons](outputs/screened_grid.geojson).
- [Ranked tract table](outputs/priority_areas.csv), [ranked tract polygons](outputs/priority_areas.geojson).
- [Validation report](outputs/validation_report.json) and [source/output fingerprints](outputs/manifest.json).

The map and chart are separate so that the poster does not need to place process explanations and ranking bars inside the map image.

## Read the map

| Symbol | Meaning |
|---|---|
| Blue | Original Housing Need score of the census tract; darker means higher relative need |
| Yellow dots | Environmental grid cells passing both the existing SiteLine and environmental screens, with an available Housing Need score |
| Red | Source grid cells assigned an environmental exclusion |
| Gray | Housing Need cannot be computed; no zero filling |
| Circled 1-3 | Ranks of the three highest-Housing-Need tracts with at least one eligible grid centre |
| N and 5 km scale | Orientation and distance, not scoring inputs |

Yellow dots represent **0.05-mile source grid cells**, not parcels, homes, vacant lots, available development land, or households. Their display size is uniform. More dots do not increase the Housing Need score. A blue area without yellow dots can have housing need while failing a screen; blue shading alone does not indicate eligibility. Red shows hard environmental exclusions; other environmental flags can also prevent a yellow dot without being colored red.

The ranked areas are census tracts, not entire named neighborhoods. The map labels use tract names and GEOIDs so they do not inherit labels from the retired candidate-parcel list.

## Approved rule and unchanged data

1. Begin with **all 54,528 cells** in the source City of Atlanta environmental grid, decoded from the `D` JSON in `environmental_factors/index.html`. No source JavaScript is evaluated.
2. Retain cells whose source SiteLine score is at least **29**, the source city lower-quartile cutoff; whose source category is Prime/Viable; whose environmental flag bitmask is zero; and whose environmental risk is below the source exclusion cutoff of **60**. These use the existing environmental research rules, not new official standards. The four flags represent flood, hazardous-site proximity, dense canopy and high surface heat. The current source flags dense canopy at 50% or more coverage; the prior input used 65%.
3. Check each grid centre against the original tract polygons. An exact centre-on-boundary tie prefers the existing source tract key if it is one of the valid spatial matches; otherwise use ascending GEOID, never the higher Housing Need score. The three boundary ties resolve to the existing keys; no source key changes were needed.
4. Attach the existing ARC-referenced `housing_need_score`. It remains 50% low-income renter-count percentile plus 50% ACS 30%+ rent-burden-rate percentile. Its reference population is the original ARC tract distribution, not the grid-cell distribution or a new Atlanta-only normalization.
5. Rank distinct tracts with at least one qualifying grid centre and a valid Housing Need score, in descending score order. Ties share competition rank. Assign a tract's rank only to eligible cells, not every cell in that tract.

No new combined weighted score is introduced. Environmental and SiteLine conditions are gates; Housing Need is the ranking criterion after those gates. Land use, vacant/underused status, ownership, parcel size, zoning and the retired candidate lists do not determine the current ranking. At least one passing cell is sufficient to enter a tract; there is no new minimum development-area rule.

## Current counts

| Stage | Count |
|---|---:|
| All source grid cells | 54,528 |
| Passing SiteLine and environmental screens | 12,379 |
| Passing screens and having a valid Housing Need score | 12,259 |
| Distinct ranked tracts | 165 |
| Source environmental exclusion cells | 1,426 |
| Cells with undefined Housing Need | 339 |
| Passing screens but missing Housing Need, left unranked | 120 |
| Unmatched grid-centre spatial joins | 0 |

| Rank | Tract GEOID | Tract name | Housing Need | Eligible cells |
|---|---|---|---:|---:|
| 1 | 13121012000 | Census Tract 120 | 97.33 | 43 |
| 2 | 13121007808 | Census Tract 78.08 | 92.33 | 36 |
| 3 | 13121008000 | Census Tract 80 | 90.58 | 20 |

The previous 421-site/94-tract result and its neighborhood ranking do not describe this current scope. In particular, the former third-ranked tract is no longer third after removing the old restriction.

## Geography, periods and limits

- Final coverage is the City of Atlanta source grid footprint, **not all 11 ARC counties** and not a newly verified municipal boundary. One-metre precision removes sub-metre seams from exported grid coordinates for the display mask.
- Housing Need: HUD CHAS **2018-2022**, Tables 2/8; Census ACS **2020-2024**, B25070. Different, overlapping survey periods are shown together; this is not a single-year snapshot.
- Environmental input: the team's November 2026 artifact. FEMA NFHL; Georgia EPD HSI (2026); tree canopy (2023); Landsat 8/9 summer surface temperature (2022-2026); SiteLine LIHTC score. The same source grid values and thresholds are preserved.
- A tract score describes the whole tract, including any portion outside the city grid. It is not a cell-level estimate of renter hardship. Tract geometry is simplified; grid-centre boundary matches are not cadastral determinations.
- Environment is grid-scale screening, not a site assessment. Heat is land-surface temperature, not air temperature; dense canopy is treated as a tree-preservation consideration. Environmental inventories are incomplete.
- The result prioritizes **areas for further investigation**, not available land or approved construction sites. Zoning, ownership, land availability and buildability are outside the current analysis. No significance tests or uncertainty propagation were added; small score differences should not be described as statistically significant.

## Rebuild and verify

From the repository root:

```sh
python -m pip install -r integration/requirements.txt
python integration/analysis/build_integrated_map.py
python -m unittest discover -s integration/analysis -p 'test_*.py'
```

The optional `--repo` and `--output-dir` arguments support temporary verification builds. Paths default to the repository containing the script, not the shell working directory. No network requests, extra datasets or external map tiles are needed to rebuild the static figures. Original CHAS/ACS inputs and Housing Need outputs are not edited.

Tests cover environmental gating despite high housing need, missing data, tied ranks, independence from the number of cells, unqualified cells in qualified tracts, and grid-centre boundary ties. Source and output hashes are recorded in the manifest. The source grid payload hash also establishes that removing the retired HTML view did not change grid values.

## Poster handoff

The inserted English narrative and shared poster link are recorded in [poster_review.txt](poster_review.txt). Supporting insertion images and export scripts are under [poster_assets](poster_assets/). The environmental team section is reserved for its authors.

## Latest source refresh

Uses environmental upload `0816652` without modifying its files. Candidate-parcel functionality reintroduced in that component is not an input to this grid-only workflow. The [update comparison](ENVIRONMENTAL_UPDATE.md) records what changed and why the point layer differs from the previous poster. Yellow marker styling preserves the approved 8 x 10.5-inch layout.
