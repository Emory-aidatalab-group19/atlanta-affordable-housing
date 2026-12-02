# Atlanta environmental and SiteLine grid

This active component covers **environmental conditions and the existing SiteLine LIHTC score** across 54,528 source 0.05-mile grid cells in the City of Atlanta. It provides the environmental input to the [combined Housing Need map](../integration/README.md).

## View the existing grid

From the repository root:

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

Open http://127.0.0.1:8000/environmental_factors/. External basemap tiles require internet access. The current HTML contains only the grid viewer and its original grid JSON; the previous second view and its data are archived separately. The grid values, categories, thresholds and scoring weights are unchanged.

## Environmental factors

The source map evaluates flood hazard, proximity to hazardous sites, summer land-surface heat, and tree canopy/tree-preservation considerations. Its environmental risk score uses source weights of 35, 30, 20 and 15 respectively. The source map's flags and exclusions are research choices, not official development or funding standards. SiteLine is not an official LIHTC award prediction.

The active HTML viewer is the original environmental component. The current **combined static map** and separate ranking chart are in `integration/outputs/`. The final integration uses the fixed screen documented there; changing a viewer filter does not silently change the published static results.

## Sources and credits

SiteLine LIHTC score; FEMA National Flood Hazard Layer (Fulton and DeKalb); Georgia EPD Hazardous Site Inventory (2026); 2023 tree canopy (Georgia Tech Center for GIS with the City of Atlanta); Landsat 8/9 Collection 2 Level-2 surface temperature, June-August median 2022-2026 (USGS/NASA, processed in Google Earth Engine); Esri and OpenStreetMap basemaps. Preserve these credits when sharing maps. The HTML's methodology panel retains grid thresholds and source notes.

## Limits

Grid coverage is a screening study footprint, not a confirmed site boundary. FEMA and hazardous-site inventories are incomplete. Canopy data are from 2023, and satellite heat is surface temperature rather than air temperature. The analysis does not establish land availability, zoning compliance, or development feasibility. Grid environmental values do not describe every condition at a particular location.

## Historical source material

`archive/reuse_scope/` contains the teammate's original HTML, candidate tables, original README and earlier methodology document. Those artifacts preserve the former project scope for audit; they are not current inputs or results. The underlying environmental grid is preserved exactly in the active viewer. The original environment-generation scripts were not included in the supplied ZIP.

Source map built November 12, 2026. Original environmental component contact: samuel.ding@emory.edu.
