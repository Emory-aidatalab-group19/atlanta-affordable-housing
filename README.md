# Atlanta Affordable Housing — Group 19

Emory AI Data Lab project exploring where affordable housing is most needed in Atlanta metro, how environmental conditions affect potential locations, and whether vacant or underused sites could offer reuse opportunities.

## Repository structure

```text
atlanta-affordable-housing/
├── README.md
├── housing_need/
│   ├── README.md
│   ├── analysis/
│   ├── data/
│   ├── outputs/
│   └── requirements.txt
├── integration/
│   ├── README.md
│   ├── analysis/
│   └── outputs/
└── environmental_factors/
    ├── README.md
    ├── index.html
    ├── parcel_shortlist.csv
    ├── parcel_review_list.csv
    └── parcel_public_land.csv
```

Each component retains its own methods, files, and instructions. This top-level README is the shared project overview.

## Components

| Component | Scope and contents | Entry point |
|---|---|---|
| Housing Need | CHAS 2018–2022 and ACS 2020–2024 processing; low-income renter household counts, rent burden, auxiliary severe housing indicators, and an exploratory score. Census-tract coverage across the ARC 11-county region. | [Housing Need README](housing_need/README.md) |
| Environmental factors and parcel screening | Teammate-provided HTML map of SiteLine LIHTC viability, flood/hazard/canopy/heat risk, and vacant/underused parcel screening within the City of Atlanta, with companion CSV exports. | [Environmental component README](environmental_factors/README.md) |

The Housing Need score and the map's SiteLine LIHTC score are different measures. They must not be substituted for one another. The uploaded environmental component currently contains the map and CSV exports; its source-generation scripts are not included.

## View the existing environmental and parcel map

From the repository root:

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

Open http://127.0.0.1:8000/environmental_factors/ in a browser. The map uses external basemap tiles, so internet access is needed for those tiles. Clicking the HTML file on GitHub displays its source rather than hosting the map. No GitHub Pages deployment is configured by this reorganization.

## Rebuild Housing Need

Follow [housing_need/README.md](housing_need/README.md) to create a Python environment and install dependencies. With that environment active, run:

```sh
cd housing_need
python analysis/run_housing_need.py
```

The generated map polygons are in [housing_need/outputs/housing_need/](housing_need/outputs/housing_need/). Map field definitions, survey-period notices, and proposed integration rules are documented in [MAP_INTEGRATION.md](housing_need/analysis/MAP_INTEGRATION.md).

## Housing Need poster figures

[Poster-ready maps, charts, and captions](housing_need/outputs/housing_need/poster/) include the ARC tract score map, county rent-burden comparison, and regional headline indicators. PNGs are exported at 300 dpi; PDFs preserve vector geometry and text. Reproduction instructions are in the [Housing Need README](housing_need/README.md#poster-maps-and-charts).

## Integrated priority map

The [integration component](integration/README.md) now produces a static map that overlays Housing Need with the existing environmental/parcel screening. It preserves the teammate's 421 screened sites and ranks them by their largest-overlap tract's Housing Need score. All 421 have valid scores, across 94 assigned tracts. No new cross-factor weights are introduced.

- [Poster map (PNG)](integration/outputs/integrated_priority_map.png)
- [Poster map (PDF)](integration/outputs/integrated_priority_map.pdf)
- [Ranked screened sites](integration/outputs/ranked_screened_sites.csv)
- [Priority tract areas](integration/outputs/priority_areas.csv)
- [Method, validation and limitations](integration/README.md)

The common map uses the City of Atlanta environmental grid footprint; Housing Need retains its ARC reference distribution. Source tract keys are audited against parcel/tract overlap. Source component data and the teammate's existing HTML viewer remain unchanged. This is exploratory prioritization within an existing shortlist, not verified site availability, an official LIHTC score, or development approval. No combined interactive website is implemented.

## Collaboration

Keep each component's documentation and code in its own directory. Pull the latest changes before working, use a branch for component updates, and open a pull request for review. Do not commit virtual environments, caches, private credentials, or local editor settings. Preserve source credits and limitations when adding map layers or datasets.
