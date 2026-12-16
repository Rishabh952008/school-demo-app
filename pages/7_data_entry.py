import datetime as dt
import re

import pandas as pd
import streamlit as st

from utils import backend, data, ui

k, on = data.inst(), data.as_of()
i = data.info()
ui.header("Data entry", "How would my office staff enter a fee payment?")
who = "school's" if k == "school" else "centre's"
LIVE = backend.writable()
if LIVE:
    st.success(f"Connected to the {who} {backend.label()}. Entries are saved there and every page updates "
               "straight away.", icon=":material/cloud_done:")
else:
    st.info(f"In this demo, entries are kept only in this browser session. In the real version they are saved "
            f"to the {who} own Supabase database or Google Sheet, and every page updates straight away.",
            icon=":material/info:")

tab_fee, tab_enq = st.tabs(["Fee payment", "New enquiry"])

# ---------------------------------------------------------------------------
with tab_fee:
    stu = data.students_as_of(k, on).sort_values(["group_order", "label", "name"])
    sd = data.student_dues(k, on, data.extra_payments_key(k)).set_index("student_id")
    only_due = st.toggle("Show only students with pending fees", value=True, key=f"de_only_{k}")
    pool = stu[stu.student_id.isin(sd.index)] if only_due else stu
    sid = st.selectbox(
        "Student (type to search)", pool.student_id.tolist(), key=f"de_stu_{k}",
        format_func=lambda s: f"{pool.set_index('student_id').at[s, 'name']} · {pool.set_index('student_id').at[s, 'label']} · {s}",
    )
    d = data.dues(k, on, data.extra_payments_key(k))
    open_items = d[(d.student_id == sid) & (d.balance > 0)].sort_values("due_date")
    bal = int(open_items.balance.sum())
    st.markdown(f"**Pending now:** {ui.inr(bal)}" + (
        "  \n" + "; ".join(f"{r.item}: {ui.inr(r.balance)}" for r in open_items.itertuples()) if bal else ""))

    with st.form(f"fee_form_{k}", clear_on_submit=True):
        items = open_items["item"].tolist()
        item = st.selectbox("Paying for", items or ["Nothing pending"], disabled=not items)
        amount = st.number_input("Amount (₹)", min_value=0, step=500,
                                 value=int(open_items.balance.iloc[0]) if items else 0)
        mode = st.radio("Mode", ["Cash", "UPI", "Cheque"], horizontal=True)
        pdate = st.date_input("Date", value=on, min_value=on - dt.timedelta(days=30), max_value=on,
                              format="DD/MM/YYYY")
        ok = st.form_submit_button("Save payment", type="primary", width="stretch", disabled=not items)

    if ok:
        due_left = int(open_items.set_index("item").at[item, "balance"]) if items else 0
        if amount <= 0:
            st.error("Enter an amount above ₹0.")
        elif amount > due_left:
            st.error(f"Amount is more than the pending {ui.inr(due_left)} for {item}.")
        else:
            row = dict(date=pdate.isoformat(), student_id=sid, item=item, amount=int(amount), mode=mode)
            if LIVE:
                rno = backend.new_id("W")
                try:
                    backend.write_rows(f"{k}_fee_payments", [dict(receipt_no=rno, **row)])
                except Exception as exc:  # show the reason instead of a crash
                    st.error(f"Could not save to the {backend.label()}: {exc}")
                    st.stop()
            else:
                n = len(st.session_state.get("extra_payments", {}).get(k, [])) + 1
                rno = f"NEW{n:03d}"
                data.add_payment(k, dict(receipt_no=rno, **row))
            new_bal = int(data.dues(k, on, data.extra_payments_key(k)).query("student_id == @sid").balance.sum())
            if LIVE:
                st.session_state.setdefault(f"de_saved_{k}", []).append(rno)
            st.session_state[f"de_msg_{k}"] = (f"Saved receipt {rno}: {ui.inr(amount)} by {mode} for "
                                               f"{stu.set_index('student_id').at[sid, 'name']} ({item}). "
                                               f"Balance now **{ui.inr(new_bal)}**.")
            st.rerun()

    if msg := st.session_state.pop(f"de_msg_{k}", None):
        st.success(msg, icon=":material/check_circle:")

    added = st.session_state.get("extra_payments", {}).get(k, [])
    if added:
        ui.subhead("Entered in this session")
        a = pd.DataFrame(added)
        names = data.students(k).set_index("student_id").name
        ui.table(pd.DataFrame({"Receipt": a.receipt_no, "Student": a.student_id.map(names),
                               "Amount": a.amount.map(ui.inr), "Mode": a["mode"]}))
        st.caption("These payments already show on the dashboard, student lookup and fees pages.")
    if LIVE and st.session_state.get(f"de_saved_{k}"):
        ui.subhead("Saved in this session")
        st.caption(", ".join(st.session_state[f"de_saved_{k}"]))

# ---------------------------------------------------------------------------
with tab_enq:
    with st.form(f"enq_form_{k}", clear_on_submit=True):
        name = st.text_input("Student name")
        parent = st.text_input("Parent name")
        phone = st.text_input("Parent phone (10 digits)", max_chars=10)
        sought = st.selectbox(f"{i['unit']} sought", data.group_order(k))
        source = st.selectbox("How did they hear about us?", ["Walk-in", "Parent referral", "Pamphlet", "WhatsApp", "Instagram"])
        nxt = st.date_input("Next follow-up", value=on + dt.timedelta(days=2), min_value=on, format="DD/MM/YYYY")
        sent = st.form_submit_button("Save enquiry", type="primary", width="stretch")

    if sent:
        errors = []
        if len(name.strip()) < 3:
            errors.append("Enter the student's name.")
        if not re.fullmatch(r"[6-9]\d{9}", phone.strip()):
            errors.append("Phone must be 10 digits starting with 6, 7, 8 or 9.")
        if errors:
            for er in errors:
                st.error(er)
        else:
            row = dict(date=on.isoformat(), child_name=name.strip().title(),
                       gender="", parent_name=parent.strip().title(), phone=phone.strip(),
                       source=source, sought=sought, status="New", visited=False,
                       next_followup=nxt.isoformat(), student_id="")
            if LIVE:
                try:
                    backend.write_rows(f"{k}_enquiries", [dict(enquiry_id=backend.new_id("E"), **row)])
                except Exception as exc:
                    st.error(f"Could not save to the {backend.label()}: {exc}")
                    st.stop()
            else:
                n = len(st.session_state.get("extra_enquiries", {}).get(k, [])) + 1
                data.add_enquiry(k, dict(enquiry_id=f"NEW{n:03d}", **row))
            st.success(f"Saved. {name.strip().title()} is now in the enquiry list with a follow-up on "
                       f"{ui.fdate(nxt)}. See it on the Admissions page.", icon=":material/check_circle:")

ui.footer()
