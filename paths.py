"""Directory layout for the data unification task (all artifacts under this folder)."""

from __future__ import annotations

from pathlib import Path

# Task root = data_unification/
TASK_ROOT = Path(__file__).resolve().parent
DATA_ROOT = TASK_ROOT / "data"

# Staged data folders
INPUT_DIR = DATA_ROOT / "input"  # cleaned inputs from ingest + clean pipeline
NORMALIZED_DIR = DATA_ROOT / "normalized"  # canonical-schema tables
OUTPUT_DIR = DATA_ROOT / "output"  # county supply + unified region panel
REFERENCE_DIR = DATA_ROOT / "reference"  # mappings, unit specs, reports
LOGS_DIR = DATA_ROOT / "logs"

# Standard filenames
FILES = {
    "pep_clean": INPUT_DIR / "pep_county_years_clean.csv",
    "senior_clean": INPUT_DIR / "senior_population_clean.csv",
    "cms_clean": INPUT_DIR / "cms_facilities_clean.csv",
    "demographics_normalized": NORMALIZED_DIR / "demographics_normalized.csv",
    "facilities_normalized": NORMALIZED_DIR / "facilities_normalized.csv",
    "county_supply": OUTPUT_DIR / "county_supply_unified.csv",
    "region_panel": OUTPUT_DIR / "region_panel_unified.csv",
    "unit_specs": REFERENCE_DIR / "unit_specifications.csv",
    "mapping_ref": REFERENCE_DIR / "MAPPING_REFERENCE.md",
    "unification_log": LOGS_DIR / "unification.log",
}


def ensure_data_dirs() -> None:
    """Create all task data subfolders if missing."""
    for directory in (
        INPUT_DIR,
        NORMALIZED_DIR,
        OUTPUT_DIR,
        REFERENCE_DIR,
        LOGS_DIR,
    ):
        directory.mkdir(parents=True, exist_ok=True)


def output_paths() -> dict[str, Path]:
    """Return output CSV paths keyed by unify_all result keys."""
    ensure_data_dirs()
    return {
        "demographics_normalized": FILES["demographics_normalized"],
        "facilities_normalized": FILES["facilities_normalized"],
        "county_supply": FILES["county_supply"],
        "unified_region_panel": FILES["region_panel"],
    }
