#!/usr/bin/env python3
"""
Standalone entry point for the data unification task.

All data files are written under data_unification/data/:
  input/       — cleaned PEP, senior, CMS
  normalized/  — canonical demographics & facilities
  output/      — county supply & unified region panel
  reference/   — mappings and unit specifications
  logs/        — run log
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
from pathlib import Path

import pandas as pd
import yaml

TASK_ROOT = Path(__file__).resolve().parent
ROOT = TASK_ROOT.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.clean.demographics import clean_pep_county_years, clean_senior_population
from src.clean.facilities import clean_facilities
from src.ingest.census import fetch_acs_senior_population, fetch_pep_county_population
from src.ingest.cms_facilities import fetch_provider_info

from data_unification.io import (
    load_cleaned_inputs,
    migrate_legacy_unified_dir,
    save_cleaned_inputs,
    write_reference_docs,
    write_unification_outputs,
)
from data_unification.paths import FILES, ensure_data_dirs
from data_unification.unify import unify_all

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("data_unification")


def _setup_task_logging() -> None:
    ensure_data_dirs()
    fh = logging.FileHandler(FILES["unification_log"], encoding="utf-8")
    fh.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s"))
    logging.getLogger().addHandler(fh)


def load_project_config(path: Path) -> dict:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def _load_and_clean_inputs(
    cfg: dict,
    *,
    from_cache: bool,
    use_cms_api: bool,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Load from task input/ or project raw + clean; save to data/input/."""
    if from_cache:
        cached = load_cleaned_inputs()
        if cached is not None:
            return cached

    project_raw = ROOT / cfg["paths"]["raw_dir"]
    clean_cfg = cfg.get("cleaning", {})
    census_cfg = cfg["data_sources"]["census"]
    cms_cfg = cfg["data_sources"]["cms"]
    api_key = os.environ.get(census_cfg["api_key_env"])

    if from_cache and (project_raw / "census_pep_county_years.csv").exists():
        logger.info("Loading PEP from project %s", project_raw)
        pep_df = pd.read_csv(project_raw / "census_pep_county_years.csv")
    else:
        pep_df = fetch_pep_county_population(census_cfg["pep_county_totals_url"], project_raw)

    pep_cfg = clean_cfg.get("pep", {})
    pep_df, _ = clean_pep_county_years(
        pep_df,
        min_population=pep_cfg.get("min_population", 1),
        pop_growth_bounds=tuple(pep_cfg.get("pop_growth_bounds", [-0.05, 0.15])),
        winsorize_quantiles=tuple(pep_cfg.get("winsorize_quantiles", [0.01, 0.99])),
    )

    if from_cache and (project_raw / "census_acs_senior_population.csv").exists():
        logger.info("Loading senior pop from project %s", project_raw)
        senior_df = pd.read_csv(project_raw / "census_acs_senior_population.csv")
    else:
        senior_df = fetch_acs_senior_population(
            api_key=api_key,
            acs_year=census_cfg["acs_year"],
            acs_dataset=census_cfg["acs_dataset"],
            raw_dir=project_raw,
            pep_df=pep_df,
        )

    senior_cfg = clean_cfg.get("senior", {})
    senior_df, _ = clean_senior_population(
        senior_df,
        pep_df=pep_df,
        max_pct_65_plus=senior_cfg.get("max_pct_65_plus", 0.40),
    )

    if from_cache and (project_raw / "cms_nursing_home_providers.csv").exists():
        logger.info("Loading CMS from project %s", project_raw)
        facilities = pd.read_csv(project_raw / "cms_nursing_home_providers.csv")
    else:
        facilities = fetch_provider_info(
            csv_url=cms_cfg["provider_info_csv_url"],
            api_base=cms_cfg["api_base"],
            dataset_id=cms_cfg["provider_info_dataset_id"],
            raw_dir=project_raw,
            prefer_api=use_cms_api,
        )

    fac_cfg = clean_cfg.get("facilities", {})
    facilities, _ = clean_facilities(
        facilities,
        min_certified_beds=fac_cfg.get("min_certified_beds", 1),
        max_certified_beds=fac_cfg.get("max_certified_beds", 2000),
        rating_min=fac_cfg.get("rating_min", 1),
        rating_max=fac_cfg.get("rating_max", 5),
        lat_bounds=tuple(fac_cfg.get("lat_bounds", [17.0, 72.0])),
        lon_bounds=tuple(fac_cfg.get("lon_bounds", [-180.0, -65.0])),
        winsorize_quantiles=tuple(fac_cfg.get("winsorize_quantiles", [0.01, 0.99])),
    )

    save_cleaned_inputs(pep_df, senior_df, facilities)
    return pep_df, senior_df, facilities


def run_unification(
    config_path: Path | None = None,
    *,
    from_cache: bool = True,
    use_cms_api: bool = False,
) -> dict[str, pd.DataFrame]:
    """Clean inputs → normalize → unify; write all artifacts under data_unification/data/."""
    config_path = config_path or ROOT / "config" / "settings.yaml"
    cfg = load_project_config(config_path)
    ensure_data_dirs()
    _setup_task_logging()

    pep_df, senior_df, facilities = _load_and_clean_inputs(
        cfg, from_cache=from_cache, use_cms_api=use_cms_api
    )

    logger.info("=== Applying normalization and unification rules ===")
    outputs = unify_all(pep_df, senior_df, facilities)
    write_unification_outputs(outputs)
    write_reference_docs()

    logger.info("Unification complete. All data under %s", TASK_ROOT / "data")
    return outputs


def main() -> None:
    parser = argparse.ArgumentParser(description="Normalize and unify demographic + facility data")
    parser.add_argument("--config", type=Path, default=None, help="Project settings.yaml")
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="Re-download / re-clean instead of using cached input/",
    )
    parser.add_argument("--use-cms-api", action="store_true")
    parser.add_argument(
        "--migrate-legacy",
        action="store_true",
        help="Copy files from old data/unified/ into task data/ folders",
    )
    args = parser.parse_args()

    if args.migrate_legacy:
        n = migrate_legacy_unified_dir(ROOT / "data" / "unified")
        logger.info("Migrated %d files from data/unified/ → data_unification/data/", n)
        return

    run_unification(
        args.config,
        from_cache=not args.refresh,
        use_cms_api=args.use_cms_api,
    )


if __name__ == "__main__":
    main()
