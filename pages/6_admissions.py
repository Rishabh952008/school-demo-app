import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from utils import data, ui

k, on = data.inst(), data.as_of()
i = data.info()
ui.header("Admissions and enquiries", "Which enquiries became students, and who do we call today?")

e = data.enquiries(k, on)
e["visited"] = e.visited.astype(bool)
adm = e.status == "Admitted"
open_ = e.status.isin(["New", "Follow-up", "Visited"])
ui.metrics([
    ("Enquiries", f"{len(e)}", f"since {ui.fdate(e.date.min())}", "off"),
    ("Admitted", f"{adm.sum()}", f"{adm.mean() * 100:.0f}% conversion", "off"),
    ("Open enquiries", f"{open_.sum()}", "New, follow-up or visited", "off"),
    (f"Enquiries in {on:%b}", f"{(e.date >= pd.Timestamp(on.replace(day=1))).sum()}"),
])

# Funnel
fun = [len(e), int(e.visited.sum()), int(adm.sum())]
fig = go.Figure(go.Funnel(y=["Enquiries", "Visited", "Admitted"], x=fun, textinfo="value+percent initial",
                          marker=dict(color=[ui.GREY, ui.NAVY, ui.ACCENT])))
fig.update_layout(title="Enquiry funnel")
ui.chart(ui.style(fig, 230, legend=False))

# Conversion by source
src = e.groupby("source").agg(enq=("enquiry_id", "count"), admitted=("status", lambda s: (s == "Admitted").sum()))
src["rate"] = src.admitted / src.enq * 100
src = src.sort_values("rate")
fig = go.Figure()
fig.add_bar(y=src.index, x=src.enq, orientation="h", name="Enquiries", marker_color="#CBD5E1",
            hovertemplate="%{y}: %{x} enquiries<extra></extra>")
fig.add_bar(y=src.index, x=src.admitted, orientation="h", name="Admitted", marker_color=ui.NAVY,
            text=[f"{r:.0f}%" for r in src.rate], textposition="outside",
            hovertemplate="%{y}: %{x} admitted<extra></extra>")
fig.update_layout(title="Which source brings admissions (conversion %)", barmode="overlay")
ui.chart(ui.style(fig, 280))
best, worst = src.index[-1], src.index[0]
st.caption(f"{best} converts best ({src.rate.iloc[-1]:.0f}%). {worst} brings enquiries but only "
           f"{src.rate.iloc[0]:.0f}% join.")

# Follow-ups due today (and overdue)
ui.subhead("Call today")
f = e[open_ & e.next_followup.notna() & (e.next_followup <= pd.Timestamp(on))]
f = f.assign(_today=f.next_followup == pd.Timestamp(on)).sort_values(["_today", "next_followup"], ascending=[False, True])
today_n = int((f.next_followup == pd.Timestamp(on)).sum())
st.caption(f"{today_n} follow-ups due {ui.fdate(on)}, {len(f) - today_n} overdue from earlier days.")
if f.empty:
    st.success("No follow-ups due.")
else:
    ui.table(pd.DataFrame({
        "Name": f.child_name, "Phone": f.phone, "For": f.sought.str.replace("Class ", "Cl. "),
        "Due": f.next_followup.map(lambda d: "Today" if d == pd.Timestamp(on) else ui.fdate_short(d)),
    }), height=min(38 * len(f) + 40, 360))

# Enquiries by class / batch sought
ui.subhead(f"Enquiries by {i['unit'].lower()} sought")
order = data.group_order(k)
by = e.groupby(["sought", "status"]).size().unstack(fill_value=0)
by = by.reindex([g for g in order if g in by.index])
fig = go.Figure()
colors = {"Admitted": ui.NAVY, "Visited": "#3B82C4", "Follow-up": ui.ACCENT, "New": "#D9A066", "Lost": "#CBD5E1"}
for s in ["Admitted", "Visited", "Follow-up", "New", "Lost"]:
    if s in by:
        fig.add_bar(y=[g.replace("Class ", "Class ") for g in by.index], x=by[s], name=s, orientation="h",
                    marker_color=colors[s], hovertemplate="%{y}, " + s + ": %{x}<extra></extra>")
fig.update_layout(barmode="stack")
fig.update_yaxes(autorange="reversed")
ui.chart(ui.style(fig, 26 * len(by) + 110))

ui.footer()
