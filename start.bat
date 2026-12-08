@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" goto setup
if not exist "team_demo.db" goto setup
for %%F in (node_ids.npy offsets.npy neighbors.npy weights.npy cities.json edges_complete) do (
    if not exist "data\compact_work\%%F" (
        echo Missing dataset file: %%F
        echo Extract the compact dataset ZIP into the data folder.
        exit /b 1
    )
)
set "ROUTE_DB_PATH=%CD%\team_demo.db"
set "ROUTE_GRAPH_PATH=%CD%\data\compact_work"
set "STRICT_MODE=1"
echo Open http://127.0.0.1:5000 in your browser.
".venv\Scripts\python.exe" -m flask --app app run --no-reload
exit /b %errorlevel%
:setup
echo Run setup.bat first.
exit /b 1
