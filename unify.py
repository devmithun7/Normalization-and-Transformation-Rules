"""Unify normalized demographics and facilities into county supply and region panel."""

from __future__ import annotations

import logging

import numpy as np
import pandas as pd

from data_unification.mappings import JOIN_KEYS
from data_unification.rules import apply_canonical_column_order, standardize_geography
from data_unification.schemas import (
    COUNTY_SUPPLY_COLUMNS,
    UNIFIED_REGION_PANEL_COLUMNS,
    validate_unified_panel_schema,
)

logger = logging.getLogger(__name__)


def build_geography_lookup(demographics: pd.DataFrame) -> pd.DataFrame:
    """County FIPS lookup from normalized demographics (latest year per county)."""
    snap = (
        demographics.sort_values("year")
        .groupby("county_fips", as_index=False)
        .last()
    )
    cols = ["county_fips", "state_abbr", "county_name", "county_name_norm"]
    return snap[cols].drop_duplicates()


def transform_facilities_to_county_supply(
    facilities: pd.DataFrame,
    geography_lookup: pd.DataFrame,
) -> pd.DataFrame:
    """
    Join facility records to canonical geography and aggregate to county-level supply.

    Transformation rules:
    - Join on state_abbr + county_name_norm
    - Sum beds and residents; mean star rating
    - Integer beds; round average residents to 2 decimals
    """
    keys = JOIN_KEYS["facility_to_geography"]
    fac = facilities.drop(columns=["county_fips", "county_name"], errors="ignore")
    merged = fac.merge(geography_lookup, on=keys, how="left")

    unmatched = merged["county_fips"].isna().sum() if "county_fips" in merged.columns else len(merged)
    if unmatched:
        logger.warning("%d facilities could not be matched to county FIPS", unmatched)

    matched = merged.dropna(subset=["county_fips"]).copy()
    matched["county_fips"] = matched["county_fips"].astype(str).str.zfill(5)

    agg = matched.groupby(
        ["county_fips", "state_abbr", "county_name"],
        as_index=False,
    ).agg(
        facility_count=("ccn", "count"),
        certified_beds=("certified_beds", "sum"),
        avg_residents=("avg_residents", "sum"),
        avg_overall_rating=("overall_rating", "mean"),
    )

    agg["certified_beds"] = pd.to_numeric(agg["certified_beds"], errors="coerce").round().astype(int)
    agg["avg_residents"] = pd.to_numeric(agg["avg_residents"], errors="coerce").round(2)
    agg["avg_overall_rating"] = pd.to_numeric(agg["avg_overall_rating"], errors="coerce").round(2)
    agg["beds_per_facility_avg"] = (
        agg["certified_beds"] / agg["facility_count"].replace(0, pd.NA)
    ).round(2)

    if "county_name_norm" not in agg.columns:
        from src.ingest.census import normalize_county_name

        agg["county_name_norm"] = agg["county_name"].map(normalize_county_name)

    out = apply_canonical_column_order(agg, COUNTY_SUPPLY_COLUMNS)
    logger.info("County supply: %d counties", len(out))
    return out


def build_unified_region_panel(
    demographics: pd.DataFrame,
    county_supply: pd.DataFrame,
) -> pd.DataFrame:
    """
    Merge county-year demographics with county supply snapshot.

    Supply metrics are attached to the latest demographic year (static supply proxy).
    Derived metrics use canonical units (beds per 1,000 seniors, penetration, occupancy).
    """
    demo = standardize_geography(demographics.copy())
    latest_year = int(demo["year"].max())

    supply = county_supply.copy()
    supply["year"] = latest_year
    supply_cols = [
        "county_fips",
        "year",
        "facility_count",
        "certified_beds",
        "avg_residents",
    ]

    panel = demo.merge(supply[supply_cols], on=["county_fips", "year"], how="left")

    panel["facility_count"] = panel["facility_count"].fillna(0).astype(int)
    panel["certified_beds"] = panel["certified_beds"].fillna(0).astype(int)
    panel["avg_residents"] = panel["avg_residents"].fillna(0.0)

    pop_65 = panel["pop_65_plus"].astype("float64").to_numpy()
    beds_arr = panel["certified_beds"].astype("float64").to_numpy()
    residents = panel["avg_residents"].astype("float64").to_numpy()

    with np.errstate(divide="ignore", invalid="ignore"):
        panel["beds_per_1000_seniors"] = np.round(
            np.where(pop_65 > 0, beds_arr / pop_65 * 1000, np.nan), 2
        )
        panel["penetration_rate"] = np.round(
            np.where(pop_65 > 0, residents / pop_65, np.nan), 6
        )
        occ = np.where(beds_arr > 0, residents / beds_arr, np.nan)
        panel["occupancy_rate"] = np.round(np.clip(occ, 0, 1), 6)

    panel = panel.sort_values(["county_fips", "year"])
    panel["pop_65_growth_yoy"] = panel.groupby("county_fips")["pop_65_plus"].pct_change(
        fill_method=None
    )
    panel["total_pop_growth_yoy"] = panel.groupby("county_fips")[
        "total_population"
    ].pct_change(fill_method=None)

    out = apply_canonical_column_order(panel, UNIFIED_REGION_PANEL_COLUMNS)
    errors = validate_unified_panel_schema(out)
    if errors:
        raise ValueError(f"Unified panel schema invalid: {errors}")

    logger.info(
        "Unified region panel: %d rows, %d counties",
        len(out),
        out["county_fips"].nunique(),
    )
    return out


def unify_all(
    pep_df: pd.DataFrame,
    senior_df: pd.DataFrame,
    facilities_df: pd.DataFrame,
) -> dict[str, pd.DataFrame]:
    """
    Full normalization + unification pipeline.

    Returns dict with keys:
      demographics_normalized, facilities_normalized,
      county_supply, unified_region_panel
    """
    from data_unification.normalizers import (
        merge_demographics_sources,
        normalize_facility_records,
        normalize_pep_demographics,
        normalize_senior_demographics,
    )

    pep_norm = normalize_pep_demographics(pep_df)
    senior_norm = normalize_senior_demographics(senior_df)
    demo = merge_demographics_sources(pep_norm, senior_norm)
    fac_norm = normalize_facility_records(facilities_df)
    lookup = build_geography_lookup(demo)
    supply = transform_facilities_to_county_supply(fac_norm, lookup)
    panel = build_unified_region_panel(demo, supply)

    return {
        "demographics_normalized": demo,
        "facilities_normalized": fac_norm,
        "county_supply": supply,
        "unified_region_panel": panel,
    }
