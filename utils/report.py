"""AI report: collects the institution's key numbers and asks Claude to write them up.

The numbers are worked out here, in Python, from the same functions every other page
uses, so the report always agrees with the dashboard. Claude only writes the words
around them, in a fixed format.
"""
from __future__ import annotations

import datetime as dt
import json

import pandas as pd
import streamlit as st

from utils import data, ui

MODEL = "claude-opus-5-5"
SECTIONS_EN = ["Summary", "Fees and dues", "Attendance", "Exam results",
               "Admissions and enquiries", "Top 5 actions this week", "Watch list"]


def api_key() -> str | None:
    try:
        key = st.secrets.get("ANTHROPIC_API_KEY")
    except Exception:  # no secrets.toml at all
        key = None
    return key or None


# ---------------------------------------------------------------------------
# Facts: every number the report may use, already in Indian format
# ---------------------------------------------------------------------------

def _pct(x: float) -> str:
    return f"{x:.1f}%"


def facts(k: str, on: dt.date, extra: tuple = ()) -> dict:
    i = data.info(k)
    unit, units = i["unit"].lower(), i["units"].lower()
    ts = pd.Timestamp(on)
    f: dict = {
        "institution": i["name"],
        "type": "school" if k == "school" else "coaching centre",
        "place": i["place"],
        "report_date": ui.fdate(on),
        "unit_name": f"{unit} (plural: {units})",
    }

    # Students
    stu = data.students_as_of(k, on)
    new_adm = data.new_admissions(k, on)
    f["students"] = {"total": len(stu), f"number_of_{units.replace(' ', '_')}": int(stu["label"].nunique()),
                     f"new_admissions_since_1_{on:%b}": len(new_adm)}

    # Fees
    per = data.period_summary(k, on, extra)
    sd = data.student_dues(k, on, extra)
    d = data.dues(k, on, extra)
    p = data.payments(k, on, extra)
    od = d[d.balance > 0]
    ageing = od.groupby("age_bucket").balance.sum()
    by_unit = (sd.groupby("label").agg(pending=("pending", "sum"), students=("student_id", "count"))
               .sort_values("pending", ascending=False).head(5))
    month = p[p.date >= ts.replace(day=1)]
    last_month_start = (ts.replace(day=1) - pd.offsets.MonthBegin(1))
    last_month = p[(p.date >= last_month_start) & (p.date < ts.replace(day=1))]
    modes = (p[p.date > ts - pd.Timedelta(days=90)].groupby("mode").amount.sum())
    f["fees"] = {
        "current_period": per["period"],
        "due_this_period": ui.inr(per["expected"]),
        "collected_this_period": ui.inr(per["collected"]),
        "collected_percent_this_period": f"{per['pct']:.0f}%",
        "total_pending_now": ui.inr(int(sd.pending.sum())),
        "students_with_pending_dues": len(sd),
        "pending_by_age": {b: ui.inr(int(ageing.get(b, 0))) for b in ["0 to 30 days", "31 to 60 days", "Over 60 days"]},
        "students_overdue_more_than_60_days": int((sd.days > 60).sum()),
        f"top_5_{units.replace(' ', '_')}_by_pending": {lbl: f"{ui.inr(r.pending)} from {r.students} students"
                                                       for lbl, r in by_unit.iterrows()},
        f"collected_in_{on:%b}_so_far": ui.inr(int(month.amount.sum())),
        f"collected_in_{last_month_start:%b}": ui.inr(int(last_month.amount.sum())),
        "payment_modes_last_90_days": {m: ui.inr(int(v)) for m, v in modes.sort_values(ascending=False).items()},
    }

    # Attendance
    att = data.attendance(k, on)
    if len(att):
        day = data.last_day(k, on)
        recent = att[att.date > ts - pd.Timedelta(days=30)]
        prev = att[(att.date <= ts - pd.Timedelta(days=30)) & (att.date > ts - pd.Timedelta(days=60))]
        by_lbl = (recent.groupby("label").present.mean() * 100).sort_values()
        st_rate = recent.groupby("student_id").present.mean() * 100
        f["attendance"] = {
            "last_working_day": ui.fdate(day),
            "attendance_on_last_working_day": _pct(att[att.date == day].present.mean() * 100),
            "average_last_30_days": _pct(recent.present.mean() * 100),
            "average_previous_30_days": _pct(prev.present.mean() * 100) if len(prev) else "no data",
            f"{units}_below_85_percent_last_30_days": {lbl: _pct(v) for lbl, v in by_lbl[by_lbl < 85].items()},
            f"best_{unit}_last_30_days": f"{by_lbl.index[-1]} ({_pct(by_lbl.iloc[-1])})",
            "students_below_75_percent_last_30_days": int((st_rate < 75).sum()),
        }

    # Exams
    ex = data.exams(k, on)
    if len(ex):
        if k == "school":
            order = [e for e in ["FA1", "FA2", "SA1", "FA3", "FA4", "SA2"] if e in ex.exam.unique()]
            latest, first = order[-1], order[0]
            cur = ex[ex.exam == latest]
            hm = cur.groupby(["group", "subject"]).pct.mean()
            f["exams"] = {
                "exams_held_so_far": order,
                "latest_exam": latest,
                "overall_average_by_exam": {e: _pct(ex[ex.exam == e].pct.mean()) for e in order},
                "class_average_latest_exam": {g: _pct(v) for g, v in
                                              cur.groupby("group").pct.mean().reindex(data.group_order(k)).dropna().items()},
                "subject_average_latest_exam": {s: _pct(v) for s, v in cur.groupby("subject").pct.mean().sort_values().items()},
                "weakest_class_subject_spots": {f"{g} {s}": _pct(v) for (g, s), v in hm.sort_values().head(4).items()},
                "students_below_40_percent_latest_exam": int((cur.groupby("student_id").pct.mean() < 40).sum()),
            }
            if latest != first:
                st_avg = ex[ex.exam.isin([first, latest])].groupby(["student_id", "exam"]).pct.mean().unstack()
                imp = (st_avg[latest] - st_avg[first]).dropna()
                f["exams"][f"change_{first}_to_{latest}"] = {
                    "average_change_points": f"{imp.mean():+.1f}",
                    "students_improved": int((imp > 0).sum()),
                    "students_dropped_more_than_10_points": int((imp < -10).sum()),
                }
        else:
            last_tests = sorted(ex.test_no.unique())[-4:]
            rec = ex[ex.test_no.isin(last_tests)]
            first_half = ex[ex.test_no.isin(sorted(ex.test_no.unique())[:4])]
            f["exams"] = {
                "weekly_tests_held": int(ex.test_no.nunique()),
                "latest_test_date": ui.fdate(ex.test_date.max()),
                "average_last_4_tests": _pct(rec.pct.mean()),
                "average_first_4_tests": _pct(first_half.pct.mean()),
                "batch_average_last_4_tests": {b: _pct(v) for b, v in rec.groupby("batch").pct.mean().sort_values().items()},
                "subject_average_last_4_tests": {s: _pct(v) for s, v in rec.groupby("subject").pct.mean().sort_values().items()},
                "students_below_40_percent_last_4_tests": int((rec.groupby("student_id").pct.mean() < 40).sum()),
            }

    # Enquiries
    e = data.enquiries(k, on)
    if len(e):
        e = e.assign(visited=e.visited.astype(bool))
        adm = e.status == "Admitted"
        open_ = e.status.isin(["New", "Follow-up", "Visited"])
        src = e.groupby("source").agg(n=("enquiry_id", "count"), a=("status", lambda s: (s == "Admitted").sum()))
        due = e[open_ & e.next_followup.notna() & (e.next_followup <= ts)]
        f["admissions"] = {
            "enquiries_since": ui.fdate(e.date.min()),
            "enquiries_total": len(e),
            "visited": int(e.visited.sum()),
            "admitted": int(adm.sum()),
            "conversion": f"{adm.mean() * 100:.0f}%",
            f"enquiries_in_{on:%b}": int((e.date >= ts.replace(day=1)).sum()),
            "open_enquiries": int(open_.sum()),
            "follow_ups_due_today_or_overdue": len(due),
            "by_source": {s: f"{r.n} enquiries, {r.a} admitted ({r.a / r.n * 100:.0f}%)"
                          for s, r in src.sort_values("n", ascending=False).iterrows()},
        }
    return f


# ---------------------------------------------------------------------------
# Prompt
# ---------------------------------------------------------------------------

SYSTEM = """You write the monthly management report for the owner of an Indian school or coaching centre.
The reader is busy, not technical, and reads on a phone. They will judge the whole product by how clear,
calm and useful this report is.

You get a JSON block of facts worked out from the institution's records. Use only those facts.
Never invent a number, a name, a cause or a comparison that is not in the facts. If something is
missing, leave it out rather than guess. You may add or subtract two given numbers, but do not
compute new percentages. Copy money exactly as given (Indian format, for example ₹1,25,000) and
write dates like 16 Dec 2026.

Write in Markdown, in exactly this structure and order, with these headings:

# {institution}: management report
_{report date} · {type}, {place}_

## Summary
Three bullets: the single most important thing about money, about students (attendance and results
together), and about admissions. One line each, each with its key number in bold.

## Fees and dues
## Attendance
## Exam results
## Admissions and enquiries
For each of these four: 2 to 4 short bullets. Lead with the main number in bold, then what it means.
Name the specific classes, batches, subjects or sources that need attention.

## Top 5 actions this week
A numbered list of exactly five concrete actions, most valuable first. Each one: what to do, for which
group, who should do it (owner, principal, accountant, class teacher, front office, counsellor), and the
number that makes it worth doing. Practical things an Indian school office can do this week, such as
calling parents, WhatsApp reminders, extra classes or a parents meeting.

## Watch list
Two or three bullets on risks that are not urgent yet but will be if nothing changes.

Style: plain everyday English (or the language asked for), short sentences, no jargon such as KPI,
metric or cohort, no emojis, no tables, no closing remarks or sign-off. Be direct and balanced: mention
what is going well, not only problems. Stay under 450 words."""

LANGS = {
    "English": "Write the report in English.",
    "తెలుగు (Telugu)": (
        "Write the whole report in simple, everyday Telugu, the way a school owner in Telangana speaks. "
        "Translate the headings into Telugu too. Keep numbers, ₹ amounts, dates, class and batch names, "
        "and subject names as given in the facts. Common English words like fees, attendance, exam and "
        "batch may stay in English where Telugu speakers normally use them."),
}


def messages(f: dict, lang: str) -> list[dict]:
    return [{"role": "user", "content": (
        f"<facts>\n{json.dumps(f, ensure_ascii=False, indent=1)}\n</facts>\n\n{LANGS[lang]}")}]
