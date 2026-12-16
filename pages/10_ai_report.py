"""AI report: Claude writes a one-page management report from this institution's numbers."""
import streamlit as st

from utils import data, report, ui

k, on = data.inst(), data.as_of()
i = data.info()
extra = data.extra_payments_key(k)
ui.header("AI report", "Can I get this month's picture in one page?")

LANG_KEY = "ai_report_lang"
lang = st.segmented_control("Language", list(report.LANGS), default="English", key=LANG_KEY) or "English"
cache = st.session_state.setdefault("ai_reports", {})
slot = (k, on.isoformat(), lang, extra, len(data._extras("enquiries", k)))

key = report.api_key()
if not key:
    st.info(
        "**The AI report is not switched on yet.** Add your Anthropic API key to the app's secrets "
        "as `ANTHROPIC_API_KEY`, then restart the app.\n\n"
        "- On your laptop: in `.streamlit/secrets.toml`\n"
        "- On Streamlit Cloud: app menu, Settings, Secrets\n\n"
        "See the AI report section in SETUP_DATA_SOURCES.md. Never paste the key into chat or into the code.")
    with st.expander("What the AI gets to read"):
        st.json(report.facts(k, on, extra), expanded=False)
    ui.footer()
    st.stop()

st.caption(f"Claude reads the key numbers of {i['name']} as on {ui.fdate(on)} and writes them up in a fixed "
           "format: summary, fees, attendance, exams, admissions, top 5 actions, watch list. "
           "Every number comes from the same data as the other pages.")

go = st.button("Write the report" if slot not in cache else "Write it again", type="primary",
               icon=":material/auto_awesome:", width="stretch")


def generate() -> str | None:
    return report.write(report.SYSTEM, report.messages(report.facts(k, on, extra), lang), key, "ai_report_usage")


if go:
    out = generate()
    if out:
        cache[slot] = out
        st.rerun()
elif slot in cache:
    with st.container(border=True):
        st.markdown(report.small_headings(cache[slot]))

if slot in cache:
    st.download_button("Download report (.md)", cache[slot].encode("utf-8"),
                       file_name=f"{i['short'].replace(' ', '_')}_report_{on:%Y-%m-%d}.md",
                       mime="text/markdown", icon=":material/download:", width="stretch")
    st.caption("Written by Claude (Anthropic) from the numbers in this app. Check before sharing.")
    if (u := st.session_state.get("ai_report_usage")):
        cost = (u[0] * 4 + u[1] * 20) / 1e6
        st.caption(f"Last report used {u[0]:,} input and {u[1]:,} output tokens (about ${cost:.2f}).")

ui.footer()
