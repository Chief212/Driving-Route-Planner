# Team Bravo — Installation guide

## Requirements

Install 64-bit Python with pip and venv. Python 3.15 was tested on Windows; Python 3.12 is an alternative, not yet verified by the team. Allow at least 5 GB free storage. 16 GB RAM is preferred; lower-memory machines have not been independently tested.

## Download and extract

1. Download the repository source ZIP from https://github.com/Chief212/Driving-Route-Planner/archive/refs/heads/main.zip after the setup changes are merged. Extract it.
2. Download [Team_Bravo_Compact_Dataset.zip](https://1drv.ms/u/c/42BA884ED8265677/IQAeHoQWLQyVQp091n-kUeYHAYHVt6r4suVc1Jn6r934GYA?e=BeqGTL). Extract it into the project's `data` directory.
3. Obtain the original `evaluation.db` privately from Team Bravo and place it in the project root. Do not initialize a replacement database.

Expected layout:

```text
Driving-Route-Planner/
  app.py
  requirements.txt
  setup.bat
  start.bat
  evaluation.db
  data/
    compact_work/
      cities.json
      edges_complete
      neighbors.npy
      node_ids.npy
      offsets.npy
      weights.npy
```

## Windows

Open PowerShell in the extracted project folder:

```powershell
.\setup.bat
.\start.bat
```

Open http://127.0.0.1:5000. Stop the server with Ctrl+C. Run setup once and start whenever needed.

## macOS / Linux (not yet independently tested)

From the project root:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip check
export ROUTE_DB_PATH="$PWD/evaluation.db"
export ROUTE_GRAPH_PATH="$PWD/data/compact_work"
export STRICT_MODE=1
.venv/bin/python -m flask --app app run --no-reload
```

Ensure the original database and all six dataset files exist before launching.

## Local evaluation accounts

| Username | Password |
|---|---|
| operator | OperatorDemo2026! |
| driver1 | DriverDemo2026!1 |
| driver2 | DriverDemo2026!2 |
| driver3 | DriverDemo2026!3 |

These are local demonstration accounts only. Do not expose the development server publicly. Each installation has its own independent database copy; changes are not synchronized across computers.

## Verify installation

Log in as operator, confirm existing deliveries and 384 cities, calculate a statewide route, and assign a delivery. Log in as the assigned driver, follow the priority queue and update delivery status. Verify changes in the operator dashboard and after restarting the server.

## Troubleshooting

- Python not found: install Python and enable PATH, then reopen the terminal.
- Missing dataset: check that `data/compact_work` contains the six files, without an extra nested folder.
- Missing database: obtain the original `evaluation.db` from the team; do not create a substitute.
- Port 5000 occupied: stop the other local Flask server before launching.
- Login failure: confirm the supplied original database is in the project root and use the team demo credentials.
- Download access denied: contact Team Bravo for access. Sharing permissions have not been independently verified.

No statewide dataset rebuild is required. The road network is undirected and does not model turn or one-way restrictions.
