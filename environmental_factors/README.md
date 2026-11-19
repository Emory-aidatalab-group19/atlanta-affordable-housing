# Atlanta sustainable housing screening

An interactive map that screens the City of Atlanta for places where affordable (LIHTC) housing looks viable and environmentally sensible.
It scores a 0.05-mile grid for LIHTC viability alongside flood, hazardous-site, tree-canopy and heat risk, and finds vacant or underused parcels
of 0.25 acre or more with owner, zoning and parcel-level environmental data.

**Map file:** [`index.html`](index.html).

To view it locally, run the following command from the repository root:

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

Then open http://127.0.0.1:8000/environmental_factors/ in a browser. Basemap tiles require an internet connection.

If GitHub Pages is configured to serve the repository root, the component URL would be https://emory-aidatalab-group19.github.io/atlanta-affordable-housing/environmental_factors/. This directory reorganization does not enable or change Pages hosting.
Click **Methodology, sources and limitations** in the map's side panel for how everything is calculated.

## This is a screening tool, not a site approval
It does not check title, deed restrictions, utilities, soils, site conditions, market demand or entitlements. Parcels in the DeKalb County part of the
city have no public building data, so their status comes from OpenStreetMap and is a lead to verify. Zoning has been checked against the ordinance
for some districts only. Confirm everything with the Office of Zoning and Development, the county assessor, and a site visit.

## Files
- `index.html (the map)`
- `parcel_shortlist.csv`
- `parcel_review_list.csv`
- `parcel_public_land.csv`

## Data sources and credits
SiteLine LIHTC score; FEMA National Flood Hazard Layer; Georgia EPD Hazardous Site Inventory; tree canopy 2023 (Georgia Tech Center for GIS with the
City of Atlanta); Landsat 8 and 9 surface temperature; City of Atlanta tax parcels and lots-with-zoning layers; DeKalb County GIS; building outlines
(c) OpenStreetMap contributors (ODbL); basemaps from Esri and OpenStreetMap. Full list and notes are on the map's methodology page.

## Status
Built November 12, 2026. Contact samuel.ding@emory.edu for questions and corrections.

<!-- Edit this file freely: make_site.py never overwrites an existing README.md -->

## Component organization and integration status

This directory preserves the teammate-uploaded HTML map and three parcel CSV exports. The HTML includes its map datasets inline; the CSV files remain companion tables. The HTML and CSV contents were not changed during directory organization.

The current upload contains display/export artifacts, not the Python generation scripts mentioned inside the map (such as `make_site.py`, `build_parcels.py`, or `build_map.py`). Those scripts and their raw inputs would need to be supplied separately to reproduce the environmental/parcel preparation.

The map's SiteLine LIHTC viability score is distinct from the research Housing Need score in [`../housing_need/`](../housing_need/). The components are not yet combined. This map covers the City of Atlanta at grid/parcel level; Housing Need covers the ARC 11-county region at census-tract level. Spatial coverage and units must be reconciled before integration. Vacant/underused parcel screening does not by itself verify that a building is abandoned or reusable.
