"""Rebuild and validate every Housing Need deliverable with one command."""
from pathlib import Path
from tempfile import TemporaryDirectory
import pandas as pd

from build_chas import build_chas
from build_acs_rent_burden import build_acs_rent_burden
from build_housing_score import build_housing_score
from check_tracts import check_dataset, check_exports, make_report
from map_rent_burden import export_housing_need
from housing_common import ROOT, OUTPUT, FINAL_CSV


def main():
    print("1/4 Validating CHAS dictionary, columns, and tract joins...")
    chas = build_chas()
    print("2/4 Calculating ACS 2020-2024 rent burden...")
    housing = build_housing_score(build_acs_rent_burden(chas))
    print("3/4 Independently checking raw counts and approved 50/50 score...")
    arc = check_dataset(housing)
    # Publish only after staged CSV and GeoJSON pass round-trip validation.
    (ROOT / "outputs").mkdir(exist_ok=True)
    with TemporaryDirectory(prefix="housing_validation_", dir=ROOT / "outputs") as name:
        stage = Path(name)
        export_housing_need(housing, stage)
        staged_csv = stage / "tracts_with_housing_need.csv"
        housing.to_csv(staged_csv, index=False)
        saved = pd.read_csv(staged_csv, dtype={"geoid": str, "county_fips": str})
        pd.testing.assert_frame_equal(housing, saved, check_dtype=False)
        check_exports(saved, stage)
        report = make_report(saved, arc, stage)
        OUTPUT.mkdir(parents=True, exist_ok=True)
        staged_csv.replace(FINAL_CSV)
        for path in sorted(stage.iterdir()):
            path.replace(OUTPUT / path.name)
    print("4/4 Published validated datasets and map integration metadata.")
    print(f"ARC: {report['arc_tracts']} tracts, {report['arc_counties']} counties")
    print(f"CHAS valid rates: {report['chas_valid_rates']}; ACS valid rates: {report['acs_valid_rates']}")
    print(f"Housing Need scores: {report['housing_need_valid_scores']}")
    print("Final dataset:", FINAL_CSV)
    print("Map layers:", OUTPUT / "housing_need.geojson")


if __name__ == "__main__":
    main()
