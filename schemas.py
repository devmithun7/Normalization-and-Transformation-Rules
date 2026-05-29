"""Canonical schemas for unified demographic and facility datasets."""

from __future__ import annotations

from dataclasses import dataclass, fields
from typing import Any

import pandas as pd

# ---------------------------------------------------------------------------
# Canonical column orders (unified model)
# ---------------------------------------------------------------------------

GEOGRAPHY_COLUMNS = ["county_fips", "state_abbr", "county_name", "county_name_norm"]

DEMOGRAPHICS_COUNTY_YEAR_COLUMNS = [
    *GEOGRAPHY_COLUMNS,
    "year",
    "total_population",
    "pop_65_plus",
    "pct_pop_65_plus",
]

FACILITY_RECORD_COLUMNS = [
    "ccn",
    "facility_name",
    *GEOGRAPHY_COLUMNS,
    "zip_code",
    "certified_beds",
    "avg_residents",
    "overall_rating",
    "latitude",
    "longitude",
]

COUNTY_SUPPLY_COLUMNS = [
    "county_fips",
    "state_abbr",
    "county_name",
    "county_name_norm",
    "facility_count",
    "certified_beds",
    "avg_residents",
    "avg_overall_rating",
    "beds_per_facility_avg",
]

UNIFIED_REGION_PANEL_COLUMNS = [
    "county_fips",
    "state_abbr",
    "county_name",
    "year",
    "total_population",
    "pop_65_plus",
    "pct_pop_65_plus",
    "facility_count",
    "certified_beds",
    "avg_residents",
    "beds_per_1000_seniors",
    "penetration_rate",
    "occupancy_rate",
    "pop_65_growth_yoy",
    "total_pop_growth_yoy",
]

# Backward-compatible alias used by forecasting pipeline
REGION_PANEL_COLUMNS = UNIFIED_REGION_PANEL_COLUMNS


@dataclass
class UnifiedRegionRecord:
    """One county-year row in the unified analytical panel."""

    county_fips: str
    state_abbr: str
    county_name: str
    year: int
    total_population: int
    pop_65_plus: int
    pct_pop_65_plus: float
    facility_count: int
    certified_beds: int
    avg_residents: float
    beds_per_1000_seniors: float
    penetration_rate: float
    occupancy_rate: float
    pop_65_growth_yoy: float | None = None
    total_pop_growth_yoy: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return {f.name: getattr(self, f.name) for f in fields(self)}


def _check_columns(df: pd.DataFrame, required: list[str], label: str) -> list[str]:
    errors: list[str] = []
    missing = set(required) - set(df.columns)
    if missing:
        errors.append(f"{label}: missing columns {sorted(missing)}")
    return errors


def validate_demographics_schema(df: pd.DataFrame) -> list[str]:
    errors = _check_columns(df, DEMOGRAPHICS_COUNTY_YEAR_COLUMNS, "demographics")
    if "county_fips" in df.columns:
        bad = df["county_fips"].astype(str).str.len() != 5
        if bad.any():
            errors.append(f"demographics: invalid county_fips count {int(bad.sum())}")
    if "pct_pop_65_plus" in df.columns:
        out_of_range = (df["pct_pop_65_plus"] < 0) | (df["pct_pop_65_plus"] > 1)
        if out_of_range.any():
            errors.append(
                f"demographics: pct_pop_65_plus out of [0,1] count {int(out_of_range.sum())}"
            )
    return errors


def validate_facility_schema(df: pd.DataFrame) -> list[str]:
    errors = _check_columns(
        df,
        ["ccn", "state_abbr", "county_name_norm", "certified_beds"],
        "facilities",
    )
    return errors


def validate_unified_panel_schema(df: pd.DataFrame) -> list[str]:
    errors = _check_columns(df, UNIFIED_REGION_PANEL_COLUMNS, "unified_panel")
    if "county_fips" in df.columns:
        bad = df["county_fips"].astype(str).str.len() != 5
        if bad.any():
            errors.append(f"unified_panel: invalid county_fips count {int(bad.sum())}")
    if "year" in df.columns and df["year"].isna().any():
        errors.append("unified_panel: null years present")
    return errors
