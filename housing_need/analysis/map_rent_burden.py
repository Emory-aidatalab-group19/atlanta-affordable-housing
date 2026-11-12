"""Export aligned Housing Need polygon layers and metadata, without building a UI."""
import json
import geopandas as gpd
import pandas as pd
from shapely import wkt

from housing_common import (
    ROOT, DATA, OUTPUT, FINAL_CSV, CHAS_PERIOD, ACS_PERIOD, require, write_json, sha256,
)
from build_housing_score import SCORE_VERSION


YEAR_NOTICE = (
    "Housing Need combines HUD CHAS 2018-2022 with ACS 2020-2024 five-year estimates. "
    "These are different, overlapping survey periods, not a single-year snapshot "
    "or a measure of change over time."
)


def layer_metadata(arc):
    """Describe display fields, source periods, legends, and tooltip values."""
    return {
        "housing_need_score": {
            "label": "Housing Need Score", "field": "housing_need_score",
            "unit": "score", "min": 0, "max": 100,
            "source": "Project research score (not an official HUD or QAP score)",
            "period": "CHAS 2018-2022 + ACS 2020-2024", "higher_means": "higher housing need",
            "formula": "0.5 * low_income_renters_percentile + 0.5 * rent_burden_30_percentile",
            "availability_field": "housing_need_data_available",
            "status_field": "housing_need_score_status",
        },
        "low_income_renters": {
            "label": "Low-Income Renter Households", "field": "low_income_renters",
            "unit": "households", "min": 0, "max": int(arc["low_income_renters"].max()),
            "source": "HUD CHAS Table 8", "period": CHAS_PERIOD,
            "formula": "T8_est69 + T8_est82 + T8_est95",
            "population": "Renter households with income <=80% HAMFI",
            "higher_means": "more low-income renter households; sensitive to tract size",
        },
        "severe_housing_need": {
            "label": "Severe Housing Problems among Low-Income Renters",
            "field": "severe_housing_rate", "unit": "proportion", "min": 0, "max": 1,
            "source": "HUD CHAS Tables 2 and 8", "period": CHAS_PERIOD,
            "numerator": "T2_est77 + T2_est84 + T2_est91",
            "denominator": "T8_est69 + T8_est82 + T8_est95",
            "definition": "At least one of: incomplete kitchen, incomplete plumbing, more than 1 person per room, or housing cost burden >50%",
            "population": "Renter households with income <=80% HAMFI",
            "higher_means": "higher housing need",
            "availability_field": "severe_housing_data_available", "status_field": "chas_data_status",
            "tooltip_fields": ["severe_housing_units", "low_income_renters"],
        },
        "rent_burden_30": {
            "label": "Rent Burden 30%+", "field": "rent_burden_30_rate",
            "unit": "proportion", "min": 0, "max": 1,
            "source": "ACS 2024 5-Year, B25070", "period": ACS_PERIOD,
            "numerator": "B25070_007E + B25070_008E + B25070_009E + B25070_010E",
            "denominator": "B25070_001E - B25070_011E",
            "population": "Units paying cash rent with computable rent-to-income ratios; all incomes",
            "higher_means": "higher housing need", "availability_field": "rent_burden_data_available",
            "status_field": "acs_data_status",
            "tooltip_fields": ["rent_burden_30_count", "rent_burden_denominator", "rent_burden_not_computed"],
        },
        "rent_burden_50": {
            "label": "Severe Rent Burden 50%+", "field": "rent_burden_50_rate",
            "unit": "proportion", "min": 0, "max": 1,
            "source": "ACS 2024 5-Year, B25070", "period": ACS_PERIOD,
            "numerator": "B25070_010E", "denominator": "B25070_001E - B25070_011E",
            "population": "Units paying cash rent with computable rent-to-income ratios; all incomes",
            "higher_means": "higher housing need", "availability_field": "rent_burden_data_available",
            "status_field": "acs_data_status",
            "tooltip_fields": ["rent_burden_50_count", "rent_burden_denominator"],
        },
    }


def export_housing_need(housing, output_dir=OUTPUT):
    """Write polygons with shared tract keys and CRS for later map overlays."""
    arc = housing.loc[housing["in_arc"]].copy().sort_values("geoid")
    geometry = arc.pop("geometry_wkt").map(wkt.loads)
    gdf = gpd.GeoDataFrame(arc, geometry=geometry, crs="EPSG:4326")
    require(gdf.geometry.notna().all() and (~gdf.geometry.is_empty).all(), "Missing map geometry")
    require(gdf.geometry.is_valid.all(), "Invalid map geometry; inspect before export")
    require(gdf.geom_type.isin(["Polygon", "MultiPolygon"]).all(), "Expected tract polygons")
    bounds = gdf.total_bounds
    require(-180 <= bounds[0] <= bounds[2] <= 180 and -90 <= bounds[1] <= bounds[3] <= 90,
            "Geometry coordinates are not valid longitude/latitude")
    output_dir.mkdir(parents=True, exist_ok=True)
    # Standard JSON null represents missing data. A real zero remains numeric zero.
    features = json.loads(gdf.to_json(na="null", drop_id=True))
    for feature in features["features"]:
        feature["id"] = feature["properties"]["geoid"]
    write_json(output_dir / "housing_need.geojson", features, compact=True)
    gdf.drop(columns="geometry").to_csv(output_dir / "housing_need.csv", index=False)

    # These boundaries are display outlines derived from tract geometry, not new
    # county-level CHAS/ACS estimates and not parcel or zoning boundaries.
    counties = gdf[["county_fips", "county", "geometry"]].dissolve(by=["county_fips", "county"]).reset_index()
    write_json(output_dir / "county_boundaries.geojson", json.loads(counties.to_json(drop_id=True)), compact=True)
    write_json(output_dir / "layers.json", layer_metadata(arc))
    contract = {
        "schema_version": 1, "score_version": SCORE_VERSION,
        "region": "ARC 11-county area", "tract_count": len(gdf), "join_key": "geoid",
        "geoid_format": "11-digit string, including leading zeros", "crs": "EPSG:4326",
        "coordinate_order": "longitude, latitude", "bounds": [float(x) for x in bounds],
        "sources": {
            "chas": {"period": CHAS_PERIOD, "url": "https://www.huduser.gov/portal/datasets/cp.html"},
            "acs": {"period": ACS_PERIOD, "table": "B25070", "url": "https://www.census.gov/programs-surveys/acs/news/data-releases/2024/release.html"},
            "geometry": {"source": "Original SiteLine tracts.csv; 2020 tract definitions, TIGER 2024 geometry according to the source pack", "simplified": True},
        },
        "required_visible_notice": YEAR_NOTICE,
        "default_layer": "housing_need_score", "layer_metadata_file": "layers.json",
        "polygon_file": "housing_need.geojson", "county_outline_file": "county_boundaries.geojson",
        "default_palette": ["#ffffcc", "#fd8d3c", "#800026"],
        "missing_style": {"color": "#bdbdbd", "label": "No data", "value": None},
        "display_rules": [
            "Multiply proportion values by 100 for percent labels; do not rescale stored values.",
            "Keep score legends at 0-100; score percentiles are not household percentages.",
            "Read layer periods from metadata and show the year notice on the future map.",
            "Show original counts and denominators in tooltips; do not display missing as zero.",
        ],
        "future_environment_overlay": {
            "status": "not implemented; Housing Need preparation only",
            "required_join_key": "geoid", "required_crs": "EPSG:4326",
            "required_score_scale": [0, 100],
            "required_environment_direction": "Higher means greater environmental suitability (lower harm)",
            "proposed_formula": "w * housing_need_score + (1 - w) * environmental_suitability_score",
            "housing_weight_range": [0, 1],
            "endpoint_rules": "w=1 uses Housing Need only; w=0 uses environmental suitability only",
            "missing_rule": "When 0<w<1 both scores must exist; return null rather than renormalizing",
            "separation": "Changing layer opacity changes visibility; changing weights changes a composite score",
            "approval_note": "Environmental definitions and final cross-factor combination require team agreement",
        },
        "limitations": [
            "This is an exploratory relative score, not an official HUD, QAP, or site feasibility score.",
            "Household counts measure volume and favor more populous tracts; they are not population counts.",
            "The CHAS and ACS populations differ; this is not a count of low-income rent-burdened households.",
            "Survey estimates have sampling error. Raw published MOEs remain in source files; ACS B25070_*M are retained in outputs.",
            "CHAS cells are independently rounded; derived sums and cross-table comparisons are approximate.",
            "Tract-level need does not establish parcel availability, zoning, or construction suitability.",
        ],
    }
    write_json(output_dir / "map_contract.json", contract)
    # Fingerprints identify the actual files used without claiming a download date.
    source_paths = [
        DATA / "tracts.csv", DATA / "chas_2018_2022" / "Table2.csv",
        DATA / "chas_2018_2022" / "Table8.csv",
        DATA / "chas_2018_2022" / "CHAS-data-dictionary-18-22.xlsx",
        *sorted((DATA / "acs_rent_burden_2024").glob("*")),
    ]
    source_manifest = {
        "versions_checked_on": "2026-10-26",
        "pipeline_files": [
            {"path": str(p.relative_to(ROOT)), "sha256": sha256(p)}
            for p in [*sorted((ROOT / "analysis").glob("*.py")), ROOT / "requirements.txt"]
        ],
        "files": [
            {"path": str(p.relative_to(ROOT)), "bytes": p.stat().st_size, "sha256": sha256(p)}
            for p in source_paths if p.is_file()
        ],
    }
    write_json(output_dir / "source_manifest.json", source_manifest)
    return gdf


if __name__ == "__main__":
    export_housing_need(pd.read_csv(FINAL_CSV, dtype={"geoid": str, "county_fips": str}))
    print("Exported Housing Need polygons and metadata. No website or PNG maps generated.")
