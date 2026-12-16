@echo off
REM Creates the tables in Supabase and loads the demo data. Needs .streamlit\secrets.toml with [connections.sql].
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Run run_app.bat once first, so Python packages are installed.
  pause
  exit /b 1
)
if not exist ".streamlit\secrets.toml" (
  echo Copy .streamlit\secrets.example.toml to .streamlit\secrets.toml and add your Supabase connection string first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m pip install -q -r requirements.txt
".venv\Scripts\python.exe" scripts\load_to_database.py %*
pause
