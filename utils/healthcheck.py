"""Data Health Check: looks at a school's own Excel/CSV files and finds data problems.

Everything here is plain Python rules, so the score is the same every time for the same files.
Claude (utils/report.py style) only writes the report around these findings.
"""
from __future__ import annotations

import datetime as dt
import io
import re

import numpy as np
import pandas as pd
import streamlit as st

AREAS = ["Complete", "Correct", "No duplicates", "Consistent"]
AREA_HELP = {
    "Complete": "Important details filled in (phone numbers, names, dates, amounts)",
    "Correct": "Values that make sense (valid mobile numbers, real dates, sensible amounts)",
    "No duplicates": "Each student, receipt or row recorded once",
    "Consistent": "Same thing written the same way (class names, spellings, spaces)",
}

_KIND = [
    ("phone", r"phone|mobile|contact|whatsapp|cell"),
    ("id", r"(^|_)(id|adm(ission)?_?no|roll_?no|receipt_?no|reg(istration)?_?no|sr_?no|receipt)($|_)"),
    ("date", r"date|dob|birth|joined|joining|admitted"),
    ("amount", r"amount|fee|paid|balance|total|rupees|(^|_)rs($|_)"),
    ("name", r"name"),
    ("class", r"class|section|batch|grade|standard|course"),
]


def column_kind(col: str) -> str | None:
    c = re.sub(r"[\s.\-/]+", "_", str(col).strip().lower()).strip("_")
    for kind, pat in _KIND:
        if re.search(pat, c):
            if kind == "amount" and re.search(r"type|mode|head|item|category|name", c):
                continue
            return kind
    return None


def read_files(files) -> dict[str, pd.DataFrame]:
    """Uploaded files -> {"file.xlsx / Sheet1": DataFrame}. Everything read as text first."""
    out: dict[str, pd.DataFrame] = {}
    for f in files:
        name = getattr(f, "name", "file")
        raw = f.getvalue() if hasattr(f, "getvalue") else f.read()
        if name.lower().endswith((".xlsx", ".xlsm", ".xls")):
            sheets = pd.read_excel(io.BytesIO(raw), sheet_name=None, dtype=str)
            for sh, df in sheets.items():
                out[f"{name} / {sh}" if len(sheets) > 1 else name] = df
        else:
            for enc in ("utf-8-sig", "cp1252"):
                try:
                    out[name] = pd.read_csv(io.BytesIO(raw), dtype=str, encoding=enc)
                    break
                except UnicodeDecodeError:
                    continue
    return {k: v for k, v in out.items() if len(v.columns)}


def _blank(s: pd.Series) -> pd.Series:
    return s.isna() | s.astype(str).str.strip().isin(["", "-", "NA", "N/A", "na", "nil", "None", "nan", "0"]) \
        if s.name and column_kind(s.name) in ("phone", "name", "id", "class") else \
        s.isna() | s.astype(str).str.strip().isin(["", "-", "NA", "N/A", "na", "nil", "None", "nan"])


def _phone_ok(v: str) -> bool:
    d = re.sub(r"\D", "", str(v))
    if len(d) == 12 and d.startswith("91"):
        d = d[2:]
    elif len(d) == 11 and d.startswith("0"):
        d = d[1:]
    return bool(re.fullmatch(r"[6-9]\d{9}", d)) and len(set(d)) > 2


def _parse_dates(s: pd.Series) -> pd.Series:
    a = pd.to_datetime(s, errors="coerce", dayfirst=True, format="mixed")
    num = pd.to_numeric(s, errors="coerce")  # Excel serial numbers
    serial = (num > 20000) & (num < 60000)
    a = a.where(~serial, pd.to_datetime("1899-12-30") + pd.to_timedelta(num.where(serial), unit="D"))
    return a


def _amount(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s.astype(str).str.replace(r"[₹,\s]|Rs\.?|/-", "", regex=True), errors="coerce")


def _norm(v) -> str:
    return re.sub(r"[^a-z0-9]", "", str(v).lower())


def _norm_class(v) -> str:
    x = re.sub(r"\b(class|std|standard|grade|cls)\b|(?<=\d)(st|nd|rd|th)\b", "", str(v).lower())
    return _norm(x)


@st.cache_data(show_spinner=False, max_entries=50)
def check_table(name: str, df: pd.DataFrame, today: dt.date) -> tuple[list[dict], dict]:
    """Return (issues, profile) for one table. Each issue: area, table, column, problem, count, rows, example."""
    df = df.dropna(how="all", axis=1)
    issues: list[dict] = []
    n = len(df)
    prof = {"table": name, "rows": n, "columns": len(df.columns),
            "column_types": {str(c): column_kind(c) or "other" for c in df.columns}}
    if n == 0:
        return issues, prof

    def add(area, col, problem, mask_or_count, example=None, weight=1.0):
        cnt = int(mask_or_count.sum()) if hasattr(mask_or_count, "sum") else int(mask_or_count)
        if cnt:
            issues.append(dict(area=area, table=name, column=str(col) if col is not None else "",
                               problem=problem, count=cnt, rows=n, pct=round(cnt / n * 100, 1),
                               example=None if example is None else str(example)[:40], weight=weight))

    empty_rows = df.isna().all(axis=1) | df.astype(str).apply(lambda r: r.str.strip().eq("").all(), axis=1)
    add("Complete", None, "completely empty rows", empty_rows)
    df = df[~empty_rows]

    dup_rows = df.duplicated(keep="first")
    add("No duplicates", None, "rows entered twice (exact copies)", dup_rows, weight=1.5)

    cols = {c: column_kind(c) for c in df.columns}
    for c, kind in cols.items():
        s = df[c]
        blank = _blank(s)
        important = kind in ("phone", "name", "id", "date", "amount", "class")
        if blank.any():
            add("Complete", c, "blank", blank, weight=1.5 if important else 0.4)
        v = s[~blank].astype(str)
        if v.empty:
            continue
        if kind == "phone":
            bad = ~v.map(_phone_ok)
            add("Correct", c, "not a valid 10-digit mobile number", bad, v[bad].iloc[0] if bad.any() else None, 1.5)
            digits = v.str.replace(r"\D", "", regex=True).str[-10:]
            shared = digits.duplicated(keep=False) & ~bad
            add("No duplicates", c, "same phone number on more than one row (check if same family or a typo)",
                shared, weight=0.3)
        elif kind == "date":
            d = _parse_dates(v)
            add("Correct", c, "not a readable date", d.isna(), v[d.isna()].iloc[0] if d.isna().any() else None, 1.2)
            fut = d > pd.Timestamp(today) + pd.Timedelta(days=366)
            old = d < pd.Timestamp("1990-01-01")
            add("Correct", c, "date far in the future", fut, v[fut].iloc[0] if fut.any() else None)
            add("Correct", c, "date before 1990", old, v[old].iloc[0] if old.any() else None)
            pat = v.str.replace(r"\d+", "9", regex=True).str.replace(r"[A-Za-z]+", "a", regex=True)
            if pat.nunique() > 1:
                off = pat != pat.mode().iloc[0]
                add("Consistent", c, f"dates typed in {pat.nunique()} different styles",
                    off, v[off].iloc[0] if off.any() else None, 0.6)
        elif kind == "amount":
            a = _amount(v)
            add("Correct", c, "amount is not a number", a.isna(), v[a.isna()].iloc[0] if a.isna().any() else None, 1.2)
            add("Correct", c, "negative amount", a < 0, weight=1.2)
            if (a > 0).sum() > 10:
                hi = a > a.median() * 20
                add("Correct", c, "unusually large amount (possible extra zero)", hi,
                    v[hi].iloc[0] if hi.any() else None)
        elif kind == "id":
            dup = v.str.strip().str.upper().duplicated(keep=False)
            # IDs repeat legitimately in payment/attendance tables, so only flag when most IDs are unique
            if v.nunique() > 0.9 * len(v):
                add("No duplicates", c, "same ID used for more than one row", dup, v[dup].iloc[0] if dup.any() else None, 1.5)
        if kind in ("name", "class") or (kind is None and v.nunique() <= 60):
            spaces = v.ne(v.str.strip()) | v.str.contains(r"\s{2,}")
            add("Consistent", c, "extra spaces", spaces, weight=0.2)
            if kind == "name":
                case = v.str.isupper() | v.str.islower()
                if 0.02 < case.mean() < 0.98:
                    case = case if case.mean() < 0.5 else ~case
                    add("Consistent", c, "mixed capital letters (RAVI KUMAR vs Ravi Kumar)", case, weight=0.2)
            else:
                key = v.map(_norm_class if kind == "class" else _norm)
                groups = v.groupby(key).agg(lambda x: sorted(set(x.str.strip())))
                many = groups[groups.map(len) > 1]
                if len(many):
                    main = v.str.strip().groupby(key).agg(lambda x: x.mode().iloc[0])
                    affected = key.isin(many.index) & (v.str.strip() != key.map(main))
                    ex = " / ".join(many.loc[many.map(len).idxmax()][:3])
                    add("Consistent", c, f"same value spelt differently ({len(many)} cases)", affected, ex, 0.8)

    # Possible duplicate students: same name + same phone (or same name + same class)
    name_c = next((c for c, k in cols.items() if k == "name"), None)
    key_c = next((c for c, k in cols.items() if k == "phone"), None) or next((c for c, k in cols.items() if k == "class"), None)
    if name_c and key_c and df[name_c].nunique() > 0.5 * len(df):
        other = (df[key_c].astype(str).str.replace(r"\D", "", regex=True) if cols[key_c] == "phone"
                 else df[key_c].map(_norm))
        k = df[name_c].map(_norm) + "|" + other
        dup = k.duplicated(keep="first") & ~_blank(df[name_c])
        add("No duplicates", name_c, f"same student entered twice (same name and {key_c})", dup, weight=1.5)
    return issues, prof


def score(issues: list[dict], profiles: list[dict]) -> dict:
    """100 = clean. Each area loses points for the share of rows affected, weighted by how much it matters."""
    total_rows = sum(p["rows"] for p in profiles) or 1
    out = {}
    for area in AREAS:
        loss = 0.0
        for i in issues:
            if i["area"] == area:
                share = i["count"] / max(i["rows"], 1)
                table_weight = i["rows"] / total_rows
                loss += min(share * 100 * i["weight"] * 3, 60) * (0.5 + 0.5 * table_weight)
        out[area] = int(round(max(0, 100 - loss)))
    out["Data"] = int(round(np.mean([out[a] for a in AREAS])))
    return out


RECORD_SCORES = {"Paper registers": 35, "Excel or Google Sheets": 65, "School software": 80, "A mix of these": 50}


def process_score(records: str, pains: list[str], backups: str, one_person: bool) -> int:
    s = RECORD_SCORES.get(records, 50)
    s -= 4 * len(pains)
    s += {"Every week": 10, "Sometimes": 0, "Never": -10}.get(backups, 0)
    s -= 8 if one_person else 0
    return int(max(10, min(100, s)))


def grade(x: int) -> str:
    return "Good" if x >= 80 else "Needs attention" if x >= 60 else "Poor"


@st.cache_data(show_spinner=False)
def sample_files(today: dt.date, seed: int = 7) -> dict[str, pd.DataFrame]:
    """Messy versions of the demo school's own registers, to show what the check finds."""
    from pathlib import Path

    folder = Path(__file__).resolve().parent.parent / "data"
    rng = np.random.default_rng(seed)
    st_ = pd.read_csv(folder / "school_students.csv", dtype=str).head(300)
    stu = pd.DataFrame({
        "Adm No": st_.student_id.str.replace("DV", "", regex=False),
        "Student Name": st_.name,
        "Class": st_.label,
        "Father Name": st_.parent_name,
        "Mobile": st_.parent_phone.astype(str),
        "Date of Joining": pd.to_datetime(st_.admission_date).dt.strftime("%d/%m/%Y"),
    })
    idx = lambda k: rng.choice(len(stu), k, replace=False)  # noqa: E731
    stu.loc[idx(22), "Mobile"] = ""
    for j, i in enumerate(idx(9)):
        stu.loc[i, "Mobile"] = ["98480", "984801234", "1234567890", "9999999999", "040-2456789"][j % 5]
    for k, fn, col in [(14, lambda x: x.str.replace("Class ", "", regex=False), "Class"),
                       (8, lambda x: x.str.upper(), "Class"),
                       (12, lambda x: x.str.upper(), "Student Name"),
                       (6, lambda x: x.astype(str) + "  ", "Student Name")]:
        r = idx(k)
        stu.loc[r, col] = fn(stu.loc[r, col]).values
    for i in idx(10):
        d = pd.to_datetime(stu.loc[i, "Date of Joining"], dayfirst=True)
        stu.loc[i, "Date of Joining"] = d.strftime(rng.choice(["%d-%m-%y", "%d %B %Y", "%Y.%m.%d"]))
    stu.loc[idx(3), "Date of Joining"] = "31/02/2026"
    stu = pd.concat([stu, stu.iloc[idx(7)]], ignore_index=True)
    stu.loc[len(stu) - 3, "Adm No"] = stu.loc[5, "Adm No"]

    pay = pd.read_csv(folder / "school_fee_payments.csv", dtype=str).head(900)
    fee = pd.DataFrame({
        "Receipt No": pay.receipt_no,
        "Date": pd.to_datetime(pay.date).dt.strftime("%d/%m/%Y"),
        "Adm No": pay.student_id.str.replace("DV", "", regex=False),
        "Fee Type": pay["item"].str.split().str[0],
        "Amount": pay.amount.astype(int).astype(str),
        "Mode": pay["mode"],
    })
    i2 = lambda k: rng.choice(len(fee), k, replace=False)  # noqa: E731
    fee.loc[i2(18), "Amount"] = ""
    r = i2(5)
    fee.loc[r, "Amount"] = fee.loc[r, "Amount"].astype(str).values + "0"
    fee.loc[i2(4), "Amount"] = "paid"
    fee.loc[i2(30), "Mode"] = rng.choice(["upi", "Gpay", "CASH", "cash ", "Phone pe"], 30)
    fee.loc[i2(15), "Receipt No"] = ""
    fee = pd.concat([fee, fee.iloc[i2(11)]], ignore_index=True)
    return {"Student register.xlsx": stu, "Fee receipts.xlsx": fee}
