"""Create reproducible, print-ready figures from the existing Housing Need outputs.

Run after run_housing_need.py. This script never changes indicators or scores.
Only original county/tract geometry and the approved score are used.
"""
import argparse
from pathlib import Path
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import Patch
import matplotlib.patheffects as effects
import geopandas as gpd
import numpy as np
import pandas as pd
from shapely.geometry import Point

from housing_common import ROOT, OUTPUT, require, sha256, write_json

NAVY = "#00356B"
INK = "#172B41"
MUTED = "#526477"
BLUE = "#84ADD2"
DARK_BLUE = "#164E83"
NO_DATA = "#BDBDBD"
RULE = "#D8E2EB"
FORMATS = ("png", "pdf")


def configure_style():
    """Embed TrueType text in PDF and use a consistent, poster-friendly font."""
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 12,
        "text.color": INK, "axes.labelcolor": INK, "xtick.color": MUTED,
        "ytick.color": INK, "pdf.fonttype": 42, "ps.fonttype": 42,
        "savefig.facecolor": "white", "figure.facecolor": "white",
    })


def figure_header(fig, kicker, title, subtitle):
    fig.text(0.055, 0.965, kicker, fontsize=10, weight="bold", color=NAVY)
    fig.text(0.055, 0.927, title, fontsize=22, weight="bold", color=NAVY)
    fig.text(0.055, 0.892, subtitle, fontsize=11.5, color=MUTED)


def save_figure(fig, destination, stem):
    """Write a 300-dpi PNG and a vector PDF with identical physical dimensions."""
    paths = []
    for extension in FORMATS:
        path = destination / f"{stem}.{extension}"
        fig.savefig(path, dpi=300, facecolor="white", metadata={"Creator": "Group 19 Housing Need"})
        paths.append(path)
    plt.close(fig)
    return paths


def load_inputs():
    """Verify file consistency before making publication figures."""
    frame = pd.read_csv(OUTPUT / "housing_need.csv", dtype={"geoid": str, "county_fips": str})
    collection = json.loads((OUTPUT / "housing_need.geojson").read_text())
    tracts = gpd.GeoDataFrame.from_features(collection["features"], crs=4326)
    tracts["geoid"] = tracts["geoid"].astype(str)
    tracts["county_fips"] = tracts["county_fips"].astype(str)
    require(len(frame) == len(tracts) == 1248, "Expected the current 1,248 ARC tracts")
    require(frame.geoid.is_unique and tracts.geoid.is_unique, "Duplicate tract keys")
    require(frame.chas_period.eq("2018-2022").all(), "Unexpected CHAS period")
    require(frame.acs_period.eq("2020-2024").all(), "Unexpected ACS period")
    columns = frame.columns.tolist()
    pd.testing.assert_frame_equal(
        frame.set_index("geoid").sort_index(),
        tracts[columns].set_index("geoid").sort_index(), check_dtype=False,
    )
    require(tracts.geometry.is_valid.all(), "Invalid tract polygon")
    require(frame.housing_need_score.dropna().between(0, 100).all(), "Score out of bounds")
    require(frame.housing_need_score.notna().sum() == 1236, "Review changed score availability")
    require((frame.rent_burden_50_count <= frame.rent_burden_30_count).all(), "Invalid burden subsets")
    require(frame.rent_burden_denominator.ge(0).all(), "Negative denominator")
    return frame, tracts


def aggregate_counties(frame):
    """Use ratios of summed tract counts, not averages of tract percentages."""
    columns = ["rent_burden_denominator", "rent_burden_30_count", "rent_burden_50_count"]
    require(frame[columns].notna().all().all(), "Missing source counts need explicit review")
    county = frame.groupby("county")[columns].sum(min_count=1)
    require(county.rent_burden_denominator.gt(0).all(), "County denominator is zero")
    county["rent_burden_30_pct"] = 100 * county.rent_burden_30_count / county.rent_burden_denominator
    county["rent_burden_50_pct"] = 100 * county.rent_burden_50_count / county.rent_burden_denominator
    county["rent_burden_30_to_49_pct"] = county.rent_burden_30_pct - county.rent_burden_50_pct
    return county.sort_values("rent_burden_30_pct", ascending=False).reset_index()


def region_indicators(frame):
    definitions = [
        ("rent_burden_30", "Rent burden 30%+", "ACS 2020-2024", "rent_burden_30_count", "rent_burden_denominator",
         "Renters with computable rent-to-income ratios"),
        ("rent_burden_50", "Severe rent burden 50%+", "ACS 2020-2024", "rent_burden_50_count", "rent_burden_denominator",
         "Renters with computable rent-to-income ratios"),
        ("chas_severe", "Severe housing problems", "CHAS 2018-2022", "severe_housing_units", "low_income_renters",
         "Low-income renter households (<=80% HAMFI)"),
    ]
    rows = []
    for key, label, period, numerator, denominator, population in definitions:
        require(frame[[numerator, denominator]].notna().all().all(), "Missing regional input")
        num, den = int(frame[numerator].sum()), int(frame[denominator].sum())
        require(0 <= num <= den and den > 0, "Invalid regional counts")
        rows.append({"indicator": key, "label": label, "period": period,
                     "numerator": num, "denominator": den, "percent": 100 * num / den,
                     "population": population})
    return pd.DataFrame(rows)


def score_map(frame, tracts, destination):
    """Map the fixed 0-100 score and explicitly show the 12 unscored tracts."""
    projected = tracts.to_crs(5070)
    counties = projected.dissolve(by="county")
    cmap = LinearSegmentedColormap.from_list("housing_need", ["#EFF5FA", "#AAC9E2", "#568DB9", "#164E83", "#002D5A"])
    fig = plt.figure(figsize=(10.5, 11.5))
    figure_header(fig, "GROUP 19  /  HOUSING NEED", "Housing Need Across Atlanta Metro",
                  "Census tracts in the 11-county ARC study area")
    ax = fig.add_axes([0.035, 0.205, 0.93, 0.65])
    projected.plot(column="housing_need_score", cmap=cmap, vmin=0, vmax=100,
                   linewidth=0.08, edgecolor="#FFFFFF", ax=ax,
                   missing_kwds={"color": NO_DATA, "edgecolor": "#FFFFFF", "linewidth": 0.08})
    counties.boundary.plot(ax=ax, color="#526477", linewidth=0.75)
    for county, row in counties.iterrows():
        point = row.geometry.representative_point()
        ax.text(point.x, point.y, county, ha="center", va="center", fontsize=10.5,
                weight="semibold", color=INK,
                path_effects=[effects.withStroke(linewidth=3.0, foreground="white", alpha=0.95)])
    xmin, ymin, xmax, ymax = projected.total_bounds
    ax.set_xlim(xmin - 3000, xmax + 3000)
    ax.set_ylim(ymin - 10500, ymax + 3500)
    # Draw a scale in metres in the equal-area projected coordinate system.
    start_x, scale_y = xmin + 3500, ymin - 5500
    for start, end, color in [(0, 10000, INK), (10000, 20000, "#A5B3C1")]:
        ax.plot([start_x + start, start_x + end], [scale_y, scale_y], color=color, lw=4, solid_capstyle="butt")
    for offset, label in [(0, "0"), (10000, "10"), (20000, "20 km")]:
        ax.text(start_x + offset, scale_y - 1600, label, fontsize=9, ha="center", va="top", color=MUTED)
    # Estimate true north locally rather than treating the projection's y axis as north.
    north_points = gpd.GeoSeries([Point(-83.88, 34.32), Point(-83.88, 34.42)], crs=4326).to_crs(5070)
    dx = north_points.iloc[1].x - north_points.iloc[0].x
    dy = north_points.iloc[1].y - north_points.iloc[0].y
    length = np.hypot(dx, dy)
    origin = (xmax - 4500, ymax - 11500)
    end = (origin[0] + dx / length * 7500, origin[1] + dy / length * 7500)
    ax.annotate("", xy=end, xytext=origin, arrowprops={"arrowstyle": "-|>", "color": INK, "lw": 1.3})
    ax.text(end[0], end[1] + 1800, "N", ha="center", fontsize=10, weight="bold")
    ax.set_axis_off()
    cax = fig.add_axes([0.20, 0.153, 0.56, 0.016])
    colorbar = fig.colorbar(plt.cm.ScalarMappable(norm=Normalize(0, 100), cmap=cmap), cax=cax, orientation="horizontal")
    colorbar.set_ticks([0, 20, 40, 60, 80, 100])
    colorbar.ax.tick_params(labelsize=10, length=3)
    colorbar.outline.set_visible(False)
    colorbar.set_label("Housing Need score (0-100)  |  Higher = greater relative need", fontsize=10, labelpad=7)
    fig.legend(handles=[Patch(facecolor=NO_DATA, label="No data (12)")], loc="center", bbox_to_anchor=(0.86, 0.16),
               frameon=False, fontsize=10)
    fig.text(0.055, 0.084, "Score = 50% low-income renter count percentile + 50% rent-burden-rate percentile.", fontsize=9.5)
    fig.text(0.055, 0.064, "1,236 of 1,248 tracts scored. Percentiles compare available observations within the ARC region.", fontsize=9.5)
    fig.text(0.055, 0.043, "Sources: HUD CHAS 2018-2022; ACS 2020-2024, B25070; SiteLine tract geometry.", fontsize=9, color=MUTED)
    fig.text(0.055, 0.024, "Different survey periods. Exploratory research score; not an official HUD/QAP score or site approval.", fontsize=9, color=MUTED)
    return save_figure(fig, destination, "housing_need_score_map")


def county_chart(county, indicators, destination):
    """Stack disjoint burden bands so 50%+ is never counted twice."""
    fig = plt.figure(figsize=(10.5, 8.8))
    figure_header(fig, "GROUP 19  /  RENT BURDEN", "Rent Burden by County",
                  "ACS 2020-2024  |  30%+ totals, with the 50%+ subset shown in dark blue")
    ax = fig.add_axes([0.17, 0.22, 0.75, 0.60])
    positions = np.arange(len(county))
    severe = county.rent_burden_50_pct.to_numpy()
    moderate = county.rent_burden_30_to_49_pct.to_numpy()
    ax.barh(positions, severe, color=DARK_BLUE, height=0.60, label="50% or more")
    ax.barh(positions, moderate, left=severe, color=BLUE, height=0.60, label="30% to less than 50%")
    for i, (value, high) in enumerate(zip(county.rent_burden_30_pct, severe)):
        ax.text(value + 1.2, i, f"{value:.1f}%", va="center", fontsize=11.5, weight="bold", color=INK)
        ax.text(high / 2, i, f"{high:.1f}%", va="center", ha="center", color="white", fontsize=10)
    ax.set_yticks(positions, labels=county.county, fontsize=11.5)
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.set_xticks([0, 20, 40, 60, 80, 100])
    ax.set_xlabel("Share of renters with computable rent-to-income ratios (%)", fontsize=11, labelpad=11)
    ax.grid(axis="x", color=RULE, linewidth=0.7)
    ax.set_axisbelow(True)
    ax.tick_params(axis="y", length=0, pad=9)
    ax.tick_params(axis="x", length=0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    handles = [Patch(facecolor=BLUE, label="30% to less than 50%"), Patch(facecolor=DARK_BLUE, label="50% or more")]
    fig.legend(handles=handles, frameon=False, ncol=2, loc="center", bbox_to_anchor=(0.50, 0.845), fontsize=11)
    burden = float(indicators.loc[indicators.indicator.eq("rent_burden_30"), "percent"].iloc[0])
    severe_rate = float(indicators.loc[indicators.indicator.eq("rent_burden_50"), "percent"].iloc[0])
    fig.text(0.055, 0.125, f"ARC aggregate: {burden:.1f}% rent-burdened; {severe_rate:.1f}% severely rent-burdened.", fontsize=12, weight="bold", color=NAVY)
    fig.text(0.055, 0.087, "Labels at bar ends show 30%+ totals; labels inside dark bars show the 50%+ subset.", fontsize=9.5)
    fig.text(0.055, 0.063, "Ratios of summed tract counts; cases with uncomputable burden are excluded from the denominator.", fontsize=9.5)
    fig.text(0.055, 0.039, "Source: U.S. Census Bureau, ACS 2020-2024, Table B25070. Descriptive estimates; no significance tests.", fontsize=9, color=MUTED)
    fig.text(0.055, 0.019, "County values are tract aggregates, not directly published county estimates.", fontsize=9, color=MUTED)
    return save_figure(fig, destination, "county_rent_burden")


def indicator_strip(indicators, destination):
    """Show three headline estimates with explicit populations and survey periods."""
    fig = plt.figure(figsize=(12.0, 5.0))
    fig.text(0.045, 0.925, "HOUSING NEED IN THE ARC 11-COUNTY REGION", fontsize=16, weight="bold", color=NAVY)
    centers = [0.18, 0.50, 0.82]
    labels = ["Rent burden 30%+", "Severe rent burden 50%+", "Severe housing problems"]
    descriptions = ["Renters with computable\nrent-to-income ratios", "Renters with computable\nrent-to-income ratios", "Low-income renter households\n(income <=80% HAMFI)"]
    for i, center in enumerate(centers):
        row = indicators.iloc[i]
        fig.text(center, 0.66, f"{row.percent:.1f}%", fontsize=43, weight="bold", color=NAVY, ha="center")
        fig.text(center, 0.53, labels[i], fontsize=13, weight="bold", ha="center")
        fig.text(center, 0.37, descriptions[i], fontsize=11.5, ha="center", linespacing=1.5)
        fig.text(center, 0.24, row.period, fontsize=10.5, color=MUTED, ha="center")
    fig.text(0.045, 0.115, "The ACS 50%+ group is included in the 30%+ group. CHAS describes a different population and period.", fontsize=10)
    fig.text(0.045, 0.055, "Tract-aggregated estimates. Sources: ACS B25070 and HUD CHAS Tables 2/8. HAMFI = HUD Area Median Family Income.", fontsize=9, color=MUTED)
    return save_figure(fig, destination, "regional_housing_indicators")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=OUTPUT / "poster",
                        help="Override the output folder, for example for temporary visual QA")
    args = parser.parse_args()
    destination = args.output_dir.resolve()
    destination.mkdir(parents=True, exist_ok=True)
    configure_style()
    frame, tracts = load_inputs()
    county = aggregate_counties(frame)
    indicators = region_indicators(frame)
    county.to_csv(destination / "county_rent_burden_data.csv", index=False)
    indicators.to_csv(destination / "regional_housing_indicators_data.csv", index=False)
    paths = score_map(frame, tracts, destination)
    paths += county_chart(county, indicators, destination)
    paths += indicator_strip(indicators, destination)
    write_json(destination / "figure_manifest.json", {
        "region": "ARC 11 counties", "arc_tracts": len(frame), "scored_tracts": int(frame.housing_need_score.notna().sum()),
        "missing_score_tracts": int(frame.housing_need_score.isna().sum()),
        "png_dpi": 300, "pdf_type": "vector with embedded TrueType fonts",
        "scoring_method": "50% low-income renter count percentile + 50% ACS 30%+ burden-rate percentile",
        "inputs": [{"path": str(path.relative_to(ROOT)), "sha256": sha256(path)} for path in
                   [OUTPUT / "housing_need.csv", OUTPUT / "housing_need.geojson"]],
        "script_sha256": sha256(Path(__file__)),
        "figures": [{"file": path.name, "bytes": path.stat().st_size, "sha256": sha256(path)} for path in paths],
        "notes": ["Underlying indicators and scores are not modified.",
                  "County and region percentages are ratios of summed tract counts.",
                  "No significance tests or confidence intervals are claimed.",
                  "CHAS and ACS periods and populations differ; the headline percentages must not be added."],
    })
    for path in paths:
        print("Saved:", path)
    print("Validated regional percentages:", indicators.percent.round(1).tolist())


if __name__ == "__main__":
    main()
