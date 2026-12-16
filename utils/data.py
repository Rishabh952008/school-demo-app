"""Cached data loaders and shared calculations.

Every page uses these functions, so a number (for example pending dues) is
calculated in one place and agrees across pages.
"""
from __future__ import annotations

import datetime as dt
from pathlib import Path

import pandas as pd
import streamlit as st

from utils import backend

DATA = Path(__file__).resolve().parent.parent / "data"
if backend.kind() == "csv":
    # The demo story is told as of 16 Dec 2026.
    DEFAULT_AS_OF = dt.date(2026, 12, 16)
    MIN_AS_OF = dt.date(2026, 7, 1)
else:
    # A real school: today, and up to a year back.
    DEFAULT_AS_OF = dt.date.today()
    MIN_AS_OF = DEFAULT_AS_OF - dt.timedelta(days=365)

INSTITUTIONS = {
    "school": dict(
        label="Demo Vidyalaya, Hanamkonda (School)",
        name="Demo Vidyalaya", short="Demo Vidyalaya", place="Hanamkonda",
        name_te="డెమో విద్యాలయ", unit="Class", units="Classes", group_col="group",
    ),
    "coaching": dict(
        label="Demo Coaching Academy, Kazipet (Coaching)",
        name="Demo Coaching Academy", short="Demo Coaching Academy", place="Kazipet",
        name_te="డెమో కోచింగ్ అకాడమీ", unit="Batch", units="Batches", group_col="group",
    ),
}


def _apply_secrets() -> None:
    """Optional overrides in secrets.toml for a real deployment:

        institutions = ["school"]        # show only these (default: both)
        [school]                         # or [coaching]
        name = "Sri Sai Vidyalaya"
        place = "Hanamkonda"
        name_te = "శ్రీ సాయి విద్యాలయ"
    """
    for key, cfg in INSTITUTIONS.items():
        over = backend._secret(key) or {}
        for f in ("name", "place", "name_te"):
            if f in over:
                cfg[f] = str(over[f])
        kind_word = "School" if key == "school" else "Coaching"
        cfg["label"] = f"{cfg['name']}, {cfg['place']} ({kind_word})"


_apply_secrets()


def visible_institutions() -> list[str]:
    show = backend._secret("institutions")
    keys = [k for k in (list(show) if show else INSTITUTIONS) if k in INSTITUTIONS]
    return keys or list(INSTITUTIONS)


# ---------------------------------------------------------------------------
# Session helpers
# ---------------------------------------------------------------------------

def inst() -> str:
    k = st.session_state.get("institution", visible_institutions()[0])
    return k if k in visible_institutions() else visible_institutions()[0]


def info(key: str | None = None) -> dict:
    return INSTITUTIONS[key or inst()]


def as_of() -> dt.date:
    return st.session_state.get("as_of", DEFAULT_AS_OF)


def _extras(kind: str, key: str) -> list[dict]:
    return st.session_state.setdefault(f"extra_{kind}", {}).setdefault(key, [])


def extra_payments_key(key: str) -> tuple:
    """Payments added on the Data entry page, as a hashable cache key."""
    return tuple(tuple(sorted(p.items())) for p in _extras("payments", key))


def add_payment(key: str, row: dict) -> None:
    _extras("payments", key).append(row)


def add_enquiry(key: str, row: dict) -> None:
    _extras("enquiries", key).append(row)


# ---------------------------------------------------------------------------
# Raw loaders (cached once per server)
# ---------------------------------------------------------------------------

@st.cache_data(show_spinner=False)
def _csv(name: str, dates: tuple[str, ...] = ()) -> pd.DataFrame:
    """One table from the active data source (CSV, Supabase or Google Sheet), with dates parsed."""
    df = backend.read_table(name)
    for c in dates:
        df[c] = pd.to_datetime(df[c], errors="coerce")
    return df


def students(key: str) -> pd.DataFrame:
    df = _csv(f"{key}_students", ("admission_date",))
    return df


@st.cache_data(show_spinner=False)
def students_as_of(key: str, on: dt.date) -> pd.DataFrame:
    df = students(key)
    df = df[df.admission_date <= pd.Timestamp(on)].copy()
    df["section"] = df["section"].fillna("")
    return df


def group_order(key: str) -> list[str]:
    s = students(key)
    return s.drop_duplicates("group").sort_values("group_order")["group"].tolist()


def label_order(key: str) -> list[str]:
    s = students(key)
    return s.drop_duplicates("label").sort_values(["group_order", "label"])["label"].tolist()


# ---------------------------------------------------------------------------
# Fees
# ---------------------------------------------------------------------------

def _payments_base(key: str) -> pd.DataFrame:
    return _csv(f"{key}_fee_payments", ("date",))


@st.cache_data(show_spinner=False)
def payments(key: str, on: dt.date, extra: tuple = ()) -> pd.DataFrame:
    """All receipts up to the As-of date, including ones added on the Data entry page."""
    df = _payments_base(key)
    if extra:
        add = pd.DataFrame([dict(p) for p in extra])
        add["date"] = pd.to_datetime(add["date"])
        df = pd.concat([df, add], ignore_index=True)
    df = df[df.date <= pd.Timestamp(on)].copy()
    s = students(key)[["student_id", "name", "label", "group", "group_order"]]
    return df.merge(s, on="student_id", how="left").sort_values("date", ascending=False)


@st.cache_data(show_spinner=False)
def dues(key: str, on: dt.date, extra: tuple = ()) -> pd.DataFrame:
    """One row per fee item that has fallen due by the As-of date, with amount paid and balance."""
    sched = _csv(f"{key}_fee_schedule", ("due_date",))
    sched = sched[sched.due_date <= pd.Timestamp(on)]
    paid = payments(key, on, extra).groupby(["student_id", "item"], as_index=False).amount.sum()
    paid = paid.rename(columns={"amount": "paid"})
    df = sched.merge(paid, on=["student_id", "item"], how="left")
    df["paid"] = df["paid"].fillna(0).astype(int)
    df["balance"] = (df["amount"] - df["paid"]).clip(lower=0).astype(int)
    df["days_overdue"] = (pd.Timestamp(on) - df["due_date"]).dt.days
    df["age_bucket"] = pd.cut(df["days_overdue"], [-1, 30, 60, 10_000],
                              labels=["0 to 30 days", "31 to 60 days", "Over 60 days"])
    s = students(key)[["student_id", "name", "label", "group", "group_order", "section",
                       "parent_name", "parent_phone"]]
    return df.merge(s, on="student_id", how="left")


@st.cache_data(show_spinner=False)
def student_dues(key: str, on: dt.date, extra: tuple = ()) -> pd.DataFrame:
    """One row per student with a pending balance, sorted by amount."""
    d = dues(key, on, extra)
    d = d[d.balance > 0]
    g = d.sort_values("due_date").groupby("student_id").agg(
        name=("name", "first"), label=("label", "first"), group=("group", "first"),
        group_order=("group_order", "first"), parent_name=("parent_name", "first"),
        parent_phone=("parent_phone", "first"), pending=("balance", "sum"),
        since=("due_date", "min"), items=("item", lambda x: ", ".join(x)),
    ).reset_index()
    g["days"] = (pd.Timestamp(on) - g["since"]).dt.days
    return g.sort_values("pending", ascending=False)


def current_period(key: str, on: dt.date) -> str:
    if key == "school":
        if on >= dt.date(2027, 1, 15):
            return "Term 3"
        return "Term 2" if on >= dt.date(2026, 10, 15) else "Term 1"
    q = {1: "Jan–Mar", 2: "Jan–Mar", 3: "Jan–Mar", 4: "Apr–Jun", 5: "Apr–Jun", 6: "Apr–Jun",
         7: "Jul–Sep", 8: "Jul–Sep", 9: "Jul–Sep", 10: "Oct–Dec", 11: "Oct–Dec", 12: "Oct–Dec"}[on.month]
    return q


def period_summary(key: str, on: dt.date, extra: tuple = ()) -> dict:
    d = dues(key, on, extra)
    cur = d[d.period == current_period(key, on)]
    expected, collected = int(cur.amount.sum()), int(cur.paid.sum())
    return dict(period=current_period(key, on), expected=expected, collected=collected,
                pct=(collected / expected * 100) if expected else 0.0)


# ---------------------------------------------------------------------------
# Attendance
# ---------------------------------------------------------------------------

@st.cache_data(show_spinner=False)
def attendance(key: str, on: dt.date) -> pd.DataFrame:
    a = _csv(f"{key}_attendance", ("date",))
    a = a[a.date <= pd.Timestamp(on)]
    s = students(key)[["student_id", "label", "group", "group_order"]]
    return a.merge(s, on="student_id", how="left")


def last_day(key: str, on: dt.date) -> pd.Timestamp | None:
    a = attendance(key, on)
    return a.date.max() if len(a) else None


@st.cache_data(show_spinner=False)
def student_attendance(key: str, on: dt.date) -> pd.DataFrame:
    a = attendance(key, on)
    g = a.groupby("student_id").present.agg(["sum", "count"]).reset_index()
    g["pct"] = g["sum"] / g["count"] * 100
    return g.rename(columns={"sum": "present_days", "count": "school_days"})


# ---------------------------------------------------------------------------
# Exams and tests
# ---------------------------------------------------------------------------

@st.cache_data(show_spinner=False)
def exams(key: str, on: dt.date) -> pd.DataFrame:
    if key == "school":
        e = _csv("school_exams", ("exam_date",))
        e = e[e.exam_date <= pd.Timestamp(on)].copy()
        e["pct"] = e.marks / e.max_marks * 100
    else:
        e = _csv("coaching_tests", ("test_date",))
        e = e[e.test_date <= pd.Timestamp(on)].copy()
        e["pct"] = e.score / e.max_marks * 100
    s = students(key)[["student_id", "name", "label", "group", "group_order", "parent_phone"]]
    return e.merge(s, on="student_id", how="left")


# ---------------------------------------------------------------------------
# Enquiries
# ---------------------------------------------------------------------------

def enquiries(key: str, on: dt.date) -> pd.DataFrame:
    e = _csv(f"{key}_enquiries", ("date", "next_followup"))
    extra = _extras("enquiries", key)
    if extra:
        add = pd.DataFrame(extra)
        add["date"] = pd.to_datetime(add["date"])
        add["next_followup"] = pd.to_datetime(add["next_followup"])
        e = pd.concat([e, add], ignore_index=True)
    return e[e.date <= pd.Timestamp(on)].copy()


def new_admissions(key: str, on: dt.date) -> pd.DataFrame:
    s = students(key)
    start = pd.Timestamp(on.replace(day=1))
    return s[(s.admission_date >= start) & (s.admission_date <= pd.Timestamp(on))]


def batches() -> pd.DataFrame:
    return _csv("coaching_batches")


def fee_structure() -> pd.DataFrame:
    return _csv("school_fee_structure")
