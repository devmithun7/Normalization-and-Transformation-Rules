"""
Data unification: normalization logic and transformation rules for
demographic and facility datasets.

Run standalone:  python -m data_unification.run
"""

from data_unification.normalizers import (
    merge_demographics_sources,
    normalize_facility_records,
    normalize_pep_demographics,
    normalize_senior_demographics,
)
from data_unification.schemas import (
    REGION_PANEL_COLUMNS,
    UNIFIED_REGION_PANEL_COLUMNS,
    validate_unified_panel_schema,
)
from data_unification.unify import (
    build_geography_lookup,
    build_unified_region_panel,
    transform_facilities_to_county_supply,
    unify_all,
)

__all__ = [
    "REGION_PANEL_COLUMNS",
    "UNIFIED_REGION_PANEL_COLUMNS",
    "build_geography_lookup",
    "build_unified_region_panel",
    "merge_demographics_sources",
    "normalize_facility_records",
    "normalize_pep_demographics",
    "normalize_senior_demographics",
    "transform_facilities_to_county_supply",
    "unify_all",
    "validate_unified_panel_schema",
]
