# Driving Route Planner — Team Bravo

Python delivery route planning using Dijkstra, priority queues, SQLite and Flask.

## Fresh local evaluation (Windows PowerShell)

Extract the source ZIP, open PowerShell in its root, and run:

```powershell
python -m pip install -r requirements.txt
$env:ROUTE_DB_PATH = "$PWD\evaluation.db"
$env:OPERATOR_PASSWORD = "OperatorDemo2026!"
$env:DRIVER1_PASSWORD = "DriverDemo2026!1"
$env:DRIVER2_PASSWORD = "DriverDemo2026!2"
$env:DRIVER3_PASSWORD = "DriverDemo2026!3"
python initialize_fleet.py
```

Use a new database filename if evaluation.db already contains accounts; initialization does not reset existing passwords. These are local evaluation credentials only, not production credentials.

### Lightweight functional evaluation (no statewide dataset needed)

```powershell
$env:STRICT_MODE = "0"
$env:ROUTE_GRAPH_PATH = "$PWD\data\evaluation-sample-only.pkl"
python -m flask --app app run --no-reload
```

The sample graph path must not exist. Open http://127.0.0.1:5000 and sign in as operator / OperatorDemo2026! or driver1 / DriverDemo2026!1 (similarly driver2 and driver3). The sample network is not statewide; try Dallas to Waco. The legacy operator123 and driver123 credentials are stub-only and are not valid for initialized persistent accounts.

### Full Texas routing

The large original CSVs are distributed separately, not included in the GitHub source ZIP. Obtain the dataset archive from Team Bravo and extract into the repository so these exact paths exist:

- texas_roads/texas_nodes.csv (834853626 bytes; node_id,longitude,latitude)
- texas_roads/texas_roads.csv (1902210154 bytes; start_node,end_node,distance_meters,osm_way_id)

A dataset download link is pending separate upload by Team Bravo. The city population CSV is included in source control. Build the graph (requires internet for the Census Gazetteer unless already downloaded):

```powershell
python build_dataset.py
$env:ROUTE_GRAPH_PATH = "$PWD\data\texas_routes.pkl"
$env:STRICT_MODE = "1"
python -m flask --app app run --no-reload
```

Stop the sample server first with Ctrl+C. Reuse the initialized database and credentials. Try Dallas city to Fort Worth city. The original graph is memory intensive; a 16 GB computer experienced heavy paging. The compact engine is experimental and not part of this release. Routes are undirected and do not enforce turn or one-way restrictions.

## Tests

Stop the server, then run:

```powershell
python -m pip install pytest
$env:STRICT_MODE = "0"
$env:ROUTE_GRAPH_PATH = "$PWD\data\evaluation-sample-only.pkl"
python -m pytest -v
```

Use only trusted graph pickle files. Do not expose the Flask development server or evaluation credentials publicly.
