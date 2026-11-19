# Housing Need poster figures

These figures use the existing validated Housing Need outputs. They do not change the research score or source estimates. All figures use the ARC 11-county study area, not just the City of Atlanta.

## Files and use

| Figure | PNG for slide/poster insertion | Vector PDF for print and design tools |
|---|---|---|
| Main tract score map | [housing_need_score_map.png](housing_need_score_map.png) | [housing_need_score_map.pdf](housing_need_score_map.pdf) |
| County rent-burden chart | [county_rent_burden.png](county_rent_burden.png) | [county_rent_burden.pdf](county_rent_burden.pdf) |
| Regional headline indicators | [regional_housing_indicators.png](regional_housing_indicators.png) | [regional_housing_indicators.pdf](regional_housing_indicators.pdf) |

All PNGs are 300 dpi with white backgrounds. PDFs preserve vector geometry and embedded TrueType fonts. Use the map as the largest figure, the county chart as supporting evidence, and the indicator strip where space allows. Preserve the legends, survey periods, and population labels. Do not stretch figures out of proportion or treat missing values as zero.

The map is 10.5 x 11.5 inches, the county chart 10.5 x 8.8 inches, and the indicator strip 12 x 5 inches at their native export size. Vector PDFs can be scaled without rasterizing boundaries or text.

## Copy-ready captions

**Figure 1. Housing Need across Atlanta metro.** Census-tract scores in the 11-county ARC region combine the percentile rank of low-income renter household counts and ACS 30%+ rent-burden rates with equal weights. Scores were available for 1,236 of 1,248 tracts. Gray indicates 12 tracts without a computable ACS ratio. Higher scores indicate greater relative need, not development feasibility. Sources: HUD CHAS 2018-2022, ACS 2020-2024 B25070, and the original SiteLine tract geometry.

**Figure 2. Rent burden by county.** Bar totals represent renters spending at least 30% of household income on gross rent. The dark-blue segment represents those spending 50% or more; it is part of, not additional to, the 30%+ total. County percentages are ratios of summed tract counts, excluding cases where rent burden could not be computed. Source: ACS 2020-2024 B25070. These are descriptive tract aggregates, not directly published county estimates or statistically tested rankings.

**Figure 3. Regional housing indicators.** Across the ARC 11-county region, 55.0% of renters with computable ratios spent at least 30% of income on gross rent and 28.4% spent at least 50% (ACS 2020-2024). Separately, 43.6% of low-income renter households had at least one severe housing problem (CHAS 2018-2022). These indicators describe different populations and survey periods and must not be added together.

## Exact calculations behind the headline values

| Indicator | Numerator | Denominator | Displayed percentage |
|---|---:|---:|---:|
| ACS rent burden 30%+ | 357,502 | 649,723 | 55.0% |
| ACS rent burden 50%+ | 184,733 | 649,723 | 28.4% |
| CHAS severe housing problems | 173,267 | 397,478 | 43.6% |

The ACS denominator is 680,939 total units in B25070 minus 31,216 cases where burden was not computed. CHAS defines low income as <=80% HAMFI (HUD Area Median Family Income). CHAS cells are independently rounded, so derived totals and ratios are approximate. Survey estimates contain sampling error; no confidence intervals or significance claims are attached to these figures.

## Reproduction and audit files

From `housing_need/`, with a Python environment active:

```sh
python -m pip install -r requirements_poster.txt
python analysis/build_poster_figures.py
```

Use `--output-dir /path/to/review` for a temporary destination. Run `analysis/run_housing_need.py` first only if rebuilding the underlying datasets is necessary.

- [county_rent_burden_data.csv](county_rent_burden_data.csv): the counts and percentages plotted in Figure 2, sorted by total 30%+ burden.
- [regional_housing_indicators_data.csv](regional_housing_indicators_data.csv): the exact numerators, denominators, periods, and populations used in Figure 3.
- [figure_manifest.json](figure_manifest.json): source and script fingerprints, export settings, output fingerprints, and interpretation notes.

The existing interactive-map GeoJSON, data pipeline, and environmental component are unchanged. The poster map does not claim Housing Need has already been integrated into the environmental website.
