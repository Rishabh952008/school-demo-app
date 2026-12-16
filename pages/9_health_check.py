"""Free health check-up: a step-by-step questionnaire with an instant score, then a free visit booking."""
import datetime as dt
import json
import re
from urllib.parse import quote

import streamlit as st

from utils import backend, ui
from utils import checkup as cu

WHATSAPP = "919027961898"
S = st.session_state
S.setdefault("cu_step", -1)
S.setdefault("cu_answers", {})
A: dict = S["cu_answers"]

ui.header("Free health check-up", "Want a free health check-up now for your coaching or school?",
          chip="Free · 3 minutes · by Rishabh.Data")


def go(step: int) -> None:
    S["cu_step"] = step
    st.rerun()


# --- Start ----------------------------------------------------------------------------
if S["cu_step"] == -1:
    st.markdown(
        "Answer a few quick questions about how you run fees, attendance, results and admissions. "
        "You get an **instant score**, **where you are lagging and how to improve**, the **5 numbers you should track**, and a free 30-minute "
        "visit if you want one.")
    st.markdown("<ul class='rd-list'><li>About 30 questions, mostly one tap</li>"
                "<li>Different questions for coaching and for schools</li>"
                "<li>No cost, no obligation. Your answers stay with Rishabh.Data.</li></ul>",
                unsafe_allow_html=True)
    if st.button("Start my free check-up", type="primary", icon=":material/play_arrow:", width="stretch"):
        go(0)
    ui.footer()
    st.stop()

step = S["cu_step"]

# --- Result ---------------------------------------------------------------------------
if step >= len(cu.STEPS):
    r = cu.result(A)
    lag = cu.lagging(A)
    kms = cu.key_metrics(A)
    name = A.get("name", "your institution")
    st.markdown(f"#### Your result, {name}")
    ui.metrics([("Overall score", f"{r['overall']} / 100", cu.grade(r["overall"]), "off")]
               + [(area, f"{v} / 100", cu.grade(v), "off") for area, v in r["areas"].items()])

    # Where you are lagging, and how to improve
    weak_areas = sorted([k for k in r["areas"] if lag.get(k)], key=lambda k: r["areas"][k])
    if weak_areas:
        ui.subhead("Where you are lagging, and how to improve")
        for area in weak_areas:
            with st.expander(f"**{area}** · {r['areas'][area]} / 100", expanded=area == weak_areas[0]):
                st.caption(cu.AREA_GROWTH[area])
                for g in lag[area][:3]:
                    st.markdown(f"**{g['gap']}**  \n{g['why']}  \n:material/arrow_forward: *How to improve:* {g['fix']}")
    else:
        st.success("Your systems look healthy. A visit can still find quick wins in the data itself.")

    # The numbers to track
    ui.subhead(f"{len(kms)} numbers to start tracking")
    st.caption("Institutions that grow steadily watch a few numbers every week. These are the ones that matter "
               "most for you. Rishabh.Data sets them up from your own registers and Excel, on your phone.")
    for k, m in enumerate(kms, 1):
        with st.container(border=True):
            st.markdown(f"**{k}. {m['name']}**  \n{m['what']}")
            if m["because"]:
                st.markdown(f":orange[Why for you: {m['because'][0].lower()}.]")
            st.markdown(f":material/flag: Aim for: {m['aim']}  \n:material/build: How we help: {m['help']}")

    good = cu.strengths(A)
    if good:
        with st.expander(f"What you already do well ({len(good)})"):
            st.markdown("\n".join(f"- {x}" for x in good))

    if not S.get("cu_saved"):
        row = dict(
            request_id=backend.new_id("H"), submitted_at=dt.datetime.now().isoformat(timespec="seconds"),
            institution=A.get("name", ""), type=A.get("type_other") or A.get("type", ""),
            contact_name=A.get("person", ""), role=A.get("role", ""), phone=A.get("phone", ""),
            area=A.get("city", ""), students=A.get("students", ""), records_today=A.get("records", ""),
            pain_points=", ".join(dict.fromkeys(g[2] for g in r["gaps"])), best_time=A.get("slot", ""),
            key_metrics=", ".join(m["name"] for m in kms),
            status="New", score=r["overall"],
            area_scores=json.dumps(r["areas"]), answers=json.dumps(A, ensure_ascii=False),
        )
        S["cu_saved"] = "none"
        if backend.leads_target():
            try:
                backend.save_lead(row)
                S["cu_saved"] = "ok"
            except Exception as exc:
                st.warning(f"Could not save your answers ({exc}). Please send them on WhatsApp below.")

    msg = ("Hi Rishabh, I did the free health check-up.\n"
           f"{A.get('name')} ({A.get('type_other') or A.get('type')}), {A.get('city') or ''}\n"
           f"{A.get('person')}, {A.get('role')} · {A.get('phone')}\n"
           f"Score: {r['overall']}/100 · " + ", ".join(f"{k} {v}" for k, v in r["areas"].items()) + "\n"
           "Numbers to track: " + ", ".join(m["name"] for m in kms) + "\n"
           f"Best time for a visit: {A.get('slot')}\n\n" + "\n".join("• " + x for x in cu.summary_lines(A)[2:]))
    if S.get("cu_saved") == "ok":
        st.success(f"Thank you, {A.get('person')}! Rishabh will call you on {A.get('phone')} within a day "
                   "to fix your free visit.", icon=":material/check_circle:")
        st.caption("Want a faster reply? Send it on WhatsApp too:")
    else:
        st.info("Tap below to send your answers on WhatsApp and book your free 30-minute visit.")
    st.link_button("Book my free visit on WhatsApp", f"https://wa.me/{WHATSAPP}?text={quote(msg[:3500])}",
                   type="primary", icon=":material/chat:", width="stretch")
    if st.button("Start again", icon=":material/restart_alt:", width="stretch"):
        S["cu_answers"], S["cu_saved"] = {}, None
        go(-1)
    ui.footer()
    st.stop()

# --- Questions ------------------------------------------------------------------------
title, sub = cu.STEPS[step]
st.progress((step + 1) / len(cu.STEPS), text=f"Step {step + 1} of {len(cu.STEPS)}: **{title}**")
st.caption(sub)

cur = dict(A)  # answers so far + what is on screen now (so follow-up questions appear straight away)
shown = []
for q in cu.Q:
    if q["step"] != step or not q.get("show", lambda _: True)(cur):
        continue
    shown.append(q)
    label = cu.text_of(q, cur) + ("" if q.get("optional") or q["kind"] == "multi" else " *")
    key, old = f"cu_{q['id']}", A.get(q["id"])
    if q["kind"] == "radio":
        v = st.radio(label, q["options"], index=q["options"].index(old) if old in q["options"] else None, key=key)
    elif q["kind"] == "multi":
        v = st.pills(label, q["options"], selection_mode="multi", default=old or [], key=key)
    elif q["kind"] == "phone":
        v = st.text_input(label, value=old or "", max_chars=14, placeholder="10-digit mobile number", key=key)
    else:
        v = st.text_input(label, value=old or "", key=key)
    cur[q["id"]] = v

c1, c2 = st.columns(2)
back = c1.button("Back", icon=":material/arrow_back:", width="stretch")
last = step == len(cu.STEPS) - 1
nxt = c2.button("See my result" if last else "Next", type="primary", width="stretch",
                icon=":material/check:" if last else ":material/arrow_forward:")

if back:
    A.update({q["id"]: cur[q["id"]] for q in shown})
    go(step - 1)
if nxt:
    errors = []
    for q in shown:
        v = cur[q["id"]]
        if isinstance(v, str):
            v = v.strip()
            cur[q["id"]] = v
        if q["kind"] == "phone":
            d = re.sub(r"\D", "", v or "")[-10:]
            if not re.fullmatch(r"[6-9]\d{9}", d):
                errors.append("Enter a 10-digit mobile number starting with 6, 7, 8 or 9.")
            cur[q["id"]] = d
        elif not q.get("optional") and q["kind"] != "multi" and not v:
            errors.append(f"Please answer: {cu.text_of(q, cur)}")
    if errors:
        for e in errors:
            st.error(e)
    else:
        A.update({q["id"]: cur[q["id"]] for q in shown})
        # drop answers to questions that no longer apply (e.g. type changed from school to coaching)
        for q in cu.Q:
            if q["id"] in A and not q.get("show", lambda _: True)(A):
                A.pop(q["id"])
        go(step + 1)

ui.footer()
