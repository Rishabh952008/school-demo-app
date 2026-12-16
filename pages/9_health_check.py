import datetime as dt
import re
from urllib.parse import quote

import streamlit as st

from utils import backend, ui

WHATSAPP = "919027961898"

ui.header("Book a free Data Health Check", "30 minutes, free. I look at your registers and show what to fix first.")

st.markdown(
    "Fill this in and I'll call you within a day to fix a time. "
    "No cost, no obligation, and your data stays with you."
)

AREAS = ["Hanamkonda", "Kazipet", "Warangal", "Other"]
SIZES = ["Under 200", "200 to 500", "500 to 1,000", "Over 1,000"]
RECORDS = ["Paper registers", "Excel or Google Sheets", "School software", "A mix of these"]
PAINS = ["Fee dues", "Attendance", "Exam results", "Admissions follow-up", "Finding records quickly"]
SLOTS = ["Weekday morning", "Weekday afternoon", "Saturday", "Any time"]

with st.form("health_check", clear_on_submit=False):
    inst = st.text_input("School or coaching centre name *")
    kind = st.radio("Type", ["School", "Coaching centre"], horizontal=True)
    person = st.text_input("Your name *")
    role = st.radio("Your role", ["Principal", "Owner", "Admin", "Other"], horizontal=True)
    phone = st.text_input("Phone / WhatsApp number *", max_chars=13, placeholder="10-digit mobile number")
    area = st.selectbox("Area", AREAS)
    size = st.radio("Number of students", SIZES, horizontal=True)
    records = st.radio("How are records kept today?", RECORDS)
    pains = st.multiselect("What takes the most time? (tick any)", PAINS)
    slot = st.radio("Best time for the 30-minute visit", SLOTS, horizontal=True)
    sent = st.form_submit_button("Book my free Health Check", type="primary", width="stretch")

if sent:
    digits = re.sub(r"\D", "", phone)[-10:]
    errors = []
    if len(inst.strip()) < 3:
        errors.append("Enter the school or coaching centre name.")
    if len(person.strip()) < 2:
        errors.append("Enter your name.")
    if not re.fullmatch(r"[6-9]\d{9}", digits):
        errors.append("Enter a 10-digit mobile number starting with 6, 7, 8 or 9.")
    if errors:
        for e in errors:
            st.error(e)
        st.stop()

    row = dict(
        request_id=backend.new_id("H"), submitted_at=dt.datetime.now().isoformat(timespec="seconds"),
        institution=inst.strip(), type=kind, contact_name=person.strip(), role=role, phone=digits,
        area=area, students=size, records_today=records, pain_points=", ".join(pains), best_time=slot,
        status="New",
    )
    saved = False
    if backend.leads_target():
        try:
            backend.save_lead(row)
            saved = True
        except Exception as exc:  # still let them send it on WhatsApp
            st.warning(f"Could not save the request ({exc}). Please send it on WhatsApp below.")

    msg = (f"Hi Rishabh, I'd like a free Data Health Check.\n"
           f"{row['institution']} ({kind}), {area}\n"
           f"{row['contact_name']}, {role} · {digits}\n"
           f"Students: {size} · Records: {records}\n"
           f"Needs help with: {row['pain_points'] or 'not sure yet'}\n"
           f"Best time: {slot}")
    if saved:
        st.success(f"Thank you, {row['contact_name']}! Your request is booked. Rishabh will call you on "
                   f"{digits} within a day.", icon=":material/check_circle:")
        st.caption("Want a faster reply? Send it on WhatsApp too:")
    else:
        st.success("Almost done: tap the button below to send your request on WhatsApp.",
                   icon=":material/check_circle:")
    st.link_button("Send on WhatsApp", f"https://wa.me/{WHATSAPP}?text={quote(msg)}", type="primary",
                   icon=":material/chat:", width="stretch")

ui.footer()
