"""Data Health Check report: check a school's own Excel/CSV files, score them, and have Claude write the report."""
import datetime as dt
import html

import json

import pandas as pd
import streamlit as st

from utils import backend, ui
from utils import checkup as cu
from utils import healthcheck as hc
from utils import report

TODAY = dt.date.today()
S = st.session_state
ui.header("Data Health Check report", "How healthy are this school's records, and what should they fix first?",
          chip=f"For Rishabh.Data · {ui.fdate(TODAY)}")

st.markdown("Fill this in during or after the visit, add their Excel or CSV files, and get a scored report "
            "to share with the owner. Files are checked in memory and are not saved anywhere.")

# --- 0. Start from a free check-up ----------------------------------------
SIZES = ["Under 100", "100 to 300", "300 to 700", "More than 700"]
TO_RECORDS = {"Paper registers only": "Paper registers", "Excel only": "Excel or Google Sheets",
              "Both registers and Excel": "A mix of these", "Software for school / coaching": "School software",
              "Cloud (Google Sheets or an online app)": "Excel or Google Sheets"}
TO_BACKUP = {"Yes, every week": "Every week", "Sometimes": "Sometimes", "No / not sure": "Never"}
TO_PAIN = {"Fee collection": "Fee dues", "Student results": "Exam results", "Parent connect": "Attendance",
           "Admissions and growth": "Admissions follow-up", "Records and systems": "Finding records quickly"}

try:
    leads = backend.load_leads()
except Exception as exc:
    leads = pd.DataFrame()
    st.caption(f"Could not load saved check-ups ({exc}).")


def lead_label(i: int) -> str:
    r = leads.iloc[i]
    when = str(r.get("submitted_at", ""))[:10]
    sc = r.get("score")
    return f"{r.get('institution') or 'No name'} · {r.get('area') or ''} · {when}" + (f" · {sc}/100" if pd.notna(sc) and sc != "" else "")


def fill_from_checkup() -> None:
    i = S.get("hc_lead")
    if i is None:
        S.pop("hc_checkup", None)
        return
    r = leads.iloc[i]
    try:
        a = json.loads(r.get("answers") or "{}")
    except (TypeError, ValueError):
        a = {}
    S["hc_name"] = str(r.get("institution") or a.get("name") or "")
    S["hc_area"] = str(r.get("area") or a.get("city") or "")
    S["hc_kind"] = "School" if a.get("type", r.get("type")) == cu.SCHOOL else "Coaching centre"
    if a.get("students") in SIZES:
        S["hc_size"] = a["students"]
    if a.get("records") in TO_RECORDS:
        S["hc_records"] = TO_RECORDS[a["records"]]
    if a.get("backup") in TO_BACKUP:
        S["hc_backups"] = TO_BACKUP[a["backup"]]
    S["hc_one"] = a.get("keeper") in ("One office person", "I do it myself")
    res = cu.result(a) if a else {"overall": None, "areas": {}}
    lag = cu.lagging(a) if a else {}
    S["hc_pains"] = [TO_PAIN[k] for k, v in lag.items() if v and k in TO_PAIN]
    S["hc_checkup"] = {
        "check_up_date": ui.fdate(pd.to_datetime(r.get("submitted_at")).date()) if r.get("submitted_at") else "",
        "contact": f"{r.get('contact_name') or ''}, {r.get('role') or ''}".strip(", "),
        "type_as_they_said": a.get("type_other") or a.get("type"),
        "years_running": a.get("years"), "students": a.get("students"), "branches": a.get("branches"),
        "courses": a.get("courses"), "board": a.get("board"),
        "check_up_score": res["overall"], "check_up_area_scores": res["areas"],
        "weak_points_they_reported": [g["gap"] for v in lag.values() for g in v],
        "suggested_numbers_to_track": [m["name"] for m in cu.key_metrics(a)] if a else [],
        "pending_fees_they_estimated": a.get("dues_amount") or "not given",
    }
    S["hc_notes"] = (f"From their online check-up on {S['hc_checkup']['check_up_date']}: score "
                     f"{res['overall']}/100. Weak areas: {', '.join(k for k, v in lag.items() if v) or 'none'}.")


if not leads.empty:
    ui.subhead("Start from a free check-up")
    st.selectbox("Pick an institution that did the check-up", range(len(leads)), index=None,
                 format_func=lead_label, key="hc_lead", on_change=fill_from_checkup,
                 placeholder="Choose one to fill in their answers")
    if S.get("hc_checkup"):
        c = S["hc_checkup"]
        st.caption(f"Filled in from the check-up by {c['contact'] or 'them'}: score {c['check_up_score']}/100. "
                   "Their answers and weak points will also go into the report.")
elif backend.leads_target() is None:
    st.caption("Tip: set up Supabase or a Google Sheet for check-up answers, and you can pick a school here "
               "to fill this page in automatically.")

# --- 1. About the institution ---------------------------------------------
ui.subhead("1. About the institution")
c1, c2 = st.columns(2)
name = c1.text_input("Name *", key="hc_name", placeholder="Sri Sai Vidyalaya")
area = c2.text_input("Area", key="hc_area", placeholder="Hanamkonda")
kind = st.radio("Type", ["School", "Coaching centre"], horizontal=True, key="hc_kind")
size = st.radio("Number of students", SIZES, horizontal=True, key="hc_size")
records = st.radio("How are records kept today?", list(hc.RECORD_SCORES), key="hc_records")
backups = st.radio("Is there a backup copy of the records?", ["Every week", "Sometimes", "Never"],
                   horizontal=True, key="hc_backups")
one_person = st.checkbox("Only one person knows where everything is", key="hc_one")
pains = st.multiselect("What takes the most time?",
                       ["Fee dues", "Attendance", "Exam results", "Admissions follow-up", "Finding records quickly",
                        "Reports for management"], key="hc_pains")
notes = st.text_area("What you noticed (optional)", key="hc_notes", height=90,
                     placeholder="e.g. Fee register and Tally totals don't match; attendance only on paper")

# --- 2. Files ---------------------------------------------------------------
ui.subhead("2. Their files (optional)")
files = st.file_uploader("Student list, fee receipts, attendance… Excel or CSV", type=["xlsx", "xls", "csv"],
                         accept_multiple_files=True, key="hc_files")
use_sample = st.toggle("No files? Use sample messy files for a demo", key="hc_sample", value=True)

tables: dict[str, pd.DataFrame] = {}
if files:
    try:
        tables = hc.read_files(files)
    except Exception as exc:
        st.error(f"Could not read a file: {exc}")
elif use_sample:
    tables = hc.sample_files(TODAY)
if tables:
    st.caption("Checking: " + ", ".join(f"{n} ({len(d):,} rows)" for n, d in tables.items()))

# --- 3. Score ---------------------------------------------------------------
issues: list[dict] = []
profiles: list[dict] = []
for tname, df in tables.items():
    i, p = hc.check_table(tname, df, TODAY)
    issues += i
    profiles.append(p)
proc = hc.process_score(records, pains, backups, one_person)
sc = hc.score(issues, profiles) if tables else None
overall = round(0.75 * sc["Data"] + 0.25 * proc) if sc else proc

ui.subhead("3. Score")
ui.metrics([
    ("Overall", f"{overall} / 100", hc.grade(overall), "off"),
    ("Ways of working", f"{proc} / 100", "from the answers above", "off"),
] + ([(a, f"{sc[a]} / 100", hc.AREA_HELP[a].split(" (")[0], "off") for a in hc.AREAS] if sc else []))

if issues:
    top = sorted(issues, key=lambda x: -x["weight"] * x["pct"])
    st.markdown(f"**What the check found** ({len(top)} problems, most important first)")
    st.markdown("<ul class='rd-list'>" + "".join(
        f"<li><b>{html.escape(x['table'].split('.')[0])}"
        f"{' · ' + html.escape(x['column']) if x['column'] else ''}</b>: {html.escape(x['problem'])}, "
        f"{x['count']:,} of {x['rows']:,} rows ({x['pct']:.0f}%)"
        f"{' · e.g. ' + html.escape(x['example']) if x.get('example') and hc.column_kind(x['column']) != 'phone' else ''}</li>"
        for x in top) + "</ul>", unsafe_allow_html=True)
elif tables:
    st.success("No problems found in these files.")
else:
    st.caption("No files added, so the score is from the answers only.")


def facts() -> dict:
    f = {
        "institution": name.strip(), "type": kind.lower(), "area": area.strip() or "not given",
        "report_date": ui.fdate(TODAY), "students": size, "records_kept_in": records,
        "backup_copy": backups, "only_one_person_knows_the_records": one_person,
        "takes_most_time": pains or ["not given"], "visit_notes": notes.strip() or "none",
        "overall_score": overall, "grade": hc.grade(overall),
        "area_scores": ({a: sc[a] for a in hc.AREAS} if sc else {}) | {"Ways of working": proc},
        "how_scores_work": "Overall = 75% file checks + 25% ways of working" if sc else
                           "No files checked: score is from the questionnaire only",
        "files_checked": [{"file": p["table"], "rows": p["rows"], "columns": p["columns"]} for p in profiles],
        "findings": [{k: v for k, v in x.items() if k != "weight" and not (k == "example" and
                      hc.column_kind(x["column"]) == "phone")} for x in
                     sorted(issues, key=lambda x: -x["weight"] * x["pct"])[:15]],
    }
    if use_sample and not files:
        f["note"] = "These are sample files made up for a demo."
    if S.get("hc_checkup"):
        f["their_online_check_up"] = S["hc_checkup"]
    return f


# --- 4. Report --------------------------------------------------------------
ui.subhead("4. Report")
lang = st.segmented_control("Language", list(report.LANGS), default="English", key="hc_lang") or "English"
key = report.api_key()
cache = st.session_state.setdefault("hc_reports", {})
slot = (name, area, kind, size, records, backups, one_person, tuple(pains), notes, lang,
        tuple((n, len(d)) for n, d in tables.items()), overall)

if not key:
    st.info("Add `ANTHROPIC_API_KEY` to the app's secrets to have Claude write the report. "
            "See the AI report section in SETUP_DATA_SOURCES.md.")
else:
    go = st.button("Write the Health Check report" if slot not in cache else "Write it again", type="primary",
                   icon=":material/auto_awesome:", width="stretch", disabled=len(name.strip()) < 2)
    if len(name.strip()) < 2:
        st.caption("Enter the institution's name first.")
    if go:
        out = report.write(report.HEALTH_SYSTEM, report.health_messages(facts(), lang), key, "hc_usage")
        if out:
            cache[slot] = out
            st.rerun()
    elif slot in cache:
        with st.container(border=True):
            st.markdown(report.small_headings(cache[slot]))

    if slot in cache:
        fname = "".join(ch if ch.isalnum() else "_" for ch in name.strip())[:40] + f"_Health_Check_{TODAY:%Y-%m-%d}"
        st.download_button("Download for printing or PDF (.html)",
                           report.to_html(cache[slot], f"Data Health Check: {name.strip()}").encode("utf-8"),
                           file_name=fname + ".html", mime="text/html", icon=":material/print:",
                           type="primary", width="stretch")
        st.download_button("Download as text (.md)", cache[slot].encode("utf-8"), file_name=fname + ".md",
                           mime="text/markdown", icon=":material/download:", width="stretch")
        st.caption("Open the .html file and use Print, then Save as PDF, to send it on WhatsApp. "
                   "Written by Claude (Anthropic) from the checks above. Read it before sharing.")
        report.usage_caption("hc_usage")

with st.expander("What Claude gets to read"):
    st.json(facts(), expanded=False)

ui.footer()
