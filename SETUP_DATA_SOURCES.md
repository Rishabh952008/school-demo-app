# Connecting a real data source: Supabase or Google Sheets

The app can read and write data in three places. You choose with one line, `backend = ...`,
in `.streamlit/secrets.toml` on your laptop, or in **App settings → Secrets** on Streamlit Cloud.

| `backend =` | Where data lives | Data entry saves? | Keys needed | Cost |
|---|---|---|---|---|
| `"csv"` (default) | `data/*.csv` in the repo (made-up demo data) | No, only for that browser tab | None | Free |
| `"postgres"` | A Supabase (Postgres) database | Yes | Connection string | Free tier, then $25/month (Pro) |
| `"sheets"` | A Google Sheet owned by the school | Yes | Google service-account JSON key | Free |

Nothing else changes. All pages work the same with every backend.

> **Never commit `secrets.toml`.** It is already in `.gitignore`. Start from
> `.streamlit/secrets.example.toml`: copy it to `.streamlit/secrets.toml` and fill it in.

---

## Option A: Supabase

**Free plan:** 500 MB database (one school is about 10 to 20 MB), up to 2 active projects.
A free project **pauses after 1 week without activity**. Open the Supabase dashboard and click
*Restore* if that happens, and open the app before a school visit.

1. Sign up at https://supabase.com and click **New project**.
   - Name: e.g. `school-demo` · Region: **South Asia (Mumbai)** · set a strong database password and save it.
2. When the project is ready, click **Connect** (top of the dashboard) and copy the
   **Session pooler** connection string. It looks like
   `postgresql://postgres.abcdefghijkl:[YOUR-PASSWORD]@aws-0-ap-south-1.pooler.supabase.com:5432/postgres`
3. In `.streamlit/secrets.toml` put:
   ```toml
   backend = "postgres"

   [connections.sql]
   url = "postgresql://postgres.abcdefghijkl:YOUR-PASSWORD@aws-0-ap-south-1.pooler.supabase.com:5432/postgres"
   ```
   Replace `YOUR-PASSWORD` (no square brackets). If the password contains `@ # / : %`, write those
   as `%40 %23 %2F %3A %25`, or reset it to letters and digits only.
4. Create the tables and fill them (run from the app folder, with the virtual environment active):
   ```bat
   python scripts\load_to_database.py                 :: demo data, school + coaching
   python scripts\load_to_database.py --only school   :: only the school tables
   python scripts\load_to_database.py --empty         :: empty tables for a real school
   ```
   Or double-click `load_to_supabase.bat`, which loads the demo data.
5. `streamlit run app.py`. The sidebar now says **Data source: Supabase database**.
   Data entry payments and enquiries are saved to Supabase and show on every page at once.
   You can see the rows in Supabase under **Table Editor**.

---

## Option B: Google Sheets

You make a "robot" Google account (a *service account*), give it permission to edit one sheet,
and give the app its key.

### 1. Google Cloud project and APIs (once)
1. Go to https://console.cloud.google.com and sign in.
2. Top bar → project picker → **New project** → name `rishabh-data` → **Create**, then select it.
3. **APIs & Services → Library** → search **Google Sheets API** → **Enable**.
   Back to Library → **Google Drive API** → **Enable**.

### 2. Service account and key
1. **IAM & Admin → Service Accounts → Create service account**.
   Name `school-app` → **Create and continue** → skip the role → **Done**.
2. Click the new account → **Keys** tab → **Add key → Create new key → JSON → Create**.
   A `.json` file downloads. Treat it like a password. Store it in `D:\Rishabh.Data\keys\`, never in the repo.
3. Copy the account's email, e.g. `school-app@rishabh-data.iam.gserviceaccount.com`.

### 3. The school's sheet
1. In Google Drive (the school's account, or yours for the demo) create a blank Google Sheet,
   e.g. *Demo Vidyalaya data*.
2. **Share** it with the service-account email as **Editor** (untick *Notify people*).
3. Copy the sheet's link.

### 4. secrets.toml
```toml
backend = "sheets"

[gsheets]
spreadsheet_url = "https://docs.google.com/spreadsheets/d/xxxxxxxx/edit"

[gsheets.service_account]
# copy every field from the JSON key file
type = "service_account"
project_id = "rishabh-data"
private_key_id = "..."
private_key = "-----BEGIN PRIVATE KEY-----\n...\n-----END PRIVATE KEY-----\n"
client_email = "school-app@rishabh-data.iam.gserviceaccount.com"
client_id = "..."
auth_uri = "https://accounts.google.com/o/oauth2/auth"
token_uri = "https://oauth2.googleapis.com/token"
auth_provider_x509_cert_url = "https://www.googleapis.com/oauth2/v1/certs"
client_x509_cert_url = "..."
universe_domain = "googleapis.com"
```
Keep `private_key` on one line with the `\n` exactly as in the JSON file.

### 5. Fill the sheet
```bat
python scripts\load_to_sheets.py            :: demo data (school attendance is ~82,000 rows, takes a minute)
python scripts\load_to_sheets.py --empty    :: header rows only, for a real school
```
Each table becomes a tab (`school_students`, `school_fee_payments`, ...). Office staff can also
type rows straight into the sheet; the app picks them up within 10 minutes (or on restart).

---

## Using it on Streamlit Cloud (the phone link)

1. Open https://share.streamlit.io → your app → **⋮ → Settings → Secrets**.
2. Paste the whole content of your `secrets.toml` and **Save**. The app restarts with the new source.
3. Load the data from your laptop first (step 4 above). Streamlit Cloud only reads and writes it.

Free Streamlit Cloud wipes files on restart, so never use local files (like SQLite) for real
data there. Supabase and Google Sheets both keep data safe outside the app.

---

## For a real school

Add these to `secrets.toml` to show only that institution under its real name:
```toml
institutions = ["school"]      # or ["coaching"]
[school]
name = "Sri Sai Vidyalaya"
place = "Hanamkonda"
name_te = "శ్రీ సాయి విద్యాలయ"
```
With `backend = "postgres"` or `"sheets"`, the As-of date defaults to today.
Use one Supabase project (or one Google Sheet) per school, so each school's data stays separate
and in its own account.

## Table names and columns

Every source uses the same tables, with the same columns as the CSV files in `data/`:
`school_students`, `school_fee_structure`, `school_fee_schedule`, `school_fee_payments`,
`school_attendance`, `school_exams`, `school_enquiries`, and `coaching_students`,
`coaching_batches`, `coaching_fee_schedule`, `coaching_fee_payments`, `coaching_attendance`,
`coaching_tests`, `coaching_enquiries`. Run a loader with `--empty` to see the exact headers.

---

## Health check-up answers (the "Free health check-up" page)

Requests are saved to a `health_check_requests` table, kept apart from school data:

1. `[connections.leads]` in secrets, pointing to **your own** Supabase project (works while the public
   demo stays on `backend = "csv"`), otherwise
2. the main Supabase database when `backend = "postgres"`, otherwise
3. a `health_check_requests` tab in the Google Sheet when `backend = "sheets"`.

With none of these, the page still works: it opens WhatsApp to +91 90279 61898 with the answers filled in.
The table is created automatically on the first request. See new requests in Supabase → Table Editor.

Each row has the contact details, the overall `score`, `area_scores` (Fee collection, Admissions and
growth, Student results, Parent connect, Records and systems), `pain_points` (the weak areas),
`key_metrics` (the 5 numbers suggested to them) and `answers`
(every answer, as JSON). To change the questions, edit `utils/checkup.py`: each question has its options,
when it shows (coaching, school or both), its points and the tip shown when the answer scores low.
`DETAIL` holds what each weak answer means for the business, and `METRICS` the numbers to track.
New questions get their own column automatically.

## AI report (the "AI report" page)

The AI report page sends this institution's key numbers (totals, percentages, class and batch
names; no student or parent names or phone numbers) to Claude, Anthropic's AI, which writes a
one-page report in a fixed format: Summary, Fees and dues, Attendance, Exam results, Admissions
and enquiries, Top 5 actions this week, Watch list. It can write in English or Telugu.

1. Go to console.anthropic.com > API keys > Create key. Copy it.
2. Put it in `.streamlit/secrets.toml` on your laptop, near the top, above any `[section]`:
   `ANTHROPIC_API_KEY = "sk-ant-..."`
   On Streamlit Cloud: app menu > Settings > Secrets, add the same line at the top, Save.
3. Restart the app. Open "AI report" and tap "Write the report".

Never paste the key into chat, code or GitHub. `secrets.toml` is already in `.gitignore`.

Cost: the app uses Claude Opus 5.5 (US$4 per million input tokens, US$20 per million output
tokens). One report uses about 3,000 input and 2,000 to 5,000 output tokens, so roughly
US$0.05 to 0.12 (about ₹4 to ₹10). The page shows the exact tokens after each report. A report
is kept for the session, so switching pages does not pay for it again.

If Claude declines a request for safety reasons, the app automatically retries on another
Claude model (server-side fallback).

## Health Check report (the "Health Check report" page)

Use this during or after a free Health Check visit.

1. Fill in the institution's name, how they keep records, and what you noticed.
2. Upload their Excel or CSV files (student list, fee receipts, attendance; any columns). The app reads
   column names like Mobile, Adm No, Date, Amount, Class and checks for blanks, invalid mobile numbers,
   bad dates, duplicate students or receipts, and the same value spelt differently.
   Files are only read in memory and are not saved. With no files, switch on the sample messy files for a demo.
3. The score out of 100 is worked out by fixed rules (75% file checks, 25% ways of working).
4. Tap "Write the Health Check report". Claude writes it in a fixed format (Your score, What we found,
   What this means day to day, Fix first, How Rishabh.Data can help, Next step). Only counts, column
   names and short examples go to Claude, never phone numbers.
5. Download the .html file, open it, and Print > Save as PDF to send it on WhatsApp.

It needs the same `ANTHROPIC_API_KEY` as the AI report.

If check-up answers are being saved (Supabase or Google Sheet, see above), the page starts with
"Start from a free check-up": pick the institution and their name, area, size, record keeping, backups
and weak areas fill in by themselves, and their check-up answers also go into Claude's report.
