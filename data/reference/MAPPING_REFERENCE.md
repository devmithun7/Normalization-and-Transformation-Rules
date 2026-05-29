# Unification mapping reference

## Folder layout

| Folder | Contents |
|--------|----------|
| `data/input/` | Cleaned PEP, senior, CMS tables |
| `data/normalized/` | Canonical-schema demographics & facilities |
| `data/output/` | County supply & unified region panel |
| `data/reference/` | This file + unit specifications |
| `data/logs/` | Task run log |

## Join keys
- **facility_to_geography**: `['state_abbr', 'county_name_norm']`
- **demographics_to_geography**: `['county_fips']`
- **supply_to_panel**: `['county_fips', 'year']`
- **pep_to_senior**: `['county_fips', 'year']`

## PEP → canonical
- `county_fips` → `county_fips`
- `state_abbr` → `state_abbr`
- `county_name` → `county_name`
- `year` → `year`
- `total_population` → `total_population`

## CMS → canonical
- `ccn` → `ccn`
- `facility_name` → `facility_name`
- `state_abbr` → `state_abbr`
- `county_name` → `county_name`
- `county_name_norm` → `county_name_norm`
- `zip_code` → `zip_code`
- `certified_beds` → `certified_beds`
- `avg_residents` → `avg_residents`
- `overall_rating` → `overall_rating`
- `latitude` → `latitude`
- `longitude` → `longitude`