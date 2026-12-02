# Integrated affordable housing priority map

This component brings the existing SiteLine/environmental/parcel screening together with Housing Need in one **static map**. It preserves the environmental team's 421-parcel shortlist and ranks those sites by the Housing Need score of their main census tract. It does not average away environmental exclusions or introduce new cross-factor weights.

## Map and results

- **[Final map (PNG)](outputs/integrated_priority_map.png)** — 2400 x 3150 pixels, 300 dpi; designed for 8 x 10.5 inch placement.
- [Final map (PDF)](outputs/integrated_priority_map.pdf) — scalable tract/parcel geometry and text; exclusion cells rasterized for file size.
- [Final map (SVG)](outputs/integrated_priority_map.svg).
- [Ranked screened sites](outputs/ranked_screened_sites.csv) and [their polygons](outputs/ranked_screened_sites.geojson).
- [Priority tract areas](outputs/priority_areas.csv).
- [All 7,401 candidates with joins and status](outputs/integrated_parcels.csv) and [their polygons](outputs/integrated_parcels.geojson).
- [Joined grid table](outputs/integrated_grid.csv), [validation report](outputs/validation_report.json), [fingerprints](outputs/manifest.json).

Read the map as **higher Housing Need among sites already passing the existing screening**. Darker blue is higher tract Housing Need; gold shows source-shortlisted sites; red shows the source grid's environmental exclusions as context. Gray means Housing Need is unavailable. Points make small parcels visible and do not represent parcel area. Numbered labels identify the top three tract areas that contain screened sites.

The static final map is separate from the teammate's existing HTML viewer. No new website or interactive weighting control was created.

## Approved priority rule

1. Retain the exact county + parcel-ID membership of `environmental_factors/parcel_shortlist.csv`. This carries forward SiteLine viability, environmental mitigation/exclusion screening, preliminary zoning, size, vacant/underused status, and the team's availability/review filters. Public ownership is not a new requirement or numerical bonus.
2. Decode candidate polygons from the embedded `PD` JSON in `environmental_factors/index.html`, using the source map's delta coordinates and even-odd polygon filling. No JavaScript is executed.
3. Intersect each parcel with the Housing Need tract polygons in **EPSG:5070**, an equal-area projection. Assign the tract with the greatest overlap area. In an exact area tie, use ascending GEOID for deterministic assignment. Record the overlap share and retain the source tract ID for audit.
4. Join the approved, existing `housing_need_score`. Do not recompute its percentiles in Atlanta, treat parcel counts as renter counts, or distribute tract household counts to individual parcels.
5. Rank source-shortlisted sites by descending Housing Need score. Equal scores share competition rank (`1, 1, 3`); alphabetical parcel order is only an export ordering. A separate area table ranks distinct tracts and reports their screened-site counts. Missing scores are unranked, not zero-filled.

Housing Need itself remains the approved equal-weight combination of ARC percentile ranks of low-income renter count and ACS 30%+ burden. CHAS severe housing problems and ACS 50%+ burden remain auxiliary indicators. No cross-factor weighted composite was approved or added.

## Geographic scope and source periods

The final map covers the **City of Atlanta environmental grid footprint**, not the entire ARC 11-county region. Housing Need scores retain their original ARC reference distribution. Rectangles reconstructed from the grid spacing provide the display mask; a one-metre precision grid removes tiny exported-coordinate seams. This mask is not an official municipal boundary. Grid coverage can extend around the city edge; it is not a new city boundary determination.

- Housing: HUD CHAS **2018-2022**, Tables 2/8; ACS **2020-2024**, B25070, from the existing validated Housing Need output.
- SiteLine score: original score already supplied in the teammate's map; not an official award prediction.
- Environmental/parcel artifact: teammate's November 2026 map; FEMA NFHL, Georgia EPD HSI (2026), canopy (2023), Landsat summer surface temperature (2022-2026), City of Atlanta parcel/zoning data, and OpenStreetMap building outlines. See the source map and its methodology document for vintage-specific limitations.

The red overlay is **grid-level** exclusion context. Shortlist eligibility comes from the source **parcel-level** screening; grid and parcel classifications can differ. No optional additional floodplain cutoff is activated. The four source environmental dimensions are retained through the existing screening, even though they are not all separately colored on the static map.

## Validated build results

The build recovered 54,528 source grid cells and all 7,401 candidate parcels. All 421 shortlisted sites have valid Housing Need scores and span 94 assigned tracts. None of the ranked sites has a source environmental exclusion, low/missing SiteLine tier, or mitigation flag.

Parcel and tract boundaries are simplified display geometries, so assignments near boundaries remain approximate rather than cadastral determinations. The original tract key is preserved for review.

Maximum-area assignment differs from the source tract ID for 153 candidates, including 5 shortlist sites. Every shortlisted parcel overlaps its selected tract by more than half its area. Four non-shortlisted candidates have a largest-tract share below one half; their shares remain explicit in the audit table. Three non-shortlisted candidates have undefined Housing Need scores; they remain unranked.

The top three tract areas in this input vintage are:

| Area rank | Tract GEOID | Housing Need score | Screened sites | Neighborhood of those sites |
|---|---|---:|---:|---|
| 1 | 13121007808 | 92.33 | 3 | Adamsville |
| 2 | 13121008000 | 90.58 | 1 | Cascade Heights |
| 3 | 13121007705 | 89.84 | 4 | Greenbriar |

These are **tract rankings**, not rankings of entire neighborhoods. Neighborhood names come from the source parcels. The priority map does not establish that a site is available, physically vacant, developable, or the best choice under every planning objective. Do not describe candidate parcels as verified abandoned buildings. The source DeKalb-side OSM status, inferred ownership and partial zoning checks still require review. No significance testing or uncertainty propagation was added; scores should be read as exploratory estimates.

## Rebuild

From the repository root, with Python 3.10+ and the Housing Need poster dependencies installed:

```sh
python -m pip install -r integration/requirements.txt
python integration/analysis/build_integrated_map.py
python -m unittest discover -s integration/analysis -p 'test_*.py'
```

Inputs resolve from the script's repository location, not the current shell directory. `--repo` and `--output-dir` support a temporary verification build. No network calls, external basemap tiles, credentials, new raw datasets, or environment-generation scripts are needed. Original component data are read-only. The script verifies their hashes at the end of the build.

## Main field definitions

| Field | Meaning |
|---|---|
| `county`, `parcel_id` | Composite source parcel key |
| `source_tract_geoid` | Original map's tract assignment, retained for comparison |
| `housing_tract_geoid` | Largest-area-overlap tract used for Housing Need |
| `tract_overlap_share` | Fraction of decoded parcel area in the assigned tract |
| `source_tract_differs` | Spatial assignment differs from source key |
| `on_source_shortlist` | Exact membership in the teammate's screened list |
| `priority_eligible` | Source-shortlisted and valid Housing Need score |
| `priority_rank` | Descending, tied competition rank among eligible sites |
| `source_tier` | 0 Prime; 1 Viable; 2 environmental exclusion; 3 low SiteLine score; 4 missing SiteLine score |
| `environmental_flag_bits` | Source bitmask: 1 flood; 2 hazard; 4 dense canopy; 8 heat |
| `environmental_risk` | Source 0-100 risk; higher means greater risk, not greater suitability |
| `housing_need_score` | Existing ARC-referenced exploratory 0-100 score |
| `acres` | Source parcel acreage; not measured from simplified display polygons |
| `area_priority_rank` | Rank across distinct eligible-site tracts, in the area table |

Private owner names are not exported by this integration. Keep the source map's credits when reusing the figures.
