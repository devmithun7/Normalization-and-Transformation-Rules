"""Normalize cleaned ingest outputs into canonical demographic and facility schemas."""

from __future__ import annotations

import logging

import pandas as pd

from data_unification.mappings import CMS_TO_CANONICAL, PEP_TO_CANONICAL, SENIOR_TO_CANONICAL
from data_unification.rules import (
    apply_canonical_column_order,
    standardize_categoricals,
    standardize_demographic_units,
    standardize_facility_units,
    standardize_geography,
    standardize_year,
)
from data_unification.schemas import (
    DEMOGRAPHICS_COUNTY_YEAR_COLUMNS,
    FACILITY_RECORD_COLUMNS,
)

logger = logging.getLogger(__name__)

PEP_NORMALIZED_COLUMNS = [
    "county_fips",
    "state_abbr",
    "county_name",
    "county_name_norm",
    "year",
    "total_population",
]

SENIOR_NORMALIZED_COLUMNS = [
    "county_fips",
    "state_abbr",
    "county_name",
    "county_name_norm",
    "year",
    "pop_65_plus",
    "pct_pop_65_plus",
]


def _rename_to_canonical(df: pd.DataFrame, mapping: dict[str, str]) -> pd.DataFrame:
    rename = {src: dst for src, dst in mapping.items() if src in df.columns}
    return df.rename(columns=rename)


def normalize_pep_demographics(pep_df: pd.DataFrame) -> pd.DataFrame:
    """Map cleaned PEP county-year data to canonical demographics schema."""
    out = _rename_to_canonical(pep_df, PEP_TO_CANONICAL)
    out = standardize_geography(out)
    out = standardize_year(out)
    out = standardize_demographic_units(out)
    if "county_name_norm" not in out.columns and "county_name" in out.columns:
        from src.ingest.census import normalize_county_name

        out["county_name_norm"] = out["county_name"].map(normalize_county_name)
    out = apply_canonical_column_order(out, PEP_NORMALIZED_COLUMNS)
    logger.info("Normalized PEP demographics: %d rows", len(out))
    return out


def normalize_senior_demographics(senior_df: pd.DataFrame) -> pd.DataFrame:
    """Map cleaned ACS / fallback senior population to canonical schema."""
    out = _rename_to_canonical(senior_df, SENIOR_TO_CANONICAL)
    out = standardize_geography(out)
    out = standardize_year(out)
    out = standardize_demographic_units(out)
    out = apply_canonical_column_order(out, SENIOR_NORMALIZED_COLUMNS)
    logger.info("Normalized senior demographics: %d counties-years", len(out))
    return out


def merge_demographics_sources(
    pep_norm: pd.DataFrame,
    senior_norm: pd.DataFrame,
) -> pd.DataFrame:
    """
    Unify PEP totals with senior (65+) counts into one county-year demographics table.

    When multiple senior years exist, uses the latest year per county and scales 65+
    across PEP years using total population growth (same rule as region panel).
    """
    pep = pep_norm.drop(columns=["pop_65_plus", "pct_pop_65_plus"], errors="ignore").copy()
    senior = senior_norm.copy()

    senior_latest = (
        senior.sort_values("year")
        .groupby("county_fips", as_index=False)
        .last()[["county_fips", "pop_65_plus", "year", "pct_pop_65_plus"]]
        .rename(columns={"year": "senior_base_year"})
    )

    merged = pep.merge(senior_latest, on="county_fips", how="left", suffixes=("", "_sen"))
    base = merged[merged["year"] == merged["senior_base_year"]][
        ["county_fips", "total_population", "pop_65_plus"]
    ].rename(columns={"total_population": "base_total_pop", "pop_65_plus": "base_pop_65"})

    merged = merged.merge(base, on="county_fips", how="left")
    ratio = merged["total_population"] / merged["base_total_pop"].replace(0, pd.NA)
    scaled = pd.to_numeric(merged["base_pop_65"], errors="coerce") * ratio
    merged["pop_65_plus"] = scaled.round().astype("Int64")
    merged = standardize_demographic_units(merged)
    merged = apply_canonical_column_order(merged, DEMOGRAPHICS_COUNTY_YEAR_COLUMNS)
    logger.info(
        "Merged demographics: %d county-years, %d counties",
        len(merged),
        merged["county_fips"].nunique(),
    )
    return merged


def normalize_facility_records(facilities_df: pd.DataFrame) -> pd.DataFrame:
    """Map cleaned CMS facilities to canonical facility schema."""
    out = _rename_to_canonical(facilities_df, CMS_TO_CANONICAL)
    out = standardize_geography(out)
    out = standardize_facility_units(out)
    out = standardize_categoricals(out)
    out = apply_canonical_column_order(out, FACILITY_RECORD_COLUMNS)
    logger.info("Normalized facility records: %d rows", len(out))
    return out
