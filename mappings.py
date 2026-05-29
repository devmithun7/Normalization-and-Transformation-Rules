"""Source-to-canonical field mappings and join keys."""

from __future__ import annotations

# CMS Provider Information → canonical facility record
CMS_TO_CANONICAL: dict[str, str] = {
    "ccn": "ccn",
    "facility_name": "facility_name",
    "state_abbr": "state_abbr",
    "county_name": "county_name",
    "county_name_norm": "county_name_norm",
    "zip_code": "zip_code",
    "certified_beds": "certified_beds",
    "avg_residents": "avg_residents",
    "overall_rating": "overall_rating",
    "latitude": "latitude",
    "longitude": "longitude",
}

# Census PEP county-year (post-ingest) → canonical demographics
PEP_TO_CANONICAL: dict[str, str] = {
    "county_fips": "county_fips",
    "state_abbr": "state_abbr",
    "county_name": "county_name",
    "year": "year",
    "total_population": "total_population",
}

# Census ACS / fallback senior snapshot → canonical 65+ fields
SENIOR_TO_CANONICAL: dict[str, str] = {
    "county_fips": "county_fips",
    "state_abbr": "state_abbr",
    "county_name": "county_name",
    "year": "year",
    "pop_65_plus": "pop_65_plus",
}

# Join keys for unifying datasets
JOIN_KEYS = {
    "facility_to_geography": ["state_abbr", "county_name_norm"],
    "demographics_to_geography": ["county_fips"],
    "supply_to_panel": ["county_fips", "year"],
    "pep_to_senior": ["county_fips", "year"],
}

# Unit metadata: canonical name → (storage type, description)
UNIT_SPECS: dict[str, dict[str, str]] = {
    "total_population": {"unit": "persons", "dtype": "int", "format": "non-negative integer"},
    "pop_65_plus": {"unit": "persons", "dtype": "int", "format": "non-negative integer"},
    "pct_pop_65_plus": {"unit": "proportion", "dtype": "float", "format": "0.0–1.0"},
    "certified_beds": {"unit": "beds", "dtype": "int", "format": "non-negative integer"},
    "avg_residents": {"unit": "persons", "dtype": "float", "format": "non-negative, ≤ beds"},
    "beds_per_1000_seniors": {"unit": "beds_per_1000", "dtype": "float", "format": "2 decimal places"},
    "penetration_rate": {"unit": "ratio", "dtype": "float", "format": "residents / pop_65_plus"},
    "occupancy_rate": {"unit": "ratio", "dtype": "float", "format": "residents / certified_beds"},
    "pop_65_growth_yoy": {"unit": "proportion", "dtype": "float", "format": "YoY change"},
    "overall_rating": {"unit": "ordinal", "dtype": "int", "format": "1–5 stars"},
    "state_abbr": {"unit": "categorical", "dtype": "str", "format": "USPS 2-letter uppercase"},
    "county_fips": {"unit": "categorical", "dtype": "str", "format": "5-digit zero-padded FIPS"},
}

# Categorical standardization maps
RATING_LABEL_TO_INT: dict[str, int] = {
    "1": 1,
    "2": 2,
    "3": 3,
    "4": 4,
    "5": 5,
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
}
