@echo off
REM Double-click to run the Rishabh.Data demo. Everything stays inside this folder on D.
cd /d "%~dp0"
set PIP_CACHE_DIR=%~dp0.pip-cache
if not exist ".venv\Scripts\python.exe" (
  echo First run: setting up Python packages. This takes a few minutes...
  py -3.12 -m venv .venv 2>nul || python -m venv .venv
  ".venv\Scripts\python.exe" -m pip install --upgrade pip
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt
)
echo Starting the app. Your browser will open at http://localhost:8501
".venv\Scripts\python.exe" -m streamlit run app.py
pause
