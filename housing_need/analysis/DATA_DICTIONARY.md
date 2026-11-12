# Housing Need output fields

All fields below are in `data/tracts_with_housing_need.csv`. ARC-only `outputs/housing_need/housing_need.csv` and GeoJSON properties contain the same fields except `geometry_wkt`. GeoJSON supplies a `geometry` object instead. Numeric blank CSV cells and JSON `null` mean missing. A zero is an observed estimate, not a missing value. Rates are proportions (0-1); percentiles and scores are 0-100.

## Geography

| Field | Type / meaning |
|---|---|
| `geoid` | 11-character Georgia tract identifier, the join key and GeoJSON feature ID |
| `county_fips` | Three-character county FIPS code; preserve leading zeros |
| `county` | County name from the original tract base |
| `in_arc` | Boolean membership in the project's 11-county study area |
| `pool` | Original DCA pool label, retained only as context; not used by the score |
| `tract_name` | Original tract label |
| `land_area_sqmi` | Original land area in square miles |
| `water_area_sqmi` | Original water area in square miles |
| `internal_lat` | Original internal representative point latitude |
| `internal_lon` | Original internal representative point longitude |
| `geometry_wkt` | Original simplified polygon WKT in longitude/latitude order, EPSG:4326 |

## CHAS 2018-2022

| Field | Meaning |
|---|---|
| `low_income_renters` | Renter households with income <=80% HAMFI, `T8_est69 + 82 + 95`; both a count indicator and the severe-rate denominator |
| `severe_housing_units` | Low-income renter households with at least one severe housing problem, `T2_est77 + 84 + 91` |
| `chas_period` | `2018-2022` |
| `severe_housing_rate` | Severe households / low-income renter households; null for zero denominator |
| `chas_denominator_rounding_difference` | Table 8 low-income total minus the sum of Table 2's severe and other categories for the same income groups; an audit of independently rounded cells |
| `chas_record_matched` | Boolean source record matched to the base tract |
| `severe_housing_data_available` | Boolean severe rate is nonmissing |
| `chas_data_status` | `available`, `zero_denominator`, or `missing_estimate`; unmatched records stop the build |

## ACS 2020-2024

| Field | Meaning |
|---|---|
| `acs_period` | `2020-2024` |
| `acs_renter_total` | B25070 total, units paying cash rent, `B25070_001E` |
| `rent_burden_not_computed` | `B25070_011E`; excluded from the rate denominator |
| `rent_burden_denominator` | Total minus not computed |
| `rent_burden_30_count` | `B25070_007E + 008E + 009E + 010E` |
| `rent_burden_30_rate` | 30%+ count / computable denominator |
| `rent_burden_50_count` | `B25070_010E`; a subset of 30%+ count |
| `rent_burden_50_rate` | 50%+ count / computable denominator |
| `rent_burden_data_available` | Boolean both ACS rates are nonmissing |
| `acs_data_status` | `available`, `zero_denominator`, or `missing_estimate`; unmatched records stop the build |
| `acs_record_matched` | Boolean source record matched to the base tract |

The following are **published 90% margins of error for counts**, in housing units. They do not apply directly to the derived rate, percentile, score, or difference between tracts.

| Field | Count category whose MOE this describes |
|---|---|
| `B25070_001M` | Total |
| `B25070_002M` | Less than 10% of income |
| `B25070_003M` | 10-14.9% |
| `B25070_004M` | 15-19.9% |
| `B25070_005M` | 20-24.9% |
| `B25070_006M` | 25-29.9% |
| `B25070_007M` | 30-34.9% |
| `B25070_008M` | 35-39.9% |
| `B25070_009M` | 40-49.9% |
| `B25070_010M` | 50% or more |
| `B25070_011M` | Not computed |

## Approved exploratory score

| Field | Meaning |
|---|---|
| `low_income_renters_percentile` | Average-tied-rank percentile of count, using nonmissing ARC count estimates |
| `rent_burden_30_percentile` | Average-tied-rank percentile of ACS 30%+ rate, using nonmissing ARC rate estimates |
| `housing_need_score` | 50% count percentile + 50% burden percentile; higher means greater relative need |
| `housing_need_data_available` | Boolean combined score exists |
| `housing_need_score_status` | `available`, `missing_component`, or `outside_reference_region` |
| `housing_need_score_version` | `housing_need_v1`; records the approved 50/50 method, populations, and region convention |

Scores are missing outside ARC. A zero low-income count is valid for the count component even though a CHAS ratio with that count as denominator is undefined. A missing ACS rate prevents the composite score; no component weight is silently changed.

## Metadata and summaries

`layers.json` defines five map layers; `map_contract.json` defines shared map conventions and future cross-factor integration. `county_summary.csv` reports matched/valid tract counts and approximate ratios of tract sums. Its aggregates are not directly published county estimates. `quality_report.json` reports validation results and rank reference sizes. `source_manifest.json` identifies the exact raw files via SHA-256.
