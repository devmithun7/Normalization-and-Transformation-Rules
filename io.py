"""Read/write helpers for task-local data folders."""

from __future__ import annotations

import logging
import shutil
from pathlib import Path

import pandas as pd

from data_unification.paths import FILES, ensure_data_dirs, output_paths

logger = logging.getLogger(__name__)


def save_cleaned_inputs(
    pep_df: pd.DataFrame,
    senior_df: pd.DataFrame,
    facilities_df: pd.DataFrame,
) -> None:
    """Persist cleaned tables to data/input/ for audit and re-runs."""
    ensure_data_dirs()
    pep_df.to_csv(FILES["pep_clean"], index=False)
    senior_df.to_csv(FILES["senior_clean"], index=False)
    facilities_df.to_csv(FILES["cms_clean"], index=False)
    logger.info(
        "Saved cleaned inputs to %s (%d + %d + %d rows)",
        FILES["pep_clean"].parent.name,
        len(pep_df),
        len(senior_df),
        len(facilities_df),
    )


def load_cleaned_inputs() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame] | None:
    """Load cleaned inputs from data/input/ if all three files exist."""
    if not all(FILES[k].exists() for k in ("pep_clean", "senior_clean", "cms_clean")):
        return None
    pep = pd.read_csv(FILES["pep_clean"])
    senior = pd.read_csv(FILES["senior_clean"])
    facilities = pd.read_csv(FILES["cms_clean"])
    logger.info("Loaded cleaned inputs from %s", FILES["pep_clean"].parent)
    return pep, senior, facilities


def write_unification_outputs(outputs: dict[str, pd.DataFrame]) -> dict[str, Path]:
    """Write normalized, output, and reference artifacts under data_unification/data/."""
    ensure_data_dirs()
    written: dict[str, Path] = {}
    for key, path in output_paths().items():
        outputs[key].to_csv(path, index=False)
        written[key] = path
        try:
            rel = path.relative_to(path.parents[2])
        except ValueError:
            rel = path.name
        logger.info("Wrote %s (%d rows)", rel, len(outputs[key]))
    return written


def write_reference_docs() -> None:
    from data_unification.mappings import CMS_TO_CANONICAL, JOIN_KEYS, PEP_TO_CANONICAL
    from data_unification.rules import unit_spec_summary

    ensure_data_dirs()
    unit_spec_summary().to_csv(FILES["unit_specs"], index=False)
    lines = [
        "# Unification mapping reference",
        "",
        "## Folder layout",
        "",
        "| Folder | Contents |",
        "|--------|----------|",
        "| `data/input/` | Cleaned PEP, senior, CMS tables |",
        "| `data/normalized/` | Canonical-schema demographics & facilities |",
        "| `data/output/` | County supply & unified region panel |",
        "| `data/reference/` | This file + unit specifications |",
        "| `data/logs/` | Task run log |",
        "",
        "## Join keys",
        *[f"- **{k}**: `{v}`" for k, v in JOIN_KEYS.items()],
        "",
        "## PEP → canonical",
        *[f"- `{k}` → `{v}`" for k, v in PEP_TO_CANONICAL.items()],
        "",
        "## CMS → canonical",
        *[f"- `{k}` → `{v}`" for k, v in CMS_TO_CANONICAL.items()],
    ]
    FILES["mapping_ref"].write_text("\n".join(lines), encoding="utf-8")
    logger.info("Wrote reference docs to %s", FILES["mapping_ref"].parent.name)


def migrate_legacy_unified_dir(legacy_dir: Path) -> int:
    """Copy files from old data/unified/ into task folders. Returns files copied."""
    if not legacy_dir.is_dir():
        return 0
    ensure_data_dirs()
    mapping = {
        "demographics_normalized.csv": FILES["demographics_normalized"],
        "facilities_normalized.csv": FILES["facilities_normalized"],
        "county_supply_unified.csv": FILES["county_supply"],
        "region_panel_unified.csv": FILES["region_panel"],
        "unit_specifications.csv": FILES["unit_specs"],
        "MAPPING_REFERENCE.md": FILES["mapping_ref"],
    }
    copied = 0
    for src_name, dest in mapping.items():
        src = legacy_dir / src_name
        if src.exists():
            shutil.copy2(src, dest)
            copied += 1
    return copied
