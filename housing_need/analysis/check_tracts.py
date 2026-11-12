"""Validate source calculations, regional coverage, scores, and exported map data."""
import json
from pathlib import Path
import numpy as np
import pandas as pd

from housing_common import (
    DATA, FINAL_CSV, OUTPUT, CHAS_PERIOD, ACS_PERIOD, ARC_COUNTIES,
    require, validate_geoids, write_json,
)


RATE_COLUMNS = ["severe_housing_rate", "rent_burden_30_rate", "rent_burden_50_rate"]


def check_dataset(frame):
    """Independently re-read raw inputs so validation does not just mirror outputs."""
    validate_geoids(frame, "Final Housing Need dataset")
    base = pd.read_csv(DATA / "tracts.csv", dtype={"geoid": str, "county_fips": str})
    require(len(frame) == len(base) == 2796, "Unexpected Georgia tract count")
    require(set(frame["geoid"]) == set(base["geoid"]), "Base tract keys changed")
    joined = frame.set_index("geoid").sort_index()
    original = base.set_index("geoid").sort_index()
    for column in ["county_fips", "county", "in_arc", "geometry_wkt"]:
        pd.testing.assert_series_equal(joined[column], original[column], check_names=False)
    require(joined["chas_period"].eq(CHAS_PERIOD).all(), "Incorrect CHAS vintage")
    require(joined["acs_period"].eq(ACS_PERIOD).all(), "Incorrect ACS vintage")
    require(joined["chas_record_matched"].all(), "Missing CHAS record")
    require(joined["acs_record_matched"].all(), "Missing ACS record")
    for column in RATE_COLUMNS:
        require(joined[column].dropna().between(0, 1).all(), f"Invalid {column}")
    numeric = joined.select_dtypes(include="number")
    require(not np.isinf(numeric.to_numpy(dtype=float)).any(), "Infinite output value")
    require(not any(c.startswith(("env_", "xix_")) for c in joined),
            "Legacy/environmental fields leaked into Housing Need output")

    # Recalculate CHAS using the specific raw cells verified against the dictionary.
    raw2 = pd.read_csv(DATA / "chas_2018_2022" / "Table2.csv", encoding="latin1",
                       usecols=["geoid", "T2_est77", "T2_est84", "T2_est91"])
    raw8 = pd.read_csv(DATA / "chas_2018_2022" / "Table8.csv", encoding="latin1",
                       usecols=["geoid", "T8_est69", "T8_est82", "T8_est95"])
    for raw in (raw2, raw8):
        raw["geoid"] = raw["geoid"].str.removeprefix("1400000US")
        raw.set_index("geoid", inplace=True)
    expected_num = raw2.loc[joined.index].sum(axis=1, min_count=3)
    expected_den = raw8.loc[joined.index].sum(axis=1, min_count=3)
    np.testing.assert_allclose(joined["severe_housing_units"], expected_num, equal_nan=True)
    np.testing.assert_allclose(joined["low_income_renters"], expected_den, equal_nan=True)
    np.testing.assert_allclose(joined["severe_housing_rate"],
                               expected_num / expected_den.where(expected_den > 0), equal_nan=True)
    require(joined.loc[joined["low_income_renters"].eq(0), "severe_housing_rate"].isna().all(),
            "CHAS zero denominators must have missing rates")

    raw_acs = pd.read_csv(DATA / "acs_rent_burden_2024" / "ACSDT5Y2024.B25070-Data.csv",
                          skiprows=[1], dtype={"GEO_ID": str})
    raw_acs["geoid"] = raw_acs["GEO_ID"].str.removeprefix("1400000US")
    raw_acs = raw_acs.set_index("geoid").loc[joined.index]
    denominator = raw_acs["B25070_001E"] - raw_acs["B25070_011E"]
    numerator30 = raw_acs[[f"B25070_{i:03d}E" for i in (7, 8, 9, 10)]].sum(axis=1, min_count=4)
    numerator50 = raw_acs["B25070_010E"]
    for column, expected in {
        "rent_burden_denominator": denominator,
        "rent_burden_30_count": numerator30, "rent_burden_50_count": numerator50,
        "rent_burden_30_rate": numerator30 / denominator.where(denominator > 0),
        "rent_burden_50_rate": numerator50 / denominator.where(denominator > 0),
    }.items():
        np.testing.assert_allclose(joined[column], expected, equal_nan=True)
    require(not (joined["rent_burden_50_rate"] > joined["rent_burden_30_rate"]).any(),
            "Severe burden exceeds 30%+ burden")
    require(joined.loc[joined["rent_burden_denominator"].eq(0),
                       ["rent_burden_30_rate", "rent_burden_50_rate"]].isna().all().all(),
            "ACS zero denominators must have missing rates")
    for flag, column in {
        "severe_housing_data_available": "severe_housing_rate",
        "rent_burden_data_available": "rent_burden_30_rate",
        "housing_need_data_available": "housing_need_score",
    }.items():
        require(joined[flag].eq(joined[column].notna()).all(), f"Incorrect availability flag {flag}")

    arc = joined.loc[joined["in_arc"]].copy()
    require(len(arc) == 1248, "Unexpected ARC tract count")
    require(set(arc["county_fips"]) == set(ARC_COUNTIES), "Incorrect ARC county coverage")
    for fips, name in ARC_COUNTIES.items():
        require(arc.loc[arc["county_fips"].eq(fips), "county"].eq(name).all(), "County name mismatch")
    require(joined["in_arc"].eq(joined["county_fips"].isin(ARC_COUNTIES)).all(), "Region flag mismatch")

    # Independently check tied ranks using min/max ranks rather than the scorer's
    # average-rank call. Each component has its own nonmissing ARC reference set.
    for source, target in {
        "low_income_renters": "low_income_renters_percentile",
        "rent_burden_30_rate": "rent_burden_30_percentile",
    }.items():
        values = arc[source].dropna()
        midpoint = (values.rank(method="min") + values.rank(method="max")) / 2
        expected = (midpoint - 1) / (len(values) - 1) * 100
        np.testing.assert_allclose(arc.loc[values.index, target], expected)
    expected_score = (arc["low_income_renters_percentile"] + arc["rent_burden_30_percentile"]) / 2
    np.testing.assert_allclose(arc["housing_need_score"], expected_score, equal_nan=True)
    require(joined.loc[~joined["in_arc"], "housing_need_score"].isna().all(),
            "Scores outside the ARC reference region must remain missing")
    require(arc["housing_need_score"].dropna().between(0, 100).all(), "Score out of bounds")
    return arc


def strict_json(path):
    def reject(value):
        raise ValueError(f"Invalid JSON constant: {value}")
    return json.loads(path.read_text(encoding="utf-8"), parse_constant=reject)


def check_exports(frame, directory=OUTPUT):
    """Compare every exported property with the current dataset and verify polygons."""
    import geopandas as gpd
    from shapely.geometry import shape
    arc = frame.loc[frame["in_arc"]].drop(columns="geometry_wkt").set_index("geoid").sort_index()
    csv = pd.read_csv(directory / "housing_need.csv", dtype={"geoid": str, "county_fips": str})
    csv = csv.set_index("geoid").sort_index()
    pd.testing.assert_frame_equal(arc, csv, check_dtype=False)
    collection = strict_json(directory / "housing_need.geojson")
    require(collection["type"] == "FeatureCollection", "Invalid GeoJSON collection")
    features = collection["features"]
    props = pd.DataFrame([f["properties"] for f in features]).set_index("geoid").sort_index()
    pd.testing.assert_frame_equal(csv, props[csv.columns], check_dtype=False)
    require(len(features) == len(csv) == 1248, "Incorrect GeoJSON feature count")
    require(len({f["id"] for f in features}) == 1248, "Duplicate GeoJSON feature ID")
    require(all(f["id"] == f["properties"]["geoid"] for f in features), "Feature ID mismatch")
    for feature in features:
        geometry = shape(feature["geometry"])
        require(geometry.is_valid and not geometry.is_empty, "Invalid exported polygon")
    boundaries = strict_json(directory / "county_boundaries.geojson")
    require(len(boundaries["features"]) == 11, "Incorrect county boundary count")
    # County outlines must exactly cover the same region as the tract layer.
    tract_gdf = gpd.GeoDataFrame.from_features(features, crs=4326)
    county_gdf = gpd.GeoDataFrame.from_features(boundaries["features"], crs=4326)
    # Different union orders can introduce floating-point slivers. Compare area
    # in an equal-area projected CRS with a strict one-square-metre tolerance.
    tract_union = tract_gdf.geometry.union_all()
    county_union = county_gdf.geometry.union_all()
    difference = tract_union.symmetric_difference(county_union)
    difference_area = gpd.GeoSeries([difference], crs=4326).to_crs(5070).area.iloc[0]
    require(difference_area < 1.0,
            f"County coverage differs from tract coverage by {difference_area} square metres")
    for filename in ("layers.json", "map_contract.json", "source_manifest.json"):
        strict_json(directory / filename)
    for layer in strict_json(directory / "layers.json").values():
        require(layer["field"] in csv.columns, "Layer points to a missing field")
    require("2018-2022" in strict_json(directory / "map_contract.json")["required_visible_notice"],
            "Missing source-year notice")


def make_report(frame, arc, directory=OUTPUT):
    """Export county coverage and ratio-of-sums summaries, never mean tract rates."""
    rows = []
    for county, group in arc.groupby("county"):
        row = {
            "county": county, "tracts": len(group),
            "chas_matched": int(group["chas_record_matched"].sum()),
            "acs_matched": int(group["acs_record_matched"].sum()),
            "chas_valid_rates": int(group["severe_housing_rate"].notna().sum()),
            "chas_zero_denominators": int(group["low_income_renters"].eq(0).sum()),
            "acs_valid_rates": int(group["rent_burden_30_rate"].notna().sum()),
            "acs_zero_denominators": int(group["rent_burden_denominator"].eq(0).sum()),
            "valid_housing_scores": int(group["housing_need_score"].notna().sum()),
            "low_income_renters_tract_sum": float(group["low_income_renters"].sum()),
        }
        for name, numerator, denominator in [
            ("chas_tract_aggregate_rate", "severe_housing_units", "low_income_renters"),
            ("acs_30_tract_aggregate_rate", "rent_burden_30_count", "rent_burden_denominator"),
            ("acs_50_tract_aggregate_rate", "rent_burden_50_count", "rent_burden_denominator"),
        ]:
            valid = group[[numerator, denominator]].dropna()
            total_denominator = valid[denominator].sum()
            row[name] = float(valid[numerator].sum() / total_denominator) if total_denominator > 0 else None
        rows.append(row)
    directory.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(directory / "county_summary.csv", index=False)
    difference = arc["chas_denominator_rounding_difference"]
    score = arc["housing_need_score"].dropna()
    report = {
        "status": "passed", "georgia_tracts": len(frame), "arc_tracts": len(arc),
        "arc_counties": len(rows), "chas_period": CHAS_PERIOD, "acs_period": ACS_PERIOD,
        "chas_unmatched": int((~arc["chas_record_matched"]).sum()),
        "acs_unmatched": int((~arc["acs_record_matched"]).sum()),
        "chas_zero_denominators": int(arc["low_income_renters"].eq(0).sum()),
        "chas_valid_rates": int(arc["severe_housing_rate"].notna().sum()),
        "acs_zero_denominators": int(arc["rent_burden_denominator"].eq(0).sum()),
        "acs_valid_rates": int(arc["rent_burden_30_rate"].notna().sum()),
        "housing_need_valid_scores": len(score),
        "component_reference_sizes": {
            "low_income_renters": int(arc["low_income_renters"].notna().sum()),
            "rent_burden_30_rate": int(arc["rent_burden_30_rate"].notna().sum()),
        },
        "score_range": [float(score.min()), float(score.max())],
        "chas_rounding_audit": {
            "tracts_with_cross_table_difference": int(difference.ne(0).sum()),
            "largest_absolute_household_difference": float(difference.abs().max()),
            "note": "Table 8 low-income total minus Table 2 severe plus other categories; not silently adjusted",
        },
        "county_summary_note": "Ratios of summed tract counts are approximate tract aggregates, not directly published county estimates",
        "checks": [
            "Source counts and rate formulas independently recalculated",
            "All original tract identifiers, county labels, and geometry preserved",
            "All 11 ARC counties, including Cobb, DeKalb, Fulton, and Gwinnett, matched",
            "Missing, zero-denominator, and zero-rate values distinguished",
            "Tied ranks, score weights, and outside-region missing scores validated",
            "GeoJSON/CSV property equality, strict JSON, valid polygons, and county coverage validated",
        ],
    }
    write_json(directory / "quality_report.json", report)
    return report


if __name__ == "__main__":
    final = pd.read_csv(FINAL_CSV, dtype={"geoid": str, "county_fips": str})
    region = check_dataset(final)
    check_exports(final)
    report = make_report(final, region)
    print(json.dumps(report, indent=2))
