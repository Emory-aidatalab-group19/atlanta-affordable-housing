"""Small edge-case tests for score meaning and missing-data behavior."""
import unittest
import pandas as pd
import numpy as np

from build_housing_score import percentile_0_100, build_housing_score
from housing_common import validate_geoids, require


class HousingScoreTests(unittest.TestCase):
    def test_ties_have_equal_midpoint_percentiles(self):
        result = percentile_0_100(pd.Series([10, 10, 30, np.nan]))
        np.testing.assert_allclose(result.iloc[:3], [25, 25, 100])
        self.assertTrue(pd.isna(result.iloc[3]))

    def test_single_value_and_all_tied_values_are_neutral(self):
        self.assertEqual(percentile_0_100(pd.Series([7])).iloc[0], 50)
        np.testing.assert_allclose(percentile_0_100(pd.Series([7, 7, 7])), [50, 50, 50])

    def test_empty_reference_remains_missing(self):
        self.assertTrue(percentile_0_100(pd.Series([np.nan, np.nan])).isna().all())

    def test_missing_component_is_not_imputed_or_reweighted(self):
        data = pd.DataFrame({
            "in_arc": [True, True, True, False],
            "low_income_renters": [10, 10, 30, 9999],
            "rent_burden_30_rate": [0.2, 0.8, np.nan, 0.99],
        })
        result = build_housing_score(data)
        np.testing.assert_allclose(result.housing_need_score.iloc[:2], [12.5, 62.5])
        self.assertTrue(result.housing_need_score.iloc[2:].isna().all())
        self.assertEqual(result.housing_need_score_status.iloc[2], "missing_component")
        self.assertEqual(result.housing_need_score_status.iloc[3], "outside_reference_region")

    def test_zero_is_a_valid_value_not_missing(self):
        data = pd.DataFrame({"in_arc": [True, True], "low_income_renters": [0, 10],
                             "rent_burden_30_rate": [0.0, 0.5]})
        result = build_housing_score(data)
        np.testing.assert_allclose(result.housing_need_score, [0, 100])
        self.assertTrue(result.housing_need_data_available.all())

    def test_duplicate_geoid_is_rejected(self):
        with self.assertRaises(ValueError):
            validate_geoids(pd.DataFrame({"geoid": ["13057090101", "13057090101"]}), "test")

    def test_missing_geoid_is_rejected(self):
        with self.assertRaises(ValueError):
            validate_geoids(pd.DataFrame({"geoid": ["13057090101", None]}), "test")

    def test_validation_is_explicit(self):
        with self.assertRaises(ValueError):
            require(False, "must fail even with optimized Python")


if __name__ == "__main__":
    unittest.main()
