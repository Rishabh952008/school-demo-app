import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from utils import data, ui

k, on = data.inst(), data.as_of()
extra = data.extra_payments_key(k)
ui.header("Student lookup", "Show me everything about this one student, now.")

stu = data.students_as_of(k, on)
examples = stu.sample(3, random_state=7)
q = st.text_input(
    "Search by name, admission number or parent phone",
    placeholder=f"e.g. {examples.iloc[0]['name'].split()[0]}, {examples.iloc[1].student_id} or {examples.iloc[2].parent_phone[:5]}",
    key=f"lookup_q_{k}",
).strip()

if not q:
    st.caption("Type a few letters. Try: " + ", ".join(f"**{n}**" for n in examples.name.str.split().str[0]))
    ui.footer()
    st.stop()

ql = q.lower()
digits = "".join(c for c in q if c.isdigit())
mask = stu.name.str.lower().str.contains(ql, regex=False) | stu.student_id.str.lower().str.contains(ql, regex=False)
if len(digits) >= 4:
    mask |= stu.parent_phone.str.contains(digits, regex=False)
hits = stu[mask]

if hits.empty:
    st.warning(f"No student found for “{q}”. Check the spelling or try the admission number.")
    ui.footer()
    st.stop()

if len(hits) > 1:
    st.caption(f"{len(hits)} matches")
    sid = st.selectbox(
        "Pick the student", hits.student_id.tolist(),
        format_func=lambda s: f"{hits.set_index('student_id').at[s, 'name']} · {hits.set_index('student_id').at[s, 'label']} · {s}",
        key=f"lookup_pick_{k}",
    )
else:
    sid = hits.student_id.iloc[0]

s = stu.set_index("student_id").loc[sid]

# --- Fees --------------------------------------------------------------------
d = data.dues(k, on, extra)
d = d[d.student_id == sid]
due, paid = int(d.amount.sum()), int(d.paid.sum())
pending = due - paid

# --- Attendance --------------------------------------------------------------
sa = data.student_attendance(k, on).set_index("student_id")
att_pct = sa.at[sid, "pct"] if sid in sa.index else None

pills = [f"{s.label}", f"Adm. {sid}", f"Joined {ui.fdate(s.admission_date)}", s.area]
if k == "school" and s.transport == "Yes":
    pills.append("School bus")
if pending > 0:
    pills.append(f"<span class='rd-pill warn'>Pending {ui.inr(pending)}</span>")
if att_pct is not None and att_pct < 75:
    pills.append(f"<span class='rd-pill warn'>Attendance {att_pct:.0f}%</span>")
pill_html = "".join(p if p.startswith("<span") else f"<span class='rd-pill'>{p}</span>" for p in pills)
st.markdown(
    f"""<div class="rd-card"><div class="nm">{s['name']}</div>
    <div class="sub">Parent: {s.parent_name} · 📞 <a href="tel:+91{s.parent_phone}">{s.parent_phone}</a></div>
    {pill_html}</div>""",
    unsafe_allow_html=True,
)

ui.metrics([
    ("Fees paid", ui.inr(paid), f"of {ui.inr(due)} due so far", "off"),
    ("Attendance", f"{att_pct:.1f}%" if att_pct is not None else "No days yet",
     f"{int(sa.at[sid, 'present_days'])} of {int(sa.at[sid, 'school_days'])} days" if att_pct is not None else None, "off"),
])
st.progress(min(paid / due, 1.0) if due else 1.0,
            text=f"{paid / due * 100:.0f}% of fees due till {ui.fdate(on)} paid" if due else "No fees due yet")

# --- Last exam ---------------------------------------------------------------
ex = data.exams(k, on)
ex = ex[ex.student_id == sid]
if not ex.empty:
    if k == "school":
        last = ex.exam_date.max()
        le = ex[ex.exam_date == last]
        name = le.exam.iloc[0]
        fig = go.Figure(go.Bar(x=le.subject, y=le.pct, marker_color=[ui.ACCENT if v < 50 else ui.NAVY for v in le.pct],
                               text=[f"{m}/{mx}" for m, mx in zip(le.marks, le.max_marks)], textposition="outside",
                               hovertemplate="%{x}: %{y:.0f}%<extra></extra>"))
        fig.update_layout(title=f"Last exam: {name} ({ui.fdate(last)})")
        fig.update_yaxes(range=[0, 110], ticksuffix="%")
    else:
        le = ex.sort_values("test_date").tail(8)
        fig = go.Figure(go.Bar(x=[f"T{n}" for n in le.test_no], y=le.score, text=le.score, textposition="outside",
                               marker_color=[ui.ACCENT if v < 40 else ui.NAVY for v in le.score],
                               customdata=le.subject, hovertemplate="%{x} %{customdata}: %{y}/100<extra></extra>"))
        fig.update_layout(title=f"Last {len(le)} weekly tests (out of 100)")
        fig.update_yaxes(range=[0, 110])
    ui.chart(ui.style(fig, 240, legend=False))

# --- Payment history ---------------------------------------------------------
ui.subhead("Payment history")
p = data.payments(k, on, extra)
p = p[p.student_id == sid]
if p.empty:
    st.caption("No payments yet.")
else:
    ui.table(pd.DataFrame({
        "Date": p.date.map(ui.fdate), "For": p["item"], "Amount": p.amount.map(ui.inr), "Mode": p["mode"],
    }))
if pending > 0:
    pend = d[d.balance > 0].sort_values("due_date")
    st.caption("Pending: " + "; ".join(f"{r.item} {ui.inr(r.balance)} (due {ui.fdate(r.due_date)})"
                                       for r in pend.itertuples()))

ui.footer()
