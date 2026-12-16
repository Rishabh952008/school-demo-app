"""Create one tab per table in a Google Sheet and fill it.

    python scripts/load_to_sheets.py                 # demo data, both institutions
    python scripts/load_to_sheets.py --only school   # only the school tabs
    python scripts/load_to_sheets.py --empty         # header rows only, ready for a real school

Needs [gsheets] in .streamlit/secrets.toml (see SETUP_DATA_SOURCES.md) and the sheet shared
with the service account's email as Editor.

WARNING: existing tabs with the same names are cleared.
Tip: the school attendance tab has about 82,000 rows. That is fine for Google Sheets
(limit 10 million cells) but takes a minute to upload.
"""
from __future__ import annotations

import argparse
import time

import gspread
from google.oauth2.service_account import Credentials

from _common import pick, secrets, tables

CHUNK = 10_000


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=["school", "coaching"])
    ap.add_argument("--empty", action="store_true", help="write header rows only")
    args = ap.parse_args()

    cfg = secrets().get("gsheets")
    if not cfg:
        raise SystemExit("Add [gsheets] to .streamlit/secrets.toml first (see SETUP_DATA_SOURCES.md).")
    creds = Credentials.from_service_account_info(
        dict(cfg["service_account"]),
        scopes=["https://www.googleapis.com/auth/spreadsheets", "https://www.googleapis.com/auth/drive"],
    )
    sh = gspread.authorize(creds).open_by_url(cfg["spreadsheet_url"])
    print(f"Opened: {sh.title}")
    existing = {ws.title: ws for ws in sh.worksheets()}

    for name, df in pick(tables(), args.only).items():
        if args.empty:
            df = df.head(0)
        values = df.fillna("").astype(str).values.tolist()
        rows, cols = len(values) + 1, max(len(df.columns), 1)
        ws = existing.get(name)
        if ws is None:
            ws = sh.add_worksheet(title=name, rows=rows, cols=cols)
        else:
            ws.clear()
            ws.resize(rows=rows, cols=cols)
        ws.update([list(df.columns)], "A1", value_input_option="RAW")
        for i in range(0, len(values), CHUNK):
            ws.update(values[i:i + CHUNK], f"A{i + 2}", value_input_option="RAW")
            time.sleep(1.1)  # stay under Google's write quota
        print(f"  {name:28s} {len(values):>7,} rows")

    # Remove the default empty first tab if it is still there
    if "Sheet1" in existing and len(sh.worksheets()) > 1:
        sh.del_worksheet(existing["Sheet1"])
    print("Done. Set backend = \"sheets\" in secrets.toml and run: streamlit run app.py")


if __name__ == "__main__":
    main()
