"""Calculate the user-approved exploratory Housing Need score within the ARC."""
import pandas as pd

from housing_common import require

SCORE_VERSION = "housing_need_v1"
COUNT_WEIGHT = 0.5
BURDEN_WEIGHT = 0.5


def percentile_0_100(values):
    """Use average tied ranks: 100 * (rank - 1) / (n - 1); exclude missing values."""
    result = pd.Series(float("nan"), index=values.index, dtype=float)
    valid = values.dropna()
    if len(valid) == 1:
        result.loc[valid.index] = 50.0
    elif len(valid) > 1:
        result.loc[valid.index] = 100 * (valid.rank(method="average") - 1) / (len(valid) - 1)
    return result


def build_housing_score(tracts):
    """Rank each component against its available ARC observations, then average."""
    result = tracts.copy()
    arc = result["in_arc"].eq(True)
    components = {
        "low_income_renters_percentile": "low_income_renters",
        "rent_burden_30_percentile": "rent_burden_30_rate",
    }
    for target, source in components.items():
        result[target] = float("nan")
        result.loc[arc, target] = percentile_0_100(result.loc[arc, source])
    # Ordinary addition propagates missing values. Do not renormalize weights or
    # substitute zero when either component is unavailable.
    result["housing_need_score"] = (
        COUNT_WEIGHT * result["low_income_renters_percentile"]
        + BURDEN_WEIGHT * result["rent_burden_30_percentile"]
    )
    result["housing_need_data_available"] = result["housing_need_score"].notna()
    result["housing_need_score_status"] = "available"
    result.loc[arc & ~result["housing_need_data_available"],
               "housing_need_score_status"] = "missing_component"
    result.loc[~arc, "housing_need_score_status"] = "outside_reference_region"
    result["housing_need_score_version"] = SCORE_VERSION
    require(result["housing_need_score"].dropna().between(0, 100).all(), "Invalid score")
    return result
