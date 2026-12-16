"""AI report: collects the institution's key numbers and asks Claude to write them up.

The numbers are worked out here, in Python, from the same functions every other page
uses, so the report always agrees with the dashboard. Claude only writes the words
around them, in a fixed format.
"""
from __future__ import annotations

import datetime as dt
import json
import re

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


# ---------------------------------------------------------------------------
# Calling Claude (shared by the AI report and the Health Check report)
# ---------------------------------------------------------------------------

def small_headings(md: str) -> str:
    """Phone-sized headings on screen (# becomes ###, ## becomes ####). Downloads keep the original."""
    return re.sub(r"^(#{1,2}) ", lambda m: "#" * (len(m.group(1)) + 2) + " ", md, flags=re.M)


def _chain(first, rest):
    if first:
        yield first
    yield from rest


def write(system: str, msgs: list[dict], key: str, usage_key: str) -> str | None:
    """Stream Claude's report into the page. Returns the full text, or None after showing an error."""
    import anthropic

    client = anthropic.Anthropic(api_key=key, max_retries=2, timeout=180)
    try:
        with st.container(border=True):
            with client.beta.messages.stream(
                model=MODEL,
                max_tokens=16000,
                thinking={"type": "adaptive"},
                output_config={"effort": "medium"},
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",  # if Claude declines, the API retries on another Claude model
                system=system,
                messages=msgs,
            ) as stream:
                with st.spinner("Claude is reading the numbers…"):
                    first = next(iter(stream.text_stream), "")
                text = st.write_stream(_chain(first, stream.text_stream))
                msg = stream.get_final_message()
    except anthropic.AuthenticationError:
        st.error("The Anthropic API key was not accepted. Check `ANTHROPIC_API_KEY` in the secrets.")
        return None
    except anthropic.PermissionDeniedError:
        st.error("This API key is not allowed to use this model. Check the key's workspace in the Anthropic Console.")
        return None
    except anthropic.RateLimitError:
        st.error("Too many requests just now. Wait a minute and try again.")
        return None
    except anthropic.BadRequestError as e:
        st.error("Your Anthropic credit balance is too low. Add credits in the Anthropic Console."
                 if "credit" in str(e).lower() else f"The request was refused: {e.message}")
        return None
    except anthropic.APIStatusError as e:
        st.error(f"Claude is busy or unavailable right now (error {e.status_code}). Try again in a minute.")
        return None
    except anthropic.APIConnectionError:
        st.error("Could not reach Claude. Check the internet connection and try again.")
        return None

    if msg.stop_reason == "refusal":
        st.warning("Claude declined to write this report. Try again.")
        return None
    if msg.stop_reason == "max_tokens":
        st.caption("The report was cut short.")
    st.session_state[usage_key] = (msg.usage.input_tokens, msg.usage.output_tokens)
    return text if isinstance(text, str) else "".join(text)


def usage_caption(usage_key: str) -> None:
    if (u := st.session_state.get(usage_key)):
        cost = (u[0] * 4 + u[1] * 20) / 1e6
        st.caption(f"Last report used {u[0]:,} input and {u[1]:,} output tokens (about ${cost:.2f}).")


def to_html(md: str, title: str) -> str:
    """A branded, printable HTML page (open it and use Print > Save as PDF)."""
    import html as _h

    import markdown

    body = markdown.markdown(md, extensions=["sane_lists"])
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{_h.escape(title)}</title>
<style>
body{{font-family:"Noto Sans","Noto Sans Telugu","Segoe UI",Arial,sans-serif;color:#1f2937;max-width:760px;
  margin:0 auto;padding:28px 22px;line-height:1.55;font-size:15px}}
.brand{{display:flex;align-items:baseline;gap:10px;border-bottom:3px solid {ui.ACCENT};padding-bottom:8px;margin-bottom:18px}}
.brand b{{font-size:20px;color:{ui.NAVY}}} .brand b span{{color:{ui.ACCENT}}} .brand i{{color:#64748b;font-style:normal}}
h1{{color:{ui.NAVY};font-size:24px;line-height:1.25;margin:.2em 0}}
h2{{color:{ui.NAVY};font-size:17px;margin:1.4em 0 .4em;padding-bottom:4px;border-bottom:1px solid #e2e8f0}}
strong{{color:{ui.NAVY}}} li{{margin:.25em 0}}
.foot{{margin-top:28px;padding-top:10px;border-top:1px solid #e2e8f0;color:#64748b;font-size:12.5px}}
@media print{{body{{padding:0}} h2{{break-after:avoid}}}}
</style></head><body>
<div class="brand"><b>Rishabh<span>.</span>Data</b><i>Registers to results.</i></div>
{body}
<div class="foot">Rishabh.Data, Warangal · WhatsApp +91 90279 61898</div>
</body></html>"""


# ---------------------------------------------------------------------------
# Data Health Check report (for a school or coaching centre that is not using the app yet)
# ---------------------------------------------------------------------------

HEALTH_SYSTEM = """You are writing a Data Health Check report that Rishabh.Data, a small data consultancy in Warangal,
hands to the owner or principal of an Indian school or coaching centre after looking at their records.
The reader is busy and not technical, and reads on a phone or a printout. The report should leave them
feeling that their records were looked at carefully, that the problems are clear and fixable, and that
Rishabh.Data knows what to do next. It must never make them feel embarrassed or blamed.

You get a JSON block of facts: details about the institution, answers to a short questionnaire, notes from
the visit, a score worked out by fixed rules, and a list of findings from checking their own files.
If a `their_online_check_up` block is present, it holds the owner's own answers from the free online
check-up they did earlier: use its weak points alongside the file findings in "What we found", mention
the numbers it suggests tracking in "How Rishabh.Data can help", and refer to it as "your check-up answers".
Use only those facts. Never invent a number, a rupee amount, a time saving, a cause, or a problem that is not
in the facts. Quote counts as "22 of 307 students (7%)". Write dates like 16 Dec 2026. Do not change the
scores. If no files were checked, say the score is based on the questionnaire only and that a file check
gives the full picture.

Write in Markdown, in exactly this structure and order, with these headings:

# Data Health Check: {institution}
_{report date} · {type}, {area} · prepared by Rishabh.Data_

## Your score
First line: **{overall score} / 100: {grade}**, then one plain sentence on what that means.
Then one bullet per area score given (Complete, Correct, No duplicates, Consistent, Ways of working) with
its score and a few words on why.

## What we found
4 to 6 bullets, most important first. Each with the count, which file and column, and one short example
where an example is given. Start with one bullet on something that is already good.

## What this means day to day
3 bullets on practical effects of the findings for this institution, for example fee reminders that cannot
reach parents, totals that do not match, or time lost searching registers. Qualitative only, no made-up figures.

## Fix first
A numbered list of exactly five fixes, most valuable first. Each one: what to do, who in the office
should do it, and how long it takes: Quick (one day), One week, or One month.

## How Rishabh.Data can help
Three short bullets, tied to what was found: a one-time clean-up of the existing registers, one simple
phone dashboard for fees, attendance and results, and WhatsApp fee reminders that reach the right parent.
No prices, no promises of exact results.

## Next step
One line inviting them to a 30-minute follow-up on WhatsApp +91 90279 61898.

Style: plain everyday English (or the language asked for), short sentences, warm and professional, no
jargon such as data quality, KPI, schema or dataset (say "records", "registers", "files"), no emojis, no
tables, no sign-off. Stay under 500 words."""


def health_messages(f: dict, lang: str) -> list[dict]:
    return [{"role": "user", "content": (
        f"<facts>\n{json.dumps(f, ensure_ascii=False, indent=1)}\n</facts>\n\n{LANGS[lang]}")}]
