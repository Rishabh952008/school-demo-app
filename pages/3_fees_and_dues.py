from urllib.parse import quote

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from utils import data, ui

k, on = data.inst(), data.as_of()
i = data.info()
extra = data.extra_payments_key(k)
ui.header("Fees and dues", "Who owes what, by class, and for how long?")

groups = data.group_order(k)
pick = st.selectbox(f"{i['unit']}", ["All"] + groups, key=f"fees_filter_{k}")

d = data.dues(k, on, extra)
sd = data.student_dues(k, on, extra)
if pick != "All":
    d = d[d.group == pick]
    sd = sd[sd.group == pick]

due, paid = int(d.amount.sum()), int(d.paid.sum())
pending = int(d.balance.sum())
overdue = int(d[d.days_overdue > 30].balance.sum())
ui.metrics([
    ("Fees due till date", ui.inr(due)),
    ("Collected", ui.inr(paid), f"{paid / due * 100:.1f}% of due" if due else None, "off"),
    ("Pending", ui.inr(pending), f"{len(sd)} students", "off"),
    ("Overdue (over 30 days)", ui.inr(overdue)),
])

# --- Dues by class / batch -------------------------------------------------
col = "group" if pick == "All" else "label"
by = d.groupby(col).balance.sum()
order = groups if col == "group" else sorted(by.index)
by = by.reindex([g for g in order if g in by.index]).fillna(0)
fig = go.Figure(go.Bar(y=by.index, x=by.values, orientation="h", marker_color=ui.NAVY,
                       text=[ui.inr(v, short=True) if v else "" for v in by.values], textposition="auto",
                       hovertemplate="%{y}: ₹%{x:,.0f}<extra></extra>"))
fig.update_layout(title=f"Pending dues by {'class' if k == 'school' else 'batch'}" if pick == "All" else f"Pending dues, {pick} by section")
fig.update_yaxes(autorange="reversed")
ui.lakh_axis(fig, by.values * 1.15, axis="x")
ui.chart(ui.style(fig, max(180, 26 * len(by) + 70), legend=False))

# --- Ageing -----------------------------------------------------------------
ag = d[d.balance > 0].groupby("age_bucket", observed=False).balance.sum()
fig = go.Figure(go.Bar(x=ag.index.astype(str), y=ag.values, marker_color=[ui.GREY, ui.ACCENT, ui.RED],
                       text=[ui.inr(v, short=True) for v in ag.values], textposition="outside",
                       hovertemplate="%{x}: ₹%{y:,.0f}<extra></extra>"))
fig.update_layout(title="How long dues have been pending")
fig.update_yaxes(range=[0, max(ag.max(), 1) * 1.2])
ui.lakh_axis(fig, [ag.max() * 1.1])
ui.chart(ui.style(fig, 240, legend=False))

# --- Defaulter list ---------------------------------------------------------
ui.subhead(f"Defaulter list ({len(sd)})")
if sd.empty:
    st.success("No pending dues. 🎉")
else:
    ui.table(pd.DataFrame({
        "Student": sd.name, i["unit"]: sd.label.str.replace("Class ", ""), "Pending": sd.pending.map(ui.inr),
        "Days": sd.days,
    }), height=min(33 * len(sd) + 40, 360))
    st.caption("Days = days since the oldest unpaid fee fell due. Parent phones are in the CSV.")
    csv = pd.DataFrame({
        "Admission no": sd.student_id, "Student": sd.name, i["unit"]: sd.label, "Parent": sd.parent_name,
        "Phone": sd.parent_phone, "Pending (Rs)": sd.pending, "Pending since": sd.since.dt.strftime("%d %b %Y"),
        "Days": sd.days, "Items": sd["items"],
    }).to_csv(index=False).encode("utf-8")
    st.download_button("Download list (CSV)", csv, file_name=f"defaulters_{k}_{on:%Y%m%d}.csv",
                       mime="text/csv", icon=":material/download:")

    # --- WhatsApp reminder ----------------------------------------------------
    ui.subhead("WhatsApp reminder")
    sid = st.selectbox("Student", sd.student_id.tolist(), key=f"remind_{k}",
                       format_func=lambda s: f"{sd.set_index('student_id').at[s, 'name']} · {ui.inr(sd.set_index('student_id').at[s, 'pending'])}")
    r = sd.set_index("student_id").loc[sid]
    first = " ".join(r["name"].split()[:-1]) or r["name"]
    since = ui.fdate_short(r.since)
    amt = ui.inr(r.pending)
    en = (f"Dear parent, a fee of {amt} for {first} ({r.label}) is pending since {since}. "
          f"Please pay at the office or by UPI. Thank you, {i['name']}")
    te = (f"ప్రియమైన తల్లిదండ్రులకు, {first} ({r.label}) కి సంబంధించిన {amt} ఫీజు {since} నుండి "
          f"చెల్లించవలసి ఉంది. దయచేసి ఆఫీసులో లేదా UPI ద్వారా చెల్లించగలరు. ధన్యవాదాలు, {i['name_te']}")
    st.caption(f"Parent: {r.parent_name} · {r.parent_phone}. Tap the copy icon on a message, then paste in WhatsApp.")
    tab_en, tab_te = st.tabs(["English", "తెలుగు"])
    with tab_en:
        st.code(en, language=None, wrap_lines=True)
        st.link_button("Share on WhatsApp", f"https://wa.me/?text={quote(en)}", icon=":material/send:")
    with tab_te:
        st.code(te, language=None, wrap_lines=True)
        st.link_button("Share on WhatsApp", f"https://wa.me/?text={quote(te)}", icon=":material/send:")

ui.footer()
