"""Transformation rules: units, formats, and categorical standardization."""

from __future__ import annotations

import pandas as pd

from src.ingest.census import normalize_county_name

from data_unification.mappings import RATING_LABEL_TO_INT, UNIT_SPECS

VALID_STATE_ABBR = frozenset(
    "AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS "
    "MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY PR".split()
)


def standardize_geography(df: pd.DataFrame) -> pd.DataFrame:
    """Apply canonical geography formats (FIPS, state, county name)."""
    out = df.copy()
    if "county_fips" in out.columns:
        out["county_fips"] = out["county_fips"].astype(str).str.zfill(5)
    if "state_abbr" in out.columns:
        out["state_abbr"] = (
            out["state_abbr"].astype(str).str.strip().str.upper().replace("NAN", "")
        )
        out.loc[~out["state_abbr"].isin(VALID_STATE_ABBR), "state_abbr"] = pd.NA
    if "county_name" in out.columns:
        out["county_name"] = out["county_name"].astype(str).str.strip()
    if "county_name" in out.columns and "county_name_norm" not in out.columns:
        out["county_name_norm"] = out["county_name"].map(normalize_county_name)
    elif "county_name_norm" in out.columns:
        out["county_name_norm"] = out["county_name_norm"].map(normalize_county_name)
    return out


def standardize_year(df: pd.DataFrame, col: str = "year") -> pd.DataFrame:
    out = df.copy()
    if col in out.columns:
        out[col] = pd.to_numeric(out[col], errors="coerce").astype("Int64")
    return out


def standardize_demographic_units(df: pd.DataFrame) -> pd.DataFrame:
    """Cast population fields to canonical integer persons; compute pct 65+."""
    out = df.copy()
    if "total_population" in out.columns:
        out["total_population"] = (
            pd.to_numeric(out["total_population"], errors="coerce").round().astype("Int64")
        )
    if "pop_65_plus" in out.columns:
        out["pop_65_plus"] = (
            pd.to_numeric(out["pop_65_plus"], errors="coerce").round().astype("Int64")
        )
    if "total_population" in out.columns and "pop_65_plus" in out.columns:
        denom = pd.to_numeric(out["total_population"], errors="coerce").replace(0, pd.NA)
        pop65 = pd.to_numeric(out["pop_65_plus"], errors="coerce")
        out["pct_pop_65_plus"] = (pop65 / denom).clip(0, 1).round(6)
    return out


def standardize_facility_units(df: pd.DataFrame) -> pd.DataFrame:
    """Cast beds/residents to canonical units; derive occupancy where possible."""
    out = df.copy()
    if "certified_beds" in out.columns:
        out["certified_beds"] = (
            pd.to_numeric(out["certified_beds"], errors="coerce").round().astype("Int64")
        )
    if "avg_residents" in out.columns:
        out["avg_residents"] = pd.to_numeric(out["avg_residents"], errors="coerce").round(2)
        if "certified_beds" in out.columns:
            cap = out["certified_beds"].replace(0, pd.NA)
            out["avg_residents"] = out["avg_residents"].clip(lower=0).where(
                out["avg_residents"] <= cap * 1.05,
                cap,
            )
    if "certified_beds" in out.columns and "avg_residents" in out.columns:
        beds = pd.to_numeric(out["certified_beds"], errors="coerce").replace(0, pd.NA)
        residents = pd.to_numeric(out["avg_residents"], errors="coerce")
        out["occupancy_rate"] = (residents / beds).clip(0, 1).round(6)
    return out


def standardize_categoricals(df: pd.DataFrame) -> pd.DataFrame:
    """Standardize ratings and ZIP formats."""
    out = df.copy()
    if "overall_rating" in out.columns:
        raw = out["overall_rating"].astype(str).str.strip().str.lower()
        mapped = raw.map(RATING_LABEL_TO_INT)
        numeric = pd.to_numeric(out["overall_rating"], errors="coerce")
        out["overall_rating"] = mapped.fillna(numeric).astype("Int64")
        out.loc[
            out["overall_rating"].notna()
            & ((out["overall_rating"] < 1) | (out["overall_rating"] > 5)),
            "overall_rating",
        ] = pd.NA
    if "zip_code" in out.columns:
        out["zip_code"] = (
            out["zip_code"]
            .astype(str)
            .str.replace(r"\D", "", regex=True)
            .str[:5]
            .replace("", pd.NA)
        )
    return out


def apply_canonical_column_order(
    df: pd.DataFrame,
    column_order: list[str],
) -> pd.DataFrame:
    """Select and order columns; add missing nullable columns."""
    out = df.copy()
    for col in column_order:
        if col not in out.columns:
            out[col] = pd.NA
    return out[column_order]


def unit_spec_summary() -> pd.DataFrame:
    """Return a reference table of canonical unit definitions."""
    rows = [{"field": k, **v} for k, v in UNIT_SPECS.items()]
    return pd.DataFrame(rows)
