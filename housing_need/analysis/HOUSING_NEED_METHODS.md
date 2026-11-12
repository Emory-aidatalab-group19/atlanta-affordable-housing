# Housing Need methods

## Scope and question

Group 19's filled Check In #1 asks where affordable housing is most needed in Atlanta metro and where it could cause the least environmental harm. Housing Need includes rent burden and low-income renter households. The original SiteLine pack's CHAS fields covered seven Other-Metro counties. This pipeline calculates the same new Housing Need indicators for every ARC county, including Cobb, DeKalb, Fulton, and Gwinnett. It does not change official QAP rules or extend their eligibility flags to those four counties.

The 11-county study area is Cherokee, Clayton, Cobb, DeKalb, Douglas, Fayette, Forsyth, Fulton, Gwinnett, Henry, and Rockdale. GEOID is an 11-character tract identifier, not a number. County coverage here means tract estimates within each county, not newly downloaded county-level CHAS estimates.

## Source years

Versions checked October 26, 2026:

- [HUD CHAS 2018-2022](https://www.huduser.gov/portal/datasets/cp.html), released December 23, 2025.
- [ACS 2020-2024 five-year estimates](https://www.census.gov/programs-surveys/acs/news/data-releases/2024/release.html), released January 29, 2026, Table B25070.

The original question reversed these periods. CHAS uses 2018-2022; ACS uses 2020-2024. They are five-year estimates with different, overlapping periods, not observations from one year. The workflow uses the requested vintages, displays them explicitly, and makes no time-trend claim.

Geography comes from the unchanged original `tracts.csv`. The local SiteLine source pack describes 2020 tract definitions, simplified TIGER 2024 polygons, and WGS84 coordinates. Exact one-to-one GEOID matches were verified for both surveys. A GEOID match alone is not independent proof of every historical boundary; the geometry provenance is explicitly attributed to the source pack rather than presented as a newly verified boundary release.

## Step 1: CHAS (`build_chas.py`)

The build reads the [official 2018-2022 dictionary](https://www.huduser.gov/portal/datasets/cp/CHAS-data-dictionary-18-22.xlsx) saved with the source tables. Automated checks confirm tenure, subtotal type, all-race coverage, and income group definitions before calculations.

| Income relative to HAMFI | All low-income renter households, Table 8 | With at least one severe housing problem, Table 2 |
|---|---|---|
| <=30% | `T8_est69` | `T2_est77` |
| >30% and <=50% | `T8_est82` | `T2_est84` |
| >50% and <=80% | `T8_est95` | `T2_est91` |

HAMFI means HUD Area Median Family Income. These are household counts, not people.

```
low_income_renters = T8_est69 + T8_est82 + T8_est95
severe_housing_units = T2_est77 + T2_est84 + T2_est91
severe_housing_rate = severe_housing_units / low_income_renters
```

The three income bands do not overlap. A household counts once if it has any severe problem: incomplete kitchen, incomplete plumbing, more than one person per room, or housing costs greater than 50% of income. The crowding definition follows this dictionary exactly. Do not substitute another housing table's crowding threshold.

The old numerator (`T2_est128 + T2_est136 + T2_est144`) selected race-specific details from the category with no severe housing problems, across inconsistent income groups. It was not a severe-problem numerator. The old Table 8 denominator was already valid.

The denominator includes all low-income renter households, including those whose cost burden cannot be computed, because CHAS also measures physical problems and crowding. This differs intentionally from the ACS rent-burden denominator. When the denominator is zero, the rate is missing. All three required source cells must exist before a sum is calculated.

[HUD rounds CHAS cells independently](https://www.huduser.gov/portal/datasets/cp/CHAS/data_doc_chas.html). The same-table alternative denominator would be `T2_est77 + 84 + 91 + 113 + 120 + 127`. The code reports the difference between that sum and Table 8's total in `chas_denominator_rounding_difference`. It keeps the confirmed published income subtotals from Table 8, does not silently switch denominators, and rejects out-of-range ratios instead of clipping them. Derived totals are approximate.

Original source Table 2 and Table 8, including their published MOE columns, remain available. No confidence interval is claimed for the derived CHAS ratio.

## Step 2: ACS (`build_acs_rent_burden.py`)

B25070 covers renter-occupied units paying cash rent. It includes all income levels and does not identify the same <=80% HAMFI population as CHAS. Column definitions are retained in the supplied metadata CSV.

```
rent_burden_30_count = B25070_007E + B25070_008E + B25070_009E + B25070_010E
rent_burden_50_count = B25070_010E
rent_burden_denominator = B25070_001E - B25070_011E
rent_burden_30_rate = rent_burden_30_count / rent_burden_denominator
rent_burden_50_rate = rent_burden_50_count / rent_burden_denominator
```

The four numerator categories are 30-34.9%, 35-39.9%, 40-49.9%, and 50% or more. The denominator excludes `Not computed`. The 50%+ group is a subset of 30%+ and is not added to it again.

Checks verify nonnegative estimates, all categories summing to the total when complete, unique tract keys, positive denominators before division, valid ratios, and the subset relationship. Unreadable estimates become missing, never zero. Negative numeric special codes in estimates stop the build. Negative/undefined MOE codes become missing. Source MOEs `B25070_001M` through `_011M` are retained in the outputs. They are 90% MOEs for the original count categories, not MOEs for the derived percentage, composite score, or rank. No derived confidence intervals or significance claims are made.

## Step 3: approved research score (`build_housing_score.py`)

The user approved this definition in the project conversation:

```
housing_need_score = 0.5 * low_income_renters_percentile
                   + 0.5 * rent_burden_30_percentile
```

Each component is ranked across its nonmissing ARC observations. For `n > 1`:

```
percentile = 100 * (average_tied_rank - 1) / (n - 1)
```

For example, counts `[10, 10, 30]` have ranks `[1.5, 1.5, 3]`, so percentiles are `[25, 25, 100]`. All equal values have percentile 50. A single valid observation also receives 50; no valid observations means missing. Tracts outside ARC never enter the reference set and receive no score.

The low-income household reference set has 1,248 observations; the ACS burden reference set has 1,236. Each uses its own available observations, then the combined score requires both components. The 12 tracts without a computable ACS ratio have no composite score. Do not replace a missing component with zero or increase the other component's weight. A genuine zero household count or zero burden rate remains a valid measurement.

Higher scores indicate greater relative need, on a 0-100 scale. The two 50% weights are policy/research choices, not parameters estimated from the surveys. Counts represent volume and favor more populous tracts. Rates measure intensity. Percentiles make their units comparable but discard absolute distances between values. The score is relative to this fixed ARC reference dataset and must be rebuilt if the study region changes.

CHAS severe housing problems and ACS 50%+ are auxiliary layers. They are not extra weighted terms, which would repeatedly emphasize overlapping burden measures. This score is not a HUD/QAP score, a forecast, a causal claim, a construction recommendation, or a count of low-income rent-burdened households. A high score does not establish that a difference from another tract is statistically meaningful.

## Step 4: export and validation

`run_housing_need.py` orchestrates the build without intermediate CSVs. The final all-Georgia CSV includes geographic fields and current Housing Need indicators only. It excludes the base's legacy CHAS/QAP and environmental fields while leaving the original base file untouched.

The map export contains 1,248 ARC polygons in EPSG:4326 with longitude/latitude coordinates, string GEOIDs, matching attributes, and explicit JSON `null` values for missing data. Zero is preserved as zero. County outlines are dissolved display geometry, not parcel boundaries.

`check_tracts.py` independently recalculates raw counts and formulas, checks all county matches, verifies tied ranks, round-trips CSV and strict JSON, checks polygon validity, compares every exported property, and verifies county/tract coverage. A one-square-metre tolerance permits floating-point slivers in the union comparison. Files are staged and validated before replacing the current deliverables.

The county summary uses ratios of summed counts, not unweighted averages of tract percentages. Its labels explicitly identify approximate tract aggregates. It must not be described as directly published county estimates. Survey error, CHAS rounding, simplified geometry, different survey populations, and the ecological limitations of tract measures remain relevant.

Read `quality_report.json` for current coverage and rounding results. `source_manifest.json` fingerprints the actual local inputs. The build does not fabricate download timestamps or statistical confidence intervals.
