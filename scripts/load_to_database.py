"""Create the tables in Supabase (or any Postgres) and fill them.

    python scripts/load_to_database.py                 # demo data, both institutions
    python scripts/load_to_database.py --only school   # only the school tables
    python scripts/load_to_database.py --empty         # empty tables, ready for a real school

Reads the connection string from .streamlit/secrets.toml:

    [connections.sql]
    url = "postgresql://postgres.xxxx:PASSWORD@aws-0-ap-south-1.pooler.supabase.com:5432/postgres"

WARNING: existing tables with the same names are replaced.
"""
from __future__ import annotations

import argparse

import pandas as pd
from sqlalchemy import create_engine, text

from _common import DATE_COLS, TEXT_COLS, pick, secrets, tables

INDEXES = ["student_id", "date"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=["school", "coaching"])
    ap.add_argument("--empty", action="store_true", help="create the tables with no rows")
    args = ap.parse_args()

    url = secrets().get("connections", {}).get("sql", {}).get("url")
    if not url:
        raise SystemExit("Add [connections.sql] url = \"postgresql://...\" to .streamlit/secrets.toml")
    engine = create_engine(url)

    with engine.begin() as cx:
        cx.execute(text("select 1"))
    print("Connected.")

    for name, df in pick(tables(), args.only).items():
        df = df.copy()
        for c in df.columns:
            if c in DATE_COLS:
                df[c] = pd.to_datetime(df[c], errors="coerce").dt.date
            elif c in TEXT_COLS:
                df[c] = df[c].fillna("").astype(str)
        if args.empty:
            df = df.head(0)
        with engine.begin() as cx:
            df.to_sql(name, cx, if_exists="replace", index=False, chunksize=5000, method="multi")
            for col in INDEXES:
                if col in df.columns:
                    cx.execute(text(f'create index if not exists "ix_{name}_{col}" on "{name}" ("{col}")'))
        print(f"  {name:28s} {len(df):>7,} rows")
    print("Done. Set backend = \"postgres\" in secrets.toml and run: streamlit run app.py")


if __name__ == "__main__":
    main()
