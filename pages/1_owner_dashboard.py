import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from utils import data, ui

k, on = data.inst(), data.as_of()
i = data.info()
extra = data.extra_payments_key(k)
ui.header("Owner dashboard", "How are we doing this month?")

# --- Metrics --------------------------------------------------------------
stu = data.students_as_of(k, on)
per = data.period_summary(k, on, extra)
att = data.attendance(k, on)
day = data.last_day(k, on)
today_att = att[att.date == day].present.mean() * 100 if day is not None else 0
prev_day = att[att.date < day].date.max() if day is not None else None
prev_att = att[att.date == prev_day].present.mean() * 100 if prev_day is not None else None
new_adm = data.new_admissions(k, on)

ui.metrics([
    ("Students", f"{len(stu):,}", f"in {stu['label'].nunique()} {'class sections' if k == 'school' else 'batches'}", "off"),
    (f"Collected, {per['period']}", ui.inr(per["collected"], short=True),
     f"{per['pct']:.0f}% of {ui.inr(per['expected'], short=True)}", "off"),
    (f"Attendance {ui.today_label(day)}", f"{today_att:.1f}%",
     f"{today_att - prev_att:+.1f} pts vs previous day" if prev_att is not None else None),
    (f"New admissions, {on:%b}", f"{len(new_adm)}", f"since 1 {on:%b}", "off"),
])

# --- Monthly fee collection vs target ---------------------------------------
d = data.dues(k, on, extra)
p = data.payments(k, on, extra)
months = pd.period_range("2026-06", pd.Timestamp(on).to_period("M"), freq="M")
target = d.groupby(d.due_date.dt.to_period("M")).amount.sum().reindex(months, fill_value=0)
coll = p.groupby(p.date.dt.to_period("M")).amount.sum().reindex(months, fill_value=0)
lbl = [m.strftime("%b") for m in months]
fig = go.Figure()
fig.add_bar(x=lbl, y=target.values, name="Target (fees falling due)", marker_color="#CBD5E1",
            hovertemplate="%{x}: ₹%{y:,.0f}<extra>Target</extra>")
fig.add_bar(x=lbl, y=coll.values, name="Collected", marker_color=ui.NAVY,
            hovertemplate="%{x}: ₹%{y:,.0f}<extra>Collected</extra>")
fig.update_layout(title="Monthly fee collection vs target", barmode="group", bargap=0.25, bargroupgap=0.05)
ui.lakh_axis(fig, list(target.values) + list(coll.values))
ui.chart(ui.style(fig, 300))

# --- Attendance trend by week ----------------------------------------------
wk = att.assign(week=att.date.dt.to_period("W-SAT").dt.start_time).groupby("week").present.mean() * 100
fig = go.Figure(go.Scatter(x=wk.index, y=wk.values, mode="lines+markers", line=dict(color=ui.NAVY, width=2.5),
                           marker=dict(size=5), hovertemplate="Week of %{x|%d %b}: %{y:.1f}%<extra></extra>"))
fig.add_hline(y=85, line_dash="dot", line_color=ui.ACCENT, annotation_text="85%", annotation_position="bottom right")
fig.update_layout(title="Attendance by week")
fig.update_yaxes(range=[70, 100], ticksuffix="%")
fig.update_xaxes(tickformat="%b")
ui.chart(ui.style(fig, 260, legend=False))

# --- Enquiry funnel ---------------------------------------------------------
e = data.enquiries(k, on)
fun = [len(e), int(e.visited.astype(bool).sum()), int((e.status == "Admitted").sum())]
fig = go.Figure(go.Funnel(y=["Enquiries", "Visited", "Admitted"], x=fun, textinfo="value+percent initial",
                          marker=dict(color=[ui.GREY, ui.NAVY, ui.ACCENT])))
fig.update_layout(title=f"Enquiry funnel since {ui.fdate(e.date.min())}")
ui.chart(ui.style(fig, 230, legend=False))

# --- Needs attention --------------------------------------------------------
ui.subhead("Needs attention")
sd = data.student_dues(k, on, extra)
total_pending = int(sd.pending.sum())
by_unit = (sd.groupby("label").agg(pending=("pending", "sum"), students=("student_id", "count"))
           .sort_values("pending", ascending=False).head(5))
st.markdown(f"**Top 5 {i['units'].lower()} by pending dues** (total pending {ui.inr(total_pending)})")
st.markdown("<ul class='rd-list'>" + "".join(
    f"<li>{lbl}: <b>{ui.inr(r.pending)}</b> from {r.students} student{'s' if r.students != 1 else ''}</li>"
    for lbl, r in by_unit.iterrows()) + "</ul>", unsafe_allow_html=True)

recent = att[att.date > pd.Timestamp(on) - pd.Timedelta(days=30)]
low = (recent.groupby("label").present.mean() * 100).sort_values()
low = low[low < 85]
st.markdown(f"**{i['units']} below 85% attendance** (last 30 days)")
if len(low):
    st.markdown("<ul class='rd-list'>" + "".join(f"<li>{lbl}: <b>{v:.1f}%</b></li>" for lbl, v in low.items())
                + "</ul>", unsafe_allow_html=True)
else:
    st.markdown("All above 85%. 👍")

st.page_link("pages/10_ai_report.py", label="Get this month as a one-page AI report", icon=":material/auto_awesome:")
ui.footer()
