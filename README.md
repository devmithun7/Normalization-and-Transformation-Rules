# Data Unification Task

Design and implement **normalization logic** and **transformation rules** for unifying cleaned **facility** (CMS nursing homes) and **demographic** (Census PEP + ACS 65+) datasets into a single county-level analytical model.

This module is a **standalone task folder** in the Senior Living Demand Predictor project. All code, configuration, and data artifacts for this assignment live under `data_unification/`.

---

## Table of contents

- [Task objective](#task-objective)
- [Entity-relationship diagram](#entity-relationship-diagram)
- [Prerequisites](#prerequisites)
- [Folder structure](#folder-structure)
- [Data folder layout](#data-folder-layout)
- [Quick start](#quick-start)
- [Module reference](#module-reference)
- [Canonical schemas](#canonical-schemas)
- [Transformation rules](#transformation-rules)
- [Source mappings](#source-mappings)
- [Unification logic](#unification-logic)
- [Configuration](#configuration)
- [Outputs](#outputs)
- [Integration with the project](#integration-with-the-project)
- [Troubleshooting](#troubleshooting)
- [Submission checklist](#submission-checklist)

---

## Task objective

| Requirement | How it is met |
|-------------|----------------|
| Define schemas and mapping requirements | `schemas.py`, `mappings.py`, `data/reference/` |
| Standardize units, formats, categoricals | `rules.py` |
| Normalize each source dataset | `normalizers.py` |
| Unify demographics + facilities | `unify.py` → `unify_all()` |
| Runnable, auditable pipeline | `run.py`, `io.py`, `data/logs/` |

**Deliverable:** Canonical county-year **region panel** joined with facility supply, plus normalized intermediate tables and mapping documentation.

---

## Entity-relationship diagram

Logical data model at the **county** grain.

- **Composite keys:** `(county_fips, year)` on time-series tables; `ccn` on facility tables
- **Cardinality:** one county → many years; one county → many facilities

```
+-------------------+       +-------------------+
|   CLEANED_PEP     |       |  CLEANED_SENIOR   |
|-------------------|       |-------------------|
| PK county_fips    |       | PK county_fips    |
|    year           |       |    year           |
|    total_pop      |       |    pop_65_plus    |
+--------+----------+       +---------+---------+
         |                            |
         | defines                    | scales 65+
         v                            v
+--------+----------+       +---------+---------+
| GEOGRAPHY_LOOKUP  |       | DEMOGRAPHICS_NORM |
|-------------------|       |-------------------|
| PK county_fips    |<------| PK county_fips    |
|    county_name_n  |       | PK year           |
+--------+----------+       |    total_pop      |
         ^                  |    pop_65_plus    |
         | maps              +---------+---------+
         |                              |
+--------+----------+                    |
| CLEANED_CMS_FAC   |                    |
|-------------------|                    |
| PK ccn            |                    |
|    state_abbr     |                    |
|    county_name_n  |                    |
+--------+----------+                    |
         | normalizes                     |
         v                                |
+--------+----------+                    |
| FACILITIES_NORM   |                    |
|-------------------|                    |
| PK ccn            |                    |
|    certified_beds |                    |
+--------+----------+                    |
         | aggregate by county            |
         v                                v
+--------+----------+       +-----------+-----------+
|  COUNTY_SUPPLY    |-------> | UNIFIED_REGION_PANEL  |
|-------------------| join  |-----------------------|
| PK county_fips    |       | PK county_fips        |
|    facility_count |       | PK year               |
|    certified_beds |       |    pop_65_plus        |
+-------------------+       |    certified_beds     |
                            +-----------------------+
```

### Join keys (summary)

| Relationship | Join columns | Rule |
|--------------|--------------|------|
| CMS → Geography | `state_abbr`, `county_name_norm` | Left join; unmatched facilities dropped |
| PEP + Senior → Demographics | `county_fips` | Scale 65+ across years via PEP growth |
| Demographics + Supply → Panel | `county_fips`, `year` | Supply attached to latest panel year |
| PEP → Geography lookup | `county_fips` | Latest county name per FIPS |

---

## Prerequisites

### Upstream tasks (must be complete first)

1. **Data ingestion** — `src/ingest/census.py`, `src/ingest/cms_facilities.py`
2. **Data cleaning** — `src/clean/demographics.py`, `src/clean/facilities.py`

Cached files expected in project `data/raw/`:

- `census_pep_county_years.csv`
- `census_acs_senior_population.csv`
- `cms_nursing_home_providers.csv`

### Python environment

From project root:

```bash
pip install -r requirements.txt
```

Python 3.10+ recommended.

---

## Folder structure

```
data_unification/
├── README.md              # This documentation
├── config.yaml            # Task-local path hints
├── paths.py               # Standard paths under data/
├── schemas.py             # Canonical column definitions & validators
├── mappings.py            # Source → canonical maps, join keys, unit specs
├── rules.py               # Unit/format/categorical transformation rules
├── normalizers.py         # Per-dataset normalization + demographic merge
├── unify.py               # Geography lookup, county supply, region panel
├── io.py                  # Read/write helpers, legacy migration
├── run.py                 # CLI entry point
├── __init__.py
└── data/                  # ★ All task data files
    ├── README.md
    ├── input/
    ├── normalized/
    ├── output/
    ├── reference/
    └── logs/
```

---

## Data folder layout

```
data/
├── input/                              # Cleaned tables (post ingest + clean)
│   ├── pep_county_years_clean.csv
│   ├── senior_population_clean.csv
│   └── cms_facilities_clean.csv
├── normalized/                         # Canonical-schema tables
│   ├── demographics_normalized.csv
│   └── facilities_normalized.csv
├── output/                             # Unified analytical tables
│   ├── county_supply_unified.csv
│   └── region_panel_unified.csv
├── reference/                          # Documentation artifacts
│   ├── MAPPING_REFERENCE.md
│   └── unit_specifications.csv
└── logs/
    └── unification.log
```

See also `data/README.md` for a one-page layout summary.

---

## Quick start

Run from **project root** (`senior-living-demand-predictor/`):

```bash
# Default: use project data/raw/ cache, write all files under data_unification/data/
python -m data_unification.run

# Re-download and re-clean from sources
python -m data_unification.run --refresh

# One-time: copy legacy files from old data/unified/ location
python -m data_unification.run --migrate-legacy
```

After a successful run, verify:

```bash
# Windows PowerShell
Get-ChildItem data_unification\data\output
Get-Content data_unification\data\reference\MAPPING_REFERENCE.md -Head 20
```

---

## Module reference

| Module | Responsibility |
|--------|----------------|
| `schemas.py` | `UNIFIED_REGION_PANEL_COLUMNS`, dataclasses, `validate_*_schema()` |
| `mappings.py` | `PEP_TO_CANONICAL`, `CMS_TO_CANONICAL`, `JOIN_KEYS`, `UNIT_SPECS` |
| `rules.py` | `standardize_geography()`, `standardize_demographic_units()`, `standardize_facility_units()`, `standardize_categoricals()` |
| `normalizers.py` | `normalize_pep_demographics()`, `normalize_senior_demographics()`, `merge_demographics_sources()`, `normalize_facility_records()` |
| `unify.py` | `build_geography_lookup()`, `transform_facilities_to_county_supply()`, `build_unified_region_panel()`, `unify_all()` |
| `io.py` | Save/load cleaned inputs, write outputs, migrate legacy paths |
| `paths.py` | `FILES`, `ensure_data_dirs()` |
| `run.py` | Orchestrates clean → normalize → unify → write |

### Programmatic usage

```python
from data_unification.unify import unify_all
import pandas as pd

pep = pd.read_csv("data_unification/data/input/pep_county_years_clean.csv")
senior = pd.read_csv("data_unification/data/input/senior_population_clean.csv")
cms = pd.read_csv("data_unification/data/input/cms_facilities_clean.csv")

result = unify_all(pep, senior, cms)
panel = result["unified_region_panel"]
```

---

## Canonical schemas

### Geography (all tables)

| Column | Format |
|--------|--------|
| `county_fips` | 5-digit zero-padded string (`"01001"`) |
| `state_abbr` | USPS 2-letter uppercase (`"AL"`) |
| `county_name` | Display name from Census/CMS |
| `county_name_norm` | Uppercase, suffix-stripped for joins |

### Demographics (`demographics_normalized.csv`)

| Column | Unit | Description |
|--------|------|-------------|
| `year` | int | Calendar year |
| `total_population` | persons (int) | PEP county total |
| `pop_65_plus` | persons (int) | ACS or scaled estimate |
| `pct_pop_65_plus` | proportion 0–1 | `pop_65_plus / total_population` |

### Facilities (`facilities_normalized.csv`)

| Column | Unit | Description |
|--------|------|-------------|
| `ccn` | string | CMS certification number |
| `certified_beds` | beds (int) | Licensed bed count |
| `avg_residents` | persons (float) | Average daily residents |
| `overall_rating` | 1–5 | CMS star rating |
| `zip_code` | 5-digit string | Normalized ZIP |

### Unified region panel (`region_panel_unified.csv`)

| Column | Unit | Description |
|--------|------|-------------|
| `total_population`, `pop_65_plus` | persons | Demographics |
| `facility_count`, `certified_beds` | count, beds | Supply (latest-year snapshot) |
| `beds_per_1000_seniors` | rate | Supply intensity |
| `penetration_rate` | ratio | Residents / 65+ population |
| `occupancy_rate` | ratio | Residents / certified beds |
| `pop_65_growth_yoy`, `total_pop_growth_yoy` | proportion | Year-over-year change |

Full column order: `schemas.UNIFIED_REGION_PANEL_COLUMNS`.

---

## Transformation rules

### Geography (`rules.standardize_geography`)

- Pad `county_fips` to 5 characters
- Uppercase and validate `state_abbr` against USPS codes (+ DC, PR)
- Build `county_name_norm` via `normalize_county_name()` (strips County, Parish, etc.)

### Demographic units (`rules.standardize_demographic_units`)

- Cast populations to non-negative integers
- Compute `pct_pop_65_plus` clipped to [0, 1]

### Facility units (`rules.standardize_facility_units`)

- `certified_beds` → integer
- `avg_residents` capped at 105% of beds
- `occupancy_rate` = residents / beds, clipped [0, 1]

### Categoricals (`rules.standardize_categoricals`)

- `overall_rating` mapped to integers 1–5; invalid → null
- `zip_code` reduced to 5 digits

### Demographic merge (`normalizers.merge_demographics_sources`)

When only one ACS year exists per county:

1. Take latest senior (65+) snapshot per county
2. Scale `pop_65_plus` across PEP years using total population growth ratio
3. Preserve `total_population` from PEP for each county-year

### Facility → county join (`unify.transform_facilities_to_county_supply`)

- **Join keys:** `state_abbr` + `county_name_norm`
- **Aggregate:** sum beds/residents, count facilities, mean rating
- Unmatched facilities logged as warning (county name / FIPS mismatch)

---

## Source mappings

Defined in `mappings.py` and exported to `data/reference/MAPPING_REFERENCE.md` on each run.

| Source | Target schema | Key fields |
|--------|---------------|------------|
| Census PEP | Demographics | `county_fips`, `year`, `total_population` |
| Census ACS / fallback | Demographics | `county_fips`, `pop_65_plus` |
| CMS Provider Info | Facilities | `ccn`, `certified_beds`, `state_abbr`, `county_name_norm` |

### Join keys

| Name | Keys | Purpose |
|------|------|---------|
| `facility_to_geography` | `state_abbr`, `county_name_norm` | Attach FIPS to CMS rows |
| `demographics_to_geography` | `county_fips` | County-level demographics |
| `supply_to_panel` | `county_fips`, `year` | Merge supply into panel |
| `pep_to_senior` | `county_fips`, `year` | Align senior estimates |

---

## Unification logic

```
Cleaned PEP ──────┐
Cleaned Senior ───┼──► normalize ──► merge demographics
                  │                           │
Cleaned CMS ──────┘                           ▼
         │                          geography lookup
         └──► normalize facilities ──► county supply
                                           │
                                           ▼
                              unified region panel (county × year)
```

`unify_all(pep, senior, facilities)` returns:

```python
{
    "demographics_normalized": DataFrame,
    "facilities_normalized": DataFrame,
    "county_supply": DataFrame,
    "unified_region_panel": DataFrame,
}
```

---

## Configuration

### Project-wide (`config/settings.yaml`)

- `paths.unified_dir` → `data_unification/data/output`
- `cleaning.*` — thresholds passed to `src/clean/` before normalization

### Task-local (`data_unification/config.yaml`)

Documents relative paths under this folder; primary path constants are in `paths.py`.

---

## Outputs

| File | Rows (typical) | Description |
|------|----------------|-------------|
| `data/input/*.csv` | 15.7k / 3.1k / 14.7k | Cleaned inputs |
| `data/normalized/demographics_normalized.csv` | ~15,720 | County-year demographics |
| `data/normalized/facilities_normalized.csv` | ~14,690 | Facility-level canonical |
| `data/output/county_supply_unified.csv` | ~2,786 | Aggregated supply |
| `data/output/region_panel_unified.csv` | ~15,720 | **Primary unified panel** |
| `data/reference/unit_specifications.csv` | ~12 | Field unit reference |
| `data/logs/unification.log` | — | Timestamped run log |

---

## Integration with the project

| Consumer | Usage |
|----------|--------|
| `src/pipeline/run.py` | Step 7 calls `unify_all()`, writes to `data_unification/data/` and `data/processed/` |
| `src/transform/normalize.py` | Re-exports `unify` functions for backward compatibility |
| `src/transform/schema.py` | Re-exports canonical schemas from `data_unification.schemas` |
| `unified_dataset_pipeline/` | Next task: builds modeling-ready CSV from these outputs |

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| `FileNotFoundError` for raw CSVs | Run `python -m src.pipeline.run` once or `data_unification.run --refresh` |
| Many facilities unmatched to FIPS | Review `logs/unification.log`; add aliases in `src/clean/facilities.py` |
| Empty `pop_65_plus` in panel | Re-run after latest `normalizers.py` fix; use `--refresh` |
| `CENSUS_API_KEY` missing | Optional; fallback uses state aging rates × PEP |

---

## Submission checklist

- [ ] `data_unification/` source code (all `.py` files)
- [ ] `data_unification/data/input/` — three cleaned CSVs
- [ ] `data_unification/data/normalized/` — two normalized CSVs
- [ ] `data_unification/data/output/` — supply + region panel
- [ ] `data_unification/data/reference/` — mapping doc + unit specs
- [ ] This README
- [ ] Brief note: ~463 CMS facilities may not match county FIPS (expected MVP limitation)

---

## Related tasks

| Task folder | Relationship |
|-------------|--------------|
| `src/ingest/`, `src/clean/` | **Upstream** — provides cleaned inputs |
| `unified_dataset_pipeline/` | **Downstream** — applies this design in a tested modeling pipeline |
