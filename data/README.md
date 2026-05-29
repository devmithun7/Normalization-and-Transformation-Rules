# Data Unification — Data Files

All CSV and reference artifacts for the **data unification** task.  
Full documentation: [../README.md](../README.md)

## Layout

| Folder | Files | Description |
|--------|-------|-------------|
| `input/` | `pep_county_years_clean.csv`, `senior_population_clean.csv`, `cms_facilities_clean.csv` | Cleaned inputs from ingest + clean |
| `normalized/` | `demographics_normalized.csv`, `facilities_normalized.csv` | Canonical-schema tables |
| `output/` | `county_supply_unified.csv`, `region_panel_unified.csv` | Unified analytical outputs |
| `reference/` | `MAPPING_REFERENCE.md`, `unit_specifications.csv` | Join keys, column maps, units |
| `logs/` | `unification.log` | Run log |

## Regenerate

```bash
python -m data_unification.run
```
