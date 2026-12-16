"""Shared helpers for the loader scripts: read secrets.toml and the demo CSVs."""
from __future__ import annotations

import sys
import tomllib
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
SECRETS = ROOT / ".streamlit" / "secrets.toml"
TEXT_COLS = {"student_id", "parent_phone", "phone", "receipt_no", "enquiry_id", "section", "next_followup"}
DATE_COLS = {"date", "admission_date", "due_date", "exam_date", "test_date", "start_date", "next_followup"}


def secrets() -> dict:
    if not SECRETS.exists():
        sys.exit(f"Missing {SECRETS}. Copy .streamlit/secrets.example.toml to secrets.toml and fill it in.")
    with open(SECRETS, "rb") as f:
        return tomllib.load(f)


def tables() -> dict[str, pd.DataFrame]:
    """Every demo CSV as text-safe DataFrames, keyed by table name."""
    out = {}
    for p in sorted(DATA.glob("*.csv")):
        out[p.stem] = pd.read_csv(p, dtype={c: str for c in TEXT_COLS})
    return out


def pick(all_tables: dict, only: str | None) -> dict:
    if only:
        return {k: v for k, v in all_tables.items() if k.startswith(only + "_")}
    return all_tables
