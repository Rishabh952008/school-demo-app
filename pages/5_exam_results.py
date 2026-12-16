import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from utils import data, ui

k, on = data.inst(), data.as_of()
i = data.info()
ui.header("Exam results", "How are classes and subjects performing over the year?"
          if k == "school" else "How are batches and students doing in the weekly tests?")
ex = data.exams(k, on)

if ex.empty:
    st.info("No exams have been held yet on this date.")
    ui.footer()
    st.stop()


def short(lbl: str) -> str:
    return lbl.replace("Class ", "")


if k == "school":
    exams = [e for e in ["FA1", "FA2", "SA1"] if e in ex.exam.unique()]
    latest = exams[-1]
    classes = [g for g in data.group_order(k) if g in ex.group.unique()]
    pick = st.selectbox("Class", ["All classes"] + classes, key="exam_class")
    sel = ex if pick == "All classes" else ex[ex.group == pick]

    # Class averages by exam
    ca = ex.groupby(["group", "exam"]).pct.mean().unstack().reindex(classes)[exams]
    fig = go.Figure()
    for n, e in enumerate(exams):
        fig.add_bar(x=[short(c) for c in ca.index], y=ca[e], name=e, marker_color=ui.SERIES[n],
                    hovertemplate="Class %{x}, " + e + ": %{y:.1f}%<extra></extra>")
    fig.update_layout(title="Class averages by exam", barmode="group", bargap=0.25)
    fig.update_yaxes(range=[0, 100], ticksuffix="%")
    fig.update_xaxes(title_text="Class", type="category")
    ui.chart(ui.style(fig, 290))

    # Subject-wise (heatmap class x subject for the latest exam)
    subs = ["Telugu", "Hindi", "English", "Maths", "Science", "Social"]
    hm = ex[ex.exam == latest].groupby(["group", "subject"]).pct.mean().unstack().reindex(classes)[subs]
    fig = go.Figure(go.Heatmap(
        z=hm.values, x=subs, y=[short(c) for c in hm.index], zmin=40, zmax=90,
        colorscale=[[0, "#B91C1C"], [0.4, "#F59E0B"], [0.65, "#F2F5FA"], [1, ui.NAVY]],
        text=hm.round(0).values, texttemplate="%{text:.0f}", textfont=dict(size=10),
        hovertemplate="Class %{y}, %{x}: %{z:.1f}%<extra></extra>", showscale=False, xgap=2, ygap=2))
    fig.update_layout(title=f"Subject averages in {latest} (%)")
    fig.update_yaxes(autorange="reversed", type="category", title_text="Class")
    fig.update_xaxes(side="top", tickfont=dict(size=10))
    ui.chart(ui.style(fig, 360, legend=False))
    weak = hm.stack().sort_values().head(4)
    st.caption("Weakest spots: " + ", ".join(f"{c} {s} ({v:.0f}%)" for (c, s), v in weak.items()))

    # Subject performance for the selected class across exams
    sp = sel.groupby(["subject", "exam"]).pct.mean().unstack().reindex(subs)[exams]
    fig = go.Figure()
    for n, e in enumerate(exams):
        fig.add_bar(x=subs, y=sp[e], name=e, marker_color=ui.SERIES[n],
                    hovertemplate="%{x}, " + e + ": %{y:.1f}%<extra></extra>")
    fig.update_layout(title=f"Subject-wise, {pick.lower() if pick == 'All classes' else pick}", barmode="group")
    fig.update_yaxes(range=[0, 100], ticksuffix="%")
    ui.chart(ui.style(fig, 270))

    # Improvement FA1 -> latest
    st_avg = sel.groupby(["student_id", "exam"]).pct.mean().unstack()
    if "FA1" in st_avg and latest != "FA1":
        imp = (st_avg[latest] - st_avg["FA1"]).dropna()
        by_cls = sel[sel.exam.isin(["FA1", latest])].groupby(["label" if pick != "All classes" else "group", "exam"]).pct.mean().unstack()
        by_cls = (by_cls[latest] - by_cls["FA1"])
        if pick == "All classes":
            by_cls = by_cls.reindex(classes)
        fig = go.Figure(go.Bar(x=[short(c) for c in by_cls.index], y=by_cls.values,
                               marker_color=[ui.NAVY if v >= 0 else ui.RED for v in by_cls.values],
                               text=[f"{v:+.1f}" for v in by_cls.values], textposition="outside",
                               hovertemplate="%{x}: %{y:+.1f} points<extra></extra>"))
        fig.update_layout(title=f"Change from FA1 to {latest} (percentage points)")
        fig.update_xaxes(type="category")
        fig.update_yaxes(range=[min(by_cls.min() * 1.4, -1), max(by_cls.max() * 1.4, 1)])
        ui.chart(ui.style(fig, 240, legend=False))
        st.caption(f"{(imp > 0).mean() * 100:.0f}% of students improved from FA1 to {latest}; "
                   f"{(imp <= -10).sum()} dropped by 10 points or more.")

    # Top 10 and needing support (latest exam)
    lat = sel[sel.exam == latest].groupby(["student_id", "name", "label"]).pct.mean().reset_index()
    lat = lat.sort_values("pct", ascending=False)
    lat["prev"] = lat.student_id.map(st_avg["FA1"]) if "FA1" in st_avg else None
    ui.subhead(f"Top 10 in {latest}")
    t = lat.head(10)
    ui.table(pd.DataFrame({"Student": t.name, "Class": t.label, f"{latest} %": t.pct.round(1)}))
    st.caption("Click a column heading to sort.")
    ui.subhead("Needs support")
    st.caption(f"Below 45% in {latest}, or down 10+ points since FA1.")
    need = lat[(lat.pct < 45) | ((lat.pct - lat.prev) <= -10)].sort_values("pct")
    stu = data.students(k).set_index("student_id")
    ui.table(pd.DataFrame({"Student": need.name, "Class": need.label.str.replace("Class ", ""),
                           f"{latest} %": need.pct.round(0).astype(int),
                           "Phone": need.student_id.map(stu.parent_phone)}),
             height=min(38 * len(need) + 40, 360))

else:
    batches = data.group_order(k)
    pick = st.selectbox("Batch", batches, key="exam_batch")

    # Weekly test trend per batch (all batches)
    tr = ex.groupby(["group", "test_date"]).score.mean().reset_index()
    fig = go.Figure()
    for n, b in enumerate(batches):
        t = tr[tr.group == b].sort_values("test_date")
        fig.add_scatter(x=t.test_date, y=t.score.rolling(3, min_periods=1).mean(), name=b, mode="lines",
                        line=dict(width=3.5 if b == pick else 1.8, color=ui.SERIES[n]),
                        opacity=1 if b == pick else 0.55,
                        hovertemplate=b + ", %{x|%d %b}: %{y:.1f}<extra></extra>")
    fig.update_layout(title="Weekly test average by batch (3-week rolling)")
    fig.update_yaxes(range=[20, 100])
    fig.update_xaxes(tickformat="%b")
    ui.chart(ui.style(fig, 320))

    bx = ex[ex.group == pick]
    last_test = bx.test_date.max()
    lt = bx[bx.test_date == last_test]
    ui.metrics([
        ("Last test average", f"{lt.score.mean():.1f}", f"{lt.subject.iloc[0]}, {ui.fdate(last_test)}", "off"),
        ("Tests held", f"{bx.test_no.nunique()}", f"since {ui.fdate(bx.test_date.min())}", "off"),
    ])

    # Subject-wise in this batch
    sub = bx.groupby("subject").score.mean().sort_values()
    fig = go.Figure(go.Bar(y=sub.index, x=sub.values, orientation="h", marker_color=ui.NAVY,
                           text=[f"{v:.0f}" for v in sub.values], textposition="auto",
                           hovertemplate="%{y}: %{x:.1f}<extra></extra>"))
    fig.update_layout(title=f"Average by subject, {pick}")
    fig.update_xaxes(range=[0, 100])
    ui.chart(ui.style(fig, 60 + 38 * len(sub), legend=False))

    # Per student trend
    stu_list = bx.drop_duplicates("student_id").sort_values("name")
    sid = st.selectbox("Student trend", stu_list.student_id.tolist(), key=f"exam_stu_{pick}",
                       format_func=lambda s: stu_list.set_index("student_id").at[s, "name"])
    one = bx[bx.student_id == sid].sort_values("test_date")
    avg = bx.groupby("test_date").score.mean()
    fig = go.Figure()
    fig.add_scatter(x=avg.index, y=avg.values, name="Batch average", mode="lines",
                    line=dict(color=ui.GREY, dash="dot"))
    fig.add_scatter(x=one.test_date, y=one.score, name=stu_list.set_index("student_id").at[sid, "name"],
                    mode="lines+markers", line=dict(color=ui.ACCENT, width=2.5), customdata=one.subject,
                    hovertemplate="%{x|%d %b} %{customdata}: %{y}<extra></extra>")
    fig.update_layout(title="Student vs batch average")
    fig.update_yaxes(range=[0, 100])
    fig.update_xaxes(tickformat="%b")
    ui.chart(ui.style(fig, 280))

    # Top 10 and needing support (last 4 tests)
    recent = bx[bx.test_no > bx.test_no.max() - 4]
    first4 = bx[bx.test_no <= bx.test_no.min() + 3].groupby("student_id").score.mean()
    r = recent.groupby(["student_id", "name"]).score.mean().reset_index().sort_values("score", ascending=False)
    r["change"] = r.score - r.student_id.map(first4)
    ui.subhead("Top 10 (last 4 tests)")
    t = r.head(10)
    ui.table(pd.DataFrame({"Student": t.name, "Average": t.score.round(1),
                           "Since start": t.change.round(1).map(lambda v: f"{v:+.1f}" if pd.notna(v) else "")}))
    ui.subhead("Needs support")
    st.caption("Average below 40 in the last 4 tests.")
    need = r[r.score < 40].sort_values("score")
    stu = data.students(k).set_index("student_id")
    if need.empty:
        st.success("No student averages below 40 in this batch.")
    else:
        ui.table(pd.DataFrame({"Student": need.name, "Average": need.score.round(1),
                               "Phone": need.student_id.map(stu.parent_phone)}))

ui.footer()
