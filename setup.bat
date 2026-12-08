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
if not exist "evaluation.db" (
    echo Missing original evaluation.db. Obtain the database from Team Bravo.
    exit /b 1
)
echo Setup complete. Original database preserved.
exit /b 0
:fail
echo Setup failed. Review the error above.
exit /b 1
