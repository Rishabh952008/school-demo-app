import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from utils import data, ui

k, on = data.inst(), data.as_of()
i = data.info()
ui.header("Attendance", "Which classes and students are slipping?")

att = data.attendance(k, on)
months = sorted(att.date.dt.to_period("M").unique(), reverse=True)
month = st.selectbox("Month", ["All months"] + [m.strftime("%B %Y") for m in months], key=f"att_month_{k}")
a = att if month == "All months" else att[att.date.dt.strftime("%B %Y") == month]

day = data.last_day(k, on)
today = att[att.date == day]
ui.metrics([
    (f"Attendance {ui.today_label(day)}", f"{today.present.mean() * 100:.1f}%",
     f"{int((today.present == 0).sum())} absent", "off"),
    (f"Average, {month.lower() if month == 'All months' else month}", f"{a.present.mean() * 100:.1f}%",
     f"{a.date.nunique()} working days", "off"),
])

# --- Heatmap: class by week ------------------------------------------------
hm = (a.assign(week=a.date.dt.to_period("W-SAT").dt.start_time)
      .groupby(["label", "week"]).present.mean().mul(100).unstack())
rows = [l for l in data.label_order(k) if l in hm.index]
hm = hm.reindex(rows)
fig = go.Figure(go.Heatmap(
    z=hm.values, x=[ui.fdate_short(w) for w in hm.columns], y=hm.index,
    colorscale=[[0, "#B91C1C"], [0.45, "#F59E0B"], [0.7, "#F2F5FA"], [1, ui.NAVY]], zmin=70, zmax=100,
    hovertemplate="%{y}, week of %{x}: %{z:.1f}%<extra></extra>",
    colorbar=dict(orientation="h", y=-0.12, yanchor="top", thickness=10, len=1, ticksuffix="%", title=None),
    xgap=1, ygap=1,
))
fig.update_layout(title=f"{i['unit']} by week (red = low)")
fig.update_yaxes(autorange="reversed", tickfont=dict(size=10))
fig.update_xaxes(tickangle=-45 if hm.shape[1] > 6 else 0, tickfont=dict(size=10), nticks=12)
ui.chart(ui.style(fig, max(260, 19 * len(rows) + 140), legend=False))

# --- Today's absentees ------------------------------------------------------
stu = data.students(k).set_index("student_id")
ui.subhead(f"Absent {ui.today_label(day)} ({int((today.present == 0).sum())})")
ab = today[today.present == 0].merge(stu[["name", "parent_phone"]], left_on="student_id", right_index=True)
ab = ab.sort_values(["group_order", "label", "name"])
ui.table(pd.DataFrame({"Student": ab.name, i["unit"]: ab.label.str.replace("Class ", ""), "Phone": ab.parent_phone}),
         height=min(38 * len(ab) + 40, 320))

# --- Students below 75% -----------------------------------------------------
sa = a.groupby("student_id").present.agg(["mean", "count"])
low = sa[sa["mean"] < 0.75].join(stu[["name", "label", "group_order", "parent_phone"]]).sort_values("mean")
ui.subhead(f"Below 75% {'this year' if month == 'All months' else 'in ' + month} ({len(low)})")
if low.empty:
    st.success("No student is below 75%.")
else:
    ui.table(pd.DataFrame({"Student": low.name, i["unit"]: low.label.str.replace("Class ", ""),
                           "%": (low["mean"] * 100).round(0).astype(int),
                           "Phone": low.parent_phone}),
             height=min(38 * len(low) + 40, 360))

ui.footer()
