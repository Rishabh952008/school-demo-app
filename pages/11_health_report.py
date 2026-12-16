"""Data Health Check report: check a school's own Excel/CSV files, score them, and have Claude write the report."""
import datetime as dt
import html

import pandas as pd
import streamlit as st

from utils import healthcheck as hc
from utils import report, ui

TODAY = dt.date.today()
ui.header("Data Health Check report", "How healthy are this school's records, and what should they fix first?",
          chip=f"For Rishabh.Data · {ui.fdate(TODAY)}")

st.markdown("Fill this in during or after the visit, add their Excel or CSV files, and get a scored report "
            "to share with the owner. Files are checked in memory and are not saved anywhere.")

# --- 1. About the institution ---------------------------------------------
ui.subhead("1. About the institution")
c1, c2 = st.columns(2)
name = c1.text_input("Name *", key="hc_name", placeholder="Sri Sai Vidyalaya")
area = c2.text_input("Area", key="hc_area", placeholder="Hanamkonda")
kind = st.radio("Type", ["School", "Coaching centre"], horizontal=True, key="hc_kind")
size = st.radio("Number of students", ["Under 200", "200 to 500", "500 to 1,000", "Over 1,000"],
                horizontal=True, key="hc_size")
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
