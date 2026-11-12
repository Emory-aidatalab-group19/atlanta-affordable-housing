"""Shared paths, periods, region definitions, and explicit validation helpers."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUTPUT = ROOT / "outputs" / "housing_need"
FINAL_CSV = DATA / "tracts_with_housing_need.csv"
CHAS_PERIOD = "2018-2022"
ACS_PERIOD = "2020-2024"
ACS_FILE = DATA / "acs_rent_burden_2024" / "ACSDT5Y2024.B25070-Data.csv"
ARC_COUNTIES = {
    "057": "Cherokee", "063": "Clayton", "067": "Cobb", "089": "DeKalb",
    "097": "Douglas", "113": "Fayette", "117": "Forsyth", "121": "Fulton",
    "135": "Gwinnett", "151": "Henry", "247": "Rockdale",
}


def require(condition, message):
    """Keep data checks active even when Python runs with optimization enabled."""
    if not bool(condition):
        raise ValueError(message)


def validate_geoids(frame, label):
    require(frame["geoid"].str.fullmatch(r"13\d{9}", na=False).all(), f"{label}: invalid Georgia GEOID")
    require(frame["geoid"].is_unique, f"{label}: duplicate GEOIDs")


def write_json(path, value, compact=False):
    """Reject NaN/Infinity so outputs remain valid in web map libraries."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, allow_nan=False,
                                    indent=None if compact else 2,
                                    separators=(",", ":") if compact else None) + "\n",
                    encoding="utf-8")


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()
