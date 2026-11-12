"""Join ACS 2020-2024 B25070 rent burden to validated CHAS indicators."""
import pandas as pd

from housing_common import ACS_FILE, ACS_PERIOD, require, validate_geoids


def build_acs_rent_burden(tracts):
    """Preserve source counts, published MOEs, denominators, and missingness."""
    acs = pd.read_csv(ACS_FILE, skiprows=[1], dtype={"GEO_ID": str}, encoding="utf-8-sig")
    # The second CSV line contains labels rather than observations.
    acs["geoid"] = acs["GEO_ID"].str.replace(r"^1400000US", "", regex=True)
    validate_geoids(acs, "ACS B25070")
    estimates = [f"B25070_{i:03d}E" for i in range(1, 12)]
    moes = [f"B25070_{i:03d}M" for i in range(1, 12)]
    # Retain source MOEs for uncertainty review. A percentile score does not have
    # a published MOE and does not establish statistical significance.
    acs[estimates + moes] = acs[estimates + moes].apply(pd.to_numeric, errors="coerce")
    require(not (acs[estimates] < 0).any().any(), "Negative ACS count or special code")
    acs[moes] = acs[moes].where(acs[moes] >= 0)
    complete = acs[estimates].notna().all(axis=1)
    require(acs.loc[complete, estimates[1:]].sum(axis=1).eq(
        acs.loc[complete, "B25070_001E"]
    ).all(), "ACS categories do not sum to total")
    # B25070 covers renter-occupied units paying cash rent at all income levels.
    # Exclude the 'Not computed' category from the rate denominator.
    acs["acs_renter_total"] = acs["B25070_001E"]
    acs["rent_burden_not_computed"] = acs["B25070_011E"]
    acs["rent_burden_denominator"] = acs["acs_renter_total"] - acs["rent_burden_not_computed"]
    require(not (acs["rent_burden_denominator"] < 0).any(), "Negative ACS denominator")
    acs["rent_burden_30_count"] = acs[
        ["B25070_007E", "B25070_008E", "B25070_009E", "B25070_010E"]
    ].sum(axis=1, min_count=4)
    acs["rent_burden_50_count"] = acs["B25070_010E"]
    denominator = acs["rent_burden_denominator"].where(acs["rent_burden_denominator"] > 0)
    for threshold in (30, 50):
        rate = f"rent_burden_{threshold}_rate"
        acs[rate] = acs[f"rent_burden_{threshold}_count"] / denominator
        require(acs[rate].dropna().between(0, 1).all(), f"Invalid {rate}")
    require(not (acs["rent_burden_50_count"] > acs["rent_burden_30_count"]).any(),
            "ACS 50%+ group must be a subset of 30%+ group")
    acs["acs_period"] = ACS_PERIOD
    acs["rent_burden_data_available"] = acs[
        ["rent_burden_30_rate", "rent_burden_50_rate"]
    ].notna().all(axis=1)
    acs["acs_data_status"] = "available"
    acs.loc[acs["rent_burden_denominator"].eq(0), "acs_data_status"] = "zero_denominator"
    acs.loc[~acs["rent_burden_data_available"] & acs["rent_burden_denominator"].ne(0),
            "acs_data_status"] = "missing_estimate"
    keep = [
        "geoid", "acs_period", "acs_renter_total", "rent_burden_not_computed",
        "rent_burden_denominator", "rent_burden_30_count", "rent_burden_30_rate",
        "rent_burden_50_count", "rent_burden_50_rate", "rent_burden_data_available",
        "acs_data_status", *moes,
    ]
    merged = tracts.merge(acs[keep], on="geoid", how="left", validate="one_to_one", indicator=True)
    merged["acs_record_matched"] = merged.pop("_merge").eq("both")
    require(merged["acs_record_matched"].all(), "Unmatched Georgia ACS tracts")
    return merged


if __name__ == "__main__":
    from build_chas import build_chas
    result = build_acs_rent_burden(build_chas())
    print(result.loc[result["in_arc"]].groupby("county")[
        ["rent_burden_30_rate", "rent_burden_50_rate"]
    ].count())
    print("ACS checks passed. Use run_housing_need.py to save the complete dataset.")
