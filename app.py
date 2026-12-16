"""Rishabh.Data School Demo: entry point (page config, sidebar, navigation)."""
import datetime as dt

import streamlit as st

from utils import backend, data

st.set_page_config(
    page_title="Rishabh.Data School Demo",
    page_icon="📊",
    layout="centered",
    initial_sidebar_state="auto",
)

# Defaults live in session_state so every page reads the same values.
# A link like ...streamlit.app/?inst=coaching opens straight on the coaching centre.
_q = st.query_params.get("inst")
if _q in data.INSTITUTIONS and _q != st.session_state.get("_inst_param"):
    st.session_state["institution"] = _q
    st.session_state["_inst_param"] = _q
if st.session_state.get("institution") not in data.visible_institutions():
    st.session_state["institution"] = data.visible_institutions()[0]
# ...?asof=2026-10-31 opens the app as it stood on that date.
_a = st.query_params.get("asof")
if _a and _a != st.session_state.get("_asof_param"):
    st.session_state["_asof_param"] = _a
    try:
        _d = dt.date.fromisoformat(_a)
        st.session_state["as_of"] = min(max(_d, data.MIN_AS_OF), data.DEFAULT_AS_OF)
    except ValueError:
        pass
st.session_state.setdefault("as_of", data.DEFAULT_AS_OF)

pages = {
    "For the owner": [
        st.Page("pages/1_owner_dashboard.py", title="Owner dashboard", icon=":material/dashboard:", default=True),
        st.Page("pages/2_student_lookup.py", title="Student lookup", icon=":material/person_search:"),
        st.Page("pages/3_fees_and_dues.py", title="Fees and dues", icon=":material/currency_rupee:"),
        st.Page("pages/4_attendance.py", title="Attendance", icon=":material/event_available:"),
        st.Page("pages/5_exam_results.py", title="Exam results", icon=":material/school:"),
        st.Page("pages/6_admissions.py", title="Admissions and enquiries", icon=":material/campaign:"),
        st.Page("pages/10_ai_report.py", title="AI report", icon=":material/auto_awesome:"),
    ],
    "For the office": [
        st.Page("pages/7_data_entry.py", title="Data entry", icon=":material/edit_note:"),
    ],
    "Rishabh.Data": [
        st.Page("pages/8_about.py", title="About Rishabh.Data", icon=":material/info:"),
        st.Page("pages/9_health_check.py", title="Free health check-up", icon=":material/health_and_safety:"),
        st.Page("pages/11_health_report.py", title="Health Check report", icon=":material/assignment:"),
    ],
}

with st.sidebar:
    st.markdown("### Rishabh.Data")
    st.caption("Registers to results.")
    if len(data.visible_institutions()) > 1:
        st.radio(
            "Institution",
            options=data.visible_institutions(),
            format_func=lambda k: data.INSTITUTIONS[k]["label"],
            key="institution",
        )
    st.date_input(
        "As of",
        min_value=data.MIN_AS_OF,
        max_value=data.DEFAULT_AS_OF,
        format="DD/MM/YYYY",
        key="as_of",
        help="See the numbers as they stood on an earlier date.",
    )
    if backend.kind() == "csv":
        st.caption("All data is made up for this demo.")
    else:
        st.caption(f"Data source: {backend.label()}")

nav = st.navigation(pages)
nav.run()
