# Atlanta sustainable housing screening

An interactive map that screens the City of Atlanta for places where affordable (LIHTC) housing looks viable and environmentally sensible.
It scores a 0.05-mile grid for LIHTC viability alongside flood, hazardous-site, tree-canopy and heat risk, and finds vacant or underused parcels
of 0.25 acre or more with owner, zoning and parcel-level environmental data.

**Open the map:** [https://emory-aidatalab-group19.github.io/atlanta-affordable-housing/environmental_factors/](url)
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
Built November 12, 2026. Add a contact line here for questions and corrections.

<!-- Edit this file freely: make_site.py never overwrites an existing README.md -->
