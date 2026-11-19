# Atlanta Affordable Housing Need Analysis and Scoring

This folder contains the Housing Need preparation for Group 19's Atlanta affordable-housing project. It extends the original SiteLine tract data to all 11 ARC counties. It does not implement the website, Environmental Factor, parcel screening, or zoning analysis.

## Run the complete pipeline

From this `housing_need` directory, use Python 3.10+ and install the required packages:

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python analysis/run_housing_need.py
```

On Windows, activate with `.venv\Scripts\activate` instead. From the repository root, enter this component first with `cd housing_need`.

From another working directory, pass the script's full path. Input and output paths are resolved relative to the project, not the current shell directory.

Tested locally with Python 3.12, pandas 2.2.2, NumPy 1.26.4, Shapely 2.1.2, and GeoPandas 1.1.4.

For another computer, Python 3.10+ and `requirements.txt` describe the required packages. No internet access is needed to rebuild from the files in this folder.

The command verifies the CHAS dictionary, computes CHAS and ACS indicators, calculates the approved Housing Need score, stages the files, and independently validates them before replacing the current deliverables. It never reads an older combined output as an input.

Validate saved results without rebuilding:

```sh
python analysis/check_tracts.py
python -m unittest discover -s analysis -p 'test_*.py'
```

The existing `build_chas.py` and `build_acs_rent_burden.py` can also run separately for diagnostic output. They no longer create intermediate CSVs. `map_rent_burden.py` exports the saved current dataset as map layers, not PNG pictures.

## Current data and score

- HUD CHAS: **2018-2022**, Tables 2 and 8.
- Census ACS: **2020-2024**, 2024 five-year Table B25070.
- Geography: the original SiteLine `tracts.csv`. Its source pack documents 2020 tract definitions and simplified TIGER 2024 geometry, WGS84 longitude/latitude.
- Coverage: 2,796 Georgia tracts in the combined data, 1,248 tracts in the 11-county map region.
- Score: 50% of the percentile rank of low-income renter household count, plus 50% of the percentile rank of ACS 30%+ rent burden. The user approved this research design in the current project conversation.
- Auxiliary map layers: low-income renter household count, CHAS severe housing problem rate, ACS 30%+ burden, and ACS 50%+ burden.

This is an exploratory project score, not an official HUD/QAP score or a count of low-income rent-burdened households. Higher scores mean greater relative Housing Need. Different survey periods must be shown together on the future map. Full methods and caveats are in `analysis/HOUSING_NEED_METHODS.md`.

## Files to use

| Path | Purpose |
|---|---|
| `data/tracts.csv` | Untouched original source base; its legacy CHAS/QAP fields are not the current Housing Need results |
| `data/chas_2018_2022/` | Required source Tables 2/8 and the official vintage-specific dictionary |
| `data/acs_rent_burden_2024/` | Current ACS source, column metadata, and notes |
| `data/tracts_with_housing_need.csv` | **Only current combined dataset**, all Georgia tracts, including WKT geometry |
| `outputs/housing_need/housing_need.geojson` | ARC polygons and values, ready for a later interactive map |
| `outputs/housing_need/housing_need.csv` | The same ARC properties without geometry, for analysis |
| `outputs/housing_need/county_boundaries.geojson` | 11 display outlines dissolved from the tract polygons |
| `outputs/housing_need/layers.json` | Field definitions, units, periods, and display ranges for five layers |
| `outputs/housing_need/map_contract.json` | CRS, key format, visible year notice, missing-data rules, and future overlay contract |
| `outputs/housing_need/county_summary.csv` | County coverage and explicitly labelled aggregates of tract counts |
| `outputs/housing_need/quality_report.json` | Current validation results and valid-score counts |
| `outputs/housing_need/source_manifest.json` | Source file paths, sizes, and SHA-256 fingerprints |
| `analysis/DATA_DICTIONARY.md` | Output field definitions |
| `analysis/MAP_INTEGRATION.md` | Handoff for future interactive map development |

## Repository scope

This component contains the Housing Need code, required source data, current map outputs, and methods documentation. Presentations, local editor settings, local Python environments, caches, and historical cleanup records are intentionally excluded. The original desktop working folder is separate and unchanged by this upload.

## Poster maps and charts

Print-ready Housing Need figures are in [`outputs/housing_need/poster/`](outputs/housing_need/poster/). Each figure is provided as a 300-dpi PNG and a vector PDF with embedded fonts. The directory README includes copy-ready captions, definitions, and the exact aggregated counts.

To regenerate with the existing Housing Need outputs:

```sh
python -m pip install -r requirements_poster.txt
python analysis/build_poster_figures.py
```

The optional figure script validates input consistency and creates the score map, the county rent-burden chart, and the regional indicator summary. It does not change the original data pipeline, score definition, or source estimates. County and regional percentages use ratios of summed tract counts, not mean tract rates. The `--output-dir` option allows temporary review exports.
