"""Where the data lives: demo CSV files, a Postgres database (Supabase) or a Google Sheet.

Pick one in .streamlit/secrets.toml (on your laptop) or the Secrets box on Streamlit Cloud:

    backend = "csv"        # default: the made-up demo data in data/*.csv (read-only)
    backend = "postgres"   # Supabase or any Postgres, needs [connections.sql]
    backend = "sheets"     # a Google Sheet, needs [gsheets] with a service-account key

Every table has the same name everywhere: the CSV file name without .csv
(school_students, school_fee_payments, coaching_tests, ...). In Postgres it is a
table, in Google Sheets it is a tab (worksheet) with the column names in row 1.
"""
from __future__ import annotations

import datetime as dt
from pathlib import Path

import pandas as pd
import streamlit as st

DATA = Path(__file__).resolve().parent.parent / "data"
LABELS = {"csv": "Demo data (CSV files)", "postgres": "Supabase database", "sheets": "Google Sheet"}

# Columns that must stay text (phone numbers and ids would otherwise lose leading digits or turn into numbers)
TEXT_COLS = {"student_id", "parent_phone", "phone", "receipt_no", "enquiry_id", "section", "next_followup"}
BOOL_COLS = {"visited"}
DATE_COLS = {"date", "admission_date", "due_date", "exam_date", "test_date", "start_date", "next_followup"}


def _secret(key: str, default=None):
    try:
        return st.secrets.get(key, default)
    except Exception:  # no secrets.toml at all
        return default


def kind() -> str:
    k = str(_secret("backend", "csv")).strip().lower()
    return k if k in LABELS else "csv"


def label() -> str:
    return LABELS[kind()]


def writable() -> bool:
    return kind() in ("postgres", "sheets")


# ---------------------------------------------------------------------------
# Type clean-up so every backend gives pages the same DataFrame
# ---------------------------------------------------------------------------

def _clean(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    for c in df.columns:
        if c in BOOL_COLS:
            df[c] = df[c].map(lambda v: str(v).strip().lower() in ("true", "1", "yes", "t"))
        elif c in TEXT_COLS:
            df[c] = df[c].map(lambda v: "" if v is None or (isinstance(v, float) and pd.isna(v)) else str(v).strip())
            df[c] = df[c].str.replace(r"\.0$", "", regex=True)
        elif df[c].dtype == object or pd.api.types.is_string_dtype(df[c]):
            num = pd.to_numeric(df[c].replace("", pd.NA), errors="coerce")
            if num.notna().sum() == df[c].replace("", pd.NA).notna().sum() and num.notna().any():
                df[c] = num
    return df


# ---------------------------------------------------------------------------
# Postgres / Supabase
# ---------------------------------------------------------------------------

def _sql():
    return st.connection("sql", type="sql")


# ---------------------------------------------------------------------------
# Google Sheets
# ---------------------------------------------------------------------------

@st.cache_resource(show_spinner=False)
def _spreadsheet():
    import gspread
    from google.oauth2.service_account import Credentials

    cfg = _secret("gsheets")
    if not cfg:
        raise RuntimeError("backend = 'sheets' but [gsheets] is missing from secrets.toml")
    creds = Credentials.from_service_account_info(
        dict(cfg["service_account"]),
        scopes=["https://www.googleapis.com/auth/spreadsheets", "https://www.googleapis.com/auth/drive"],
    )
    gc = gspread.authorize(creds)
    return gc.open_by_url(cfg["spreadsheet_url"])


# ---------------------------------------------------------------------------
# Public API used by utils/data.py
# ---------------------------------------------------------------------------

@st.cache_data(show_spinner="Loading data…", ttl=600)
def read_table(name: str) -> pd.DataFrame:
    """Read a whole table. Cached for 10 minutes; write_rows() clears the cache."""
    k = kind()
    if k == "postgres":
        df = _sql().query(f'select * from "{name}"', ttl=0)
    elif k == "sheets":
        values = _spreadsheet().worksheet(name).get_all_values()
        df = pd.DataFrame(values[1:], columns=values[0]) if values else pd.DataFrame()
    else:
        df = pd.read_csv(DATA / f"{name}.csv", dtype={c: str for c in TEXT_COLS})
    return _clean(df)


def write_rows(name: str, rows: list[dict]) -> None:
    """Add rows to a table in the connected database or sheet, then refresh every page."""
    k = kind()
    df = pd.DataFrame(rows)
    if k == "postgres":
        for c in df.columns:
            if c in DATE_COLS:
                df[c] = pd.to_datetime(df[c].replace("", None), errors="coerce").dt.date
        conn = _sql()
        with conn.engine.begin() as cx:
            df.to_sql(name, cx, if_exists="append", index=False)
    elif k == "sheets":
        ws = _spreadsheet().worksheet(name)
        header = ws.row_values(1)
        ws.append_rows([[_cell(r.get(h, "")) for h in header] for r in rows], value_input_option="RAW")
    else:
        raise RuntimeError("The demo CSV data is read-only.")
    st.cache_data.clear()  # every page recalculates with the new row


def _cell(v):
    if isinstance(v, (dt.date, dt.datetime, pd.Timestamp)):
        return v.isoformat()[:10]
    if isinstance(v, bool):
        return "TRUE" if v else "FALSE"
    return v


def new_id(prefix: str) -> str:
    """Unique id for a receipt or enquiry entered from the app, e.g. W261216-083015-1234."""
    now = dt.datetime.now()
    return f"{prefix}{now:%y%m%d-%H%M%S}-{now.microsecond // 100:04d}"


# ---------------------------------------------------------------------------
# Health Check requests (leads) — kept apart from school data
# ---------------------------------------------------------------------------
LEADS_TABLE = "health_check_requests"


def leads_target() -> str | None:
    """Where Health Check requests are saved, or None if nowhere is set up.

    1. [connections.leads] url = "postgresql://..."  (your own Supabase; works even when backend = "csv")
    2. otherwise the main Supabase connection, when backend = "postgres"
    3. otherwise a 'health_check_requests' tab in the Google Sheet, when backend = "sheets"
    """
    conns = _secret("connections") or {}
    if "leads" in conns and conns["leads"].get("url"):
        return "leads"
    if kind() == "postgres":
        return "sql"
    if kind() == "sheets":
        return "sheets"
    return None


def save_lead(row: dict) -> None:
    target = leads_target()
    if target is None:
        raise RuntimeError("No place to save requests is set up.")
    if target == "sheets":
        sh = _spreadsheet()
        try:
            ws = sh.worksheet(LEADS_TABLE)
        except Exception:
            ws = sh.add_worksheet(title=LEADS_TABLE, rows=1, cols=len(row))
            ws.append_row(list(row.keys()), value_input_option="RAW")
        header = ws.row_values(1)
        missing = [k for k in row if k not in header]
        if missing:  # new questions added since the tab was made: add their columns
            if ws.col_count < len(header) + len(missing):
                ws.add_cols(len(header) + len(missing) - ws.col_count)
            ws.update([header + missing], "A1", value_input_option="RAW")
            header = header + missing
        ws.append_row([_cell(row.get(h, "")) for h in header], value_input_option="RAW")
        return
    import sqlalchemy as sa

    conn = st.connection(target, type="sql")
    with conn.engine.begin() as cx:
        insp = sa.inspect(cx)
        if insp.has_table(LEADS_TABLE):  # add columns for any new questions, as text
            have = {c["name"] for c in insp.get_columns(LEADS_TABLE)}
            for k in row:
                if k not in have:
                    cx.execute(sa.text(f'ALTER TABLE {LEADS_TABLE} ADD COLUMN "{k}" TEXT'))
        pd.DataFrame([{k: (str(v) if v is not None else None) for k, v in row.items()}]).to_sql(
            LEADS_TABLE, cx, if_exists="append", index=False)


@st.cache_data(ttl=60, show_spinner=False)
def load_leads() -> pd.DataFrame:
    """Saved health check-ups, newest first. Empty if nothing is set up or nothing is saved yet."""
    target = leads_target()
    if target is None:
        return pd.DataFrame()
    if target == "sheets":
        try:
            df = pd.DataFrame(_spreadsheet().worksheet(LEADS_TABLE).get_all_records())
        except Exception:
            return pd.DataFrame()
    else:
        import sqlalchemy as sa

        conn = st.connection(target, type="sql")
        with conn.engine.connect() as cx:
            if not sa.inspect(cx).has_table(LEADS_TABLE):
                return pd.DataFrame()
            df = pd.read_sql(sa.text(f"SELECT * FROM {LEADS_TABLE}"), cx)
    if df.empty or "submitted_at" not in df:
        return df
    return df.sort_values("submitted_at", ascending=False).reset_index(drop=True)
