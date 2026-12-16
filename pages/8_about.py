import io
from urllib.parse import quote

import streamlit as st

from utils import data, ui

# Change this after deploying, if you pick a different URL.
APP_URL = "https://school-demo-app.streamlit.app"

ui.header("About Rishabh.Data", "Who built this, and how do I book a Health Check?")

st.markdown(
    """
**Hi, I'm Rishabh.** I'm an NIT Warangal graduate with 2+ years in data analytics at
**Axis Bank** and **Kotak Mahindra Bank**. I now help schools and coaching centres in
Warangal turn their paper registers into clear, live numbers.
"""
)

ui.subhead("What I do")
services = [
    ("🩺", "Free Data Health Check", "30 minutes. I look at your registers and show what to fix first."),
    ("📒", "Digitise your registers", "Students, fees, attendance and marks moved into a simple sheet your office can use."),
    ("📊", "Dashboard", "Pages like this demo, built on your own data, on your phone."),
    ("🛠️", "Monthly care plan", "I keep it running, add reports and train new staff."),
]
for icon, title, text in services:
    st.markdown(f"<div class='rd-card'><div class='nm' style='font-size:1rem'>{icon} {title}</div>"
                f"<div class='sub'>{text}</div></div>", unsafe_allow_html=True)

st.markdown(
    f"<div class='rd-card' style='border-left:4px solid {ui.ACCENT}'><b>Your data stays in your own account.</b>"
    "<div class='sub'>Everything lives in your school's own Google account. You own it, you can see it, "
    "and you can stop any time.</div></div>",
    unsafe_allow_html=True,
)

st.page_link("pages/9_health_check.py", label="Want a free health check-up now for your coaching or school?", icon=":material/health_and_safety:")
st.markdown(
    f"<style>a[data-testid='stPageLink-NavLink']{{background:{ui.ACCENT};border-radius:8px;justify-content:center;}}"
    "a[data-testid='stPageLink-NavLink'] p, a[data-testid='stPageLink-NavLink'] span{color:white !important;"
    "font-weight:600;}</style>", unsafe_allow_html=True)

msg = f"Hi Rishabh, I saw the Rishabh.Data demo. I'd like to book a free Data Health Check for {'my school' if data.inst() == 'school' else 'my coaching centre'}."
st.link_button("WhatsApp me", f"https://wa.me/919027961898?text={quote(msg)}",
               icon=":material/chat:", width="stretch")
st.link_button("Email rishabh16048@gmail.com",
               "mailto:rishabh16048@gmail.com?subject=" + quote("Free Data Health Check") + "&body=" + quote(msg),
               icon=":material/mail:", width="stretch")


@st.cache_data(show_spinner=False)
def qr_png(url: str) -> bytes | None:
    try:
        import qrcode
    except ImportError:
        return None
    img = qrcode.make(url, box_size=8, border=2)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


png = qr_png(APP_URL)
if png:
    ui.subhead("Open this demo on your phone")
    c1, c2 = st.columns([1, 2], vertical_alignment="center")
    c1.image(png, width=150)
    c2.markdown(f"Scan to open<br><a href='{APP_URL}'>{APP_URL.removeprefix('https://')}</a>", unsafe_allow_html=True)

ui.footer()
