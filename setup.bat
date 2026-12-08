@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    python -m venv .venv
    if errorlevel 1 goto fail
)
set "PY=.venv\Scripts\python.exe"
"%PY%" -m pip install -r requirements.txt
if errorlevel 1 goto fail
"%PY%" -m pip check
if errorlevel 1 goto fail
set "ROUTE_DB_PATH=%CD%\team_demo.db"
set "OPERATOR_PASSWORD=OperatorDemo2026!"
set "DRIVER1_PASSWORD=DriverDemo2026!1"
set "DRIVER2_PASSWORD=DriverDemo2026!2"
set "DRIVER3_PASSWORD=DriverDemo2026!3"
"%PY%" initialize_fleet.py
if errorlevel 1 goto fail
echo Setup complete. Existing accounts are not reset.
exit /b 0
:fail
echo Setup failed. Review the error above.
exit /b 1
