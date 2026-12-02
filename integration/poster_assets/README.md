# Poster insertion assets

These assets accompany the current Housing Need + Environmental Conditions + SiteLine analysis. Site reuse is excluded.

- `introduction_poster.png` / `.pdf`: conceptual AI-generated illustration, not geographic evidence. Its original pixels are retained; source resolution is approximately 167 dpi at 7.2 inches wide.
- `housing_need_poster.png`: the unchanged Housing Need tract map above the stacked county rent-burden chart (8 x 10.7 inches, 250 dpi).
- `housing_need_map_unchanged.png`: the original map pixels used in that composite.
- `county_rent_burden_poster.png` and `.csv`: county estimates computed by summing household numerators and denominators before dividing, rather than averaging tract percentages.
- `build_poster_images.py` and `build_introduction.py`: local export scripts; run from any directory after installing the project requirements. Optional illustration PDF export requires reportlab.

Use `../outputs/integrated_priority_map.png` or its PDF/SVG for the integrated conclusion map. Orange dots have the approved larger size and dark outlines. The ranking chart remains a separate optional figure.

The poster narrative is in `../poster_review.txt`. The Environmental section is authored by the other team members and is not replaced as part of this update.
