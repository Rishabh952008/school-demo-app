"""AI report: Claude writes a one-page management report from this institution's numbers."""
import re

import anthropic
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
    client = anthropic.Anthropic(api_key=key, max_retries=2, timeout=180)
    facts = report.facts(k, on, extra)
    try:
        with st.container(border=True):
            with client.beta.messages.stream(
                model=report.MODEL,
                max_tokens=16000,
                thinking={"type": "adaptive"},
                output_config={"effort": "medium"},
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
                system=report.SYSTEM,
                messages=report.messages(facts, lang),
            ) as stream:
                with st.spinner("Claude is reading the numbers…"):
                    first = next(iter(stream.text_stream), "")
                text = st.write_stream(_chain(first, stream.text_stream))
                msg = stream.get_final_message()
    except anthropic.AuthenticationError:
        st.error("The Anthropic API key was not accepted. Check `ANTHROPIC_API_KEY` in the secrets.")
        return None
    except anthropic.PermissionDeniedError:
        st.error("This API key is not allowed to use this model. Check the key's workspace in the Anthropic Console.")
        return None
    except anthropic.RateLimitError:
        st.error("Too many requests just now. Wait a minute and try again.")
        return None
    except anthropic.BadRequestError as e:
        low = str(e).lower()
        st.error("Your Anthropic credit balance is too low. Add credits in the Anthropic Console."
                 if "credit" in low else f"The request was refused: {e.message}")
        return None
    except anthropic.APIStatusError as e:
        st.error(f"Claude is busy or unavailable right now (error {e.status_code}). Try again in a minute.")
        return None
    except anthropic.APIConnectionError:
        st.error("Could not reach Claude. Check the internet connection and try again.")
        return None

    if msg.stop_reason == "refusal":
        st.warning("Claude declined to write this report. Try again, or change the date.")
        return None
    if msg.stop_reason == "max_tokens":
        st.caption("The report was cut short.")
    u = msg.usage
    st.session_state["ai_report_usage"] = (u.input_tokens, u.output_tokens)
    return text if isinstance(text, str) else "".join(text)


def _small_headings(md: str) -> str:
    """Phone-sized headings on screen (# becomes ###, ## becomes ####). The download keeps the original."""
    return re.sub(r"^(#{1,2}) ", lambda m: "#" * (len(m.group(1)) + 2) + " ", md, flags=re.M)


def _chain(first, rest):
    if first:
        yield first
    yield from rest


if go:
    out = generate()
    if out:
        cache[slot] = out
        st.rerun()
elif slot in cache:
    with st.container(border=True):
        st.markdown(_small_headings(cache[slot]))

if slot in cache:
    st.download_button("Download report (.md)", cache[slot].encode("utf-8"),
                       file_name=f"{i['short'].replace(' ', '_')}_report_{on:%Y-%m-%d}.md",
                       mime="text/markdown", icon=":material/download:", width="stretch")
    st.caption("Written by Claude (Anthropic) from the numbers in this app. Check before sharing.")
    if (u := st.session_state.get("ai_report_usage")):
        cost = (u[0] * 4 + u[1] * 20) / 1e6
        st.caption(f"Last report used {u[0]:,} input and {u[1]:,} output tokens (about ${cost:.2f}).")

ui.footer()
