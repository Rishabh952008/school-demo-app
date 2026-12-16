# Rishabh.Data School Demo

A multi-page Streamlit app that shows school principals and coaching-centre owners what their
paper registers look like as live data. **All data is synthetic (made up).**

Two demo institutions, switched from the sidebar:

- **Demo Vidyalaya, Hanamkonda** — a school, Nursery to Class 10, sections A and B (~584 students)
- **Demo Coaching Academy, Kazipet** — 5 batches: EAMCET MPC, NEET BiPC, JEE Mains, TSPSC Group-2, Spoken English (~180 students)

| Page | Owner's question |
|---|---|
| Owner dashboard | How are we doing this month? |
| Student lookup | Show me everything about this one student, now. |
| Fees and dues | Who owes what, by class, and for how long? |
| Attendance | Which classes and students are slipping? |
| Exam results | How are classes and subjects performing over the year? |
| Admissions and enquiries | Which enquiries became students, and who do we call today? |
| Data entry | How would my office staff enter a fee payment? |
| About Rishabh.Data | Who built this, and how do I book a Health Check? |

## Run locally

Python 3.12 is recommended (3.13 also works).

```bash
python -m venv .venv
# Windows:  .venv\Scripts\activate      macOS/Linux:  source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Open http://localhost:8501. To see it at phone width, open your browser's developer tools and pick a
390px-wide device, or open `http://<your-computer-ip>:8501` on a phone on the same Wi-Fi.

Handy links for demos:

- `?inst=coaching` opens straight on the coaching centre, e.g. `http://localhost:8501/?inst=coaching`
- `?asof=2026-10-31` shows the numbers as they stood on that date (between 1 Jul and 16 Dec 2026)

### Windows, keeping everything on the D drive

The virtual environment and pip's download cache normally land on C. These commands keep both on D:

```bat
D:
cd "\Rishabh.Data\school-demo-app"
py -3.12 -m venv .venv
.venv\Scripts\activate
set PIP_CACHE_DIR=D:\Rishabh.Data\.pip-cache
pip install -r requirements.txt
streamlit run app.py
```

(If `py -3.12` is not found, use the full path to a Python installed on D, or `python -m venv .venv`.)
After installing you can delete `D:\Rishabh.Data\.pip-cache` to save space. Python itself stays wherever it is installed.

## Real data: Supabase or Google Sheets

By default the app shows the made-up demo data from `data/*.csv`. To read and write a real
database or sheet instead, set `backend = "postgres"` (Supabase) or `backend = "sheets"` in
`.streamlit/secrets.toml`. Step-by-step instructions, including the Google Cloud keys, are in
[SETUP_DATA_SOURCES.md](SETUP_DATA_SOURCES.md).

## AI report

The "AI report" page asks Claude (Anthropic) to write a one-page management report from the
app's numbers. Add `ANTHROPIC_API_KEY` to your secrets to switch it on; see "AI report" in
[SETUP_DATA_SOURCES.md](SETUP_DATA_SOURCES.md). Without the key the page explains how to set it up.

## Regenerate the data

```bash
python scripts/generate_data.py
```

This rewrites every CSV in `data/` using a fixed random seed (42), so the result is identical each
time. Edit the constants at the top of `scripts/generate_data.py` (names, fees, holidays, batch
list) to change the story. The CSVs are committed so the hosted app starts fast.

## Project layout

```
app.py                    entry point: page config, sidebar (institution + As-of date), st.navigation
pages/1_owner_dashboard.py … pages/11_health_report.py   one file per page
utils/data.py             cached loaders and every shared calculation (dues, attendance, …)
utils/backend.py          where data lives: CSV, Supabase (Postgres) or Google Sheets
utils/report.py           AI reports: key numbers for Claude, report formats, the Claude call
utils/checkup.py          Free health check-up: questions, branching and the instant score
utils/healthcheck.py      Health Check report: checks uploaded Excel/CSV files and scores them
utils/ui.py               brand header, metric rows, ₹ and date formatting, chart style, footer
scripts/generate_data.py  creates data/*.csv
scripts/load_to_database.py, load_to_sheets.py   copy the data into Supabase or a Google Sheet
data/                     school_*.csv and coaching_*.csv
.streamlit/config.toml    theme (navy #16294D, accent #B45309)
```

## Deploy free on Streamlit Community Cloud

1. Push this folder to a new **public** GitHub repository, e.g. `school-demo-app`.
2. Go to https://share.streamlit.io and sign in with GitHub.
3. Click **Create app**, pick the repository, branch `main`, main file `app.py`.
4. Under **Advanced settings** choose Python 3.12 and set the custom URL `school-demo-app`.
5. Deploy, then open the link on your phone and check every page.
6. If your URL is not `https://school-demo-app.streamlit.app`, change `APP_URL` at the top of
   `pages/8_about.py` so the QR code points to the right place, and push again.

Apps with no visitors for 12 hours go to sleep. Open the link 2 minutes before a visit so it is awake.

---
Built by Rishabh.Data, Warangal · WhatsApp +91 90279 61898
