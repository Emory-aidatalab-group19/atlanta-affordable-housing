"""Calculate Housing Need indicators from HUD CHAS 2018-2022."""
import pandas as pd

from housing_common import DATA, CHAS_PERIOD, require, validate_geoids

DENOMINATOR_COLUMNS = ["T8_est69", "T8_est82", "T8_est95"]
NUMERATOR_COLUMNS = ["T2_est77", "T2_est84", "T2_est91"]
OTHER_COLUMNS = ["T2_est113", "T2_est120", "T2_est127"]
GEOGRAPHY_COLUMNS = [
    "geoid", "county_fips", "county", "in_arc", "tract_name", "pool",
    "land_area_sqmi", "water_area_sqmi", "internal_lat", "internal_lon", "geometry_wkt",
]


def verify_dictionary():
    """Check the actual vintage-specific dictionary, not an older column layout."""
    dictionary = pd.read_excel(
        DATA / "chas_2018_2022" / "CHAS-data-dictionary-18-22.xlsx",
        sheet_name="All Tables",
    ).set_index("Column/Variable Name")
    incomes = [
        "less than or equal to 30% of HAMFI",
        "greater than 30% but less than or equal to 50% of HAMFI",
        "greater than 50% but less than or equal to 80% of HAMFI",
    ]
    for i, income in enumerate(incomes):
        total = dictionary.loc[DENOMINATOR_COLUMNS[i]]
        severe = dictionary.loc[NUMERATOR_COLUMNS[i]]
        other = dictionary.loc[OTHER_COLUMNS[i]]
        for row in (total, severe, other):
            require(row["Column Type"] == "Subtotal", "CHAS requires published subtotals")
            require(row["Description 1"] == "Renter occupied", "CHAS tenure mismatch")
        require(total["Description 2"].strip() == "AND household income is " + income,
                "CHAS denominator income mismatch")
        for row in (severe, other):
            require(row["Description 3"].strip() == income, "CHAS numerator income mismatch")
            require(row["Description 4"] == "All", "CHAS must include all races")
        require("has 1 or more" in severe["Description 2"], "Incorrect severe category")
        require("has none" in other["Description 2"], "Incorrect comparison category")


def load_table(number, columns):
    """Read required estimates and validate every Georgia tract."""
    table = pd.read_csv(
        DATA / "chas_2018_2022" / f"Table{number}.csv",
        encoding="latin1", dtype={"st": str, "geoid": str},
        usecols=["source", "sumlevel", "st", "geoid", *columns],
    )
    table = table.loc[table["st"].str.zfill(2).eq("13")].copy()
    require(table["source"].eq("2018thru2022").all(), "Unexpected CHAS period")
    require(table["sumlevel"].eq(140).all(), "CHAS must use census tracts")
    table["geoid"] = table["geoid"].str.replace(r"^1400000US", "", regex=True)
    validate_geoids(table, f"CHAS Table {number}")
    table[columns] = table[columns].apply(pd.to_numeric, errors="raise")
    require(not (table[columns] < 0).any().any(), "Negative CHAS estimates")
    return table


def build_chas():
    """Return Georgia tracts with current CHAS fields, without saving a checkpoint."""
    verify_dictionary()
    ga8 = load_table(8, DENOMINATOR_COLUMNS)
    ga2 = load_table(2, NUMERATOR_COLUMNS + OTHER_COLUMNS)
    # Sum mutually exclusive income groups: <=30%, >30-50%, and >50-80% HAMFI.
    # Require every cell. A suppressed or missing estimate is never treated as zero.
    ga8["low_income_renters"] = ga8[DENOMINATOR_COLUMNS].sum(axis=1, min_count=3)
    ga2["severe_housing_units"] = ga2[NUMERATOR_COLUMNS].sum(axis=1, min_count=3)
    ga2["chas_other_low_income_renters"] = ga2[OTHER_COLUMNS].sum(axis=1, min_count=3)
    chas = ga8[["geoid", "low_income_renters"]].merge(
        ga2[["geoid", "severe_housing_units", "chas_other_low_income_renters"]],
        on="geoid", how="outer", validate="one_to_one", indicator=True,
    )
    require(chas["_merge"].eq("both").all(), "CHAS tables have different GEOIDs")
    chas = chas.drop(columns="_merge")
    chas["chas_period"] = CHAS_PERIOD
    # A household with any severe problem counts once, even with several problems.
    # Retain all low-income renters, including households with uncomputable costs:
    # this CHAS measure also covers physical housing conditions and crowding.
    chas["severe_housing_rate"] = chas["severe_housing_units"] / chas[
        "low_income_renters"
    ].where(chas["low_income_renters"] > 0)
    require(chas["severe_housing_rate"].dropna().between(0, 1).all(),
            "Inspect CHAS columns or rounding; rates are not silently clipped")
    # This same-table comparison audits rounding, without changing the denominator.
    chas["chas_denominator_rounding_difference"] = chas["low_income_renters"] - (
        chas["severe_housing_units"] + chas["chas_other_low_income_renters"]
    )
    chas = chas.drop(columns="chas_other_low_income_renters")
    # Preserve the source base. Exclude its outdated CHAS/QAP and environmental
    # fields from the new Housing Need output to avoid competing definitions.
    tracts = pd.read_csv(DATA / "tracts.csv", dtype={"geoid": str, "county_fips": str},
                         usecols=GEOGRAPHY_COLUMNS)
    validate_geoids(tracts, "Base tracts")
    require(tracts["in_arc"].isin([True, False]).all(), "Invalid in_arc flag")
    require(tracts["geoid"].str[2:5].eq(tracts["county_fips"]).all(),
            "County FIPS does not match tract GEOID")
    merged = tracts.merge(chas, on="geoid", how="left", validate="one_to_one", indicator=True)
    merged["chas_record_matched"] = merged.pop("_merge").eq("both")
    require(merged["chas_record_matched"].all(), "Unmatched Georgia CHAS tracts")
    merged["severe_housing_data_available"] = merged["severe_housing_rate"].notna()
    merged["chas_data_status"] = "available"
    merged.loc[merged["low_income_renters"].eq(0), "chas_data_status"] = "zero_denominator"
    merged.loc[merged["low_income_renters"].isna() | merged["severe_housing_units"].isna(),
               "chas_data_status"] = "missing_estimate"
    return merged.sort_values("geoid").reset_index(drop=True)


if __name__ == "__main__":
    result = build_chas()
    print(result.loc[result["in_arc"]].groupby("county")[
        ["low_income_renters", "severe_housing_rate"]
    ].count())
    print("CHAS checks passed. Use run_housing_need.py to save the complete dataset.")
