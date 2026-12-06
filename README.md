# Atlanta Affordable Housing — Group 19

Emory AI Data Lab project examining Housing Need and environmental conditions alongside an existing SiteLine LIHTC scoring system to identify areas in Atlanta that may warrant priority review for affordable housing.

## Current scope

The final analysis uses **all City of Atlanta source environmental grid cells**. Existing SiteLine and environmental screens determine eligible cells; the original ARC-referenced Housing Need score ranks the tracts containing them. No new cross-factor weights are added.

| Component | Purpose |
|---|---|
| [Housing Need](housing_need/README.md) | CHAS 2018-2022 and ACS 2020-2024 indicators and an exploratory score; 1,248 ARC census tracts |
| [Environmental conditions](environmental_factors/README.md) | Source SiteLine score and flood, hazardous-site, canopy and surface-heat screening on 54,528 Atlanta grid cells |
| [Final integration](integration/README.md) | Grid-to-tract spatial matching, current priority ranking, map and separate comparison chart |

The SiteLine score and Housing Need score measure different things. Neither is an official funding award prediction or site approval. The source environmental grid viewer remains available, while the final combined product is a static map rather than a new interactive website.

## Current results and figures

- **[Map only: PNG](integration/outputs/integrated_priority_map.png)** / [PDF](integration/outputs/integrated_priority_map.pdf)
- **[Separate ranking chart: PNG](integration/outputs/priority_ranking_chart.png)** / [PDF](integration/outputs/priority_ranking_chart.pdf)
- [Ranked tract table](integration/outputs/priority_areas.csv)
- [Current methods, counts, legend and limitations](integration/README.md)
- [Validation report](integration/outputs/validation_report.json)

Of 54,528 source grid cells, 12,379 pass the SiteLine/environmental screens. Of those, 12,259 have valid Housing Need scores, spanning 165 ranked tracts. Missing values remain unranked. Current top tracts are Census Tract 120, Census Tract 78.08 and Census Tract 80, all in Fulton County.

Coverage is the City of Atlanta source grid footprint, not the full ARC region or an independently verified city boundary. Housing Need retains its original ARC reference distribution. A passing grid cell is not a confirmed available or buildable site.

## Run

With Python 3.10+:

```sh
python -m pip install -r integration/requirements.txt
python integration/analysis/build_integrated_map.py
python -m unittest discover -s integration/analysis -p 'test_*.py'
```

The static figures rebuild offline from repository inputs. All code comments and artifact text are in English.

To rebuild Housing Need separately, follow `housing_need/README.md` and run `python housing_need/analysis/run_housing_need.py` from the repository root. Its original data and score formula are unchanged by the current scope update.

To view the existing environmental grid:

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

Open http://127.0.0.1:8000/environmental_factors/. External basemap tiles require internet access; the static final map does not use those tiles.

## Project files

```text
housing_need/            # Source data, Housing Need pipeline and outputs
environmental_factors/   # Current environmental grid viewer and documentation
integration/             # Current grid integration, tests and final figures
```

The environmental component is maintained by its authors and also includes a candidate-parcel view and tables. Those parcel inputs are not used by the final integration; the final project map remains grid-based and excludes the retired reuse filters.

Historical material from the retired project scope is clearly separated under `environmental_factors/archive/reuse_scope/` and `integration/archive/reuse_v1/`. It is not part of the current analysis. Original source artifacts are retained for audit rather than being silently overwritten or presented as current results.

## Collaboration

Pull before working, use a branch for component updates, and open a pull request for review. Do not commit environments, caches, credentials or local editor settings. Preserve source credits, survey periods and research limitations when sharing figures.

## Latest environmental input update

The integration now uses the environmental grid uploaded in commit `0816652`. Dense-canopy flags now start at 50% coverage rather than 65%. The top three tract ranks are unchanged, but qualifying cells and tract coverage decrease. See [the update comparison](integration/ENVIRONMENTAL_UPDATE.md). No files in `environmental_factors/` were edited for this integration refresh.
