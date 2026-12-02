"""SQLite persistence for the Driving Route Planner

The table definitions live in schema.sql. Keep that file as the single source
of truth so the Python implementation cannot silently diverge from the schema.
"""
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
import os

from werkzeug.security import check_password_hash, generate_password_hash

DB_NAME = os.environ.get("ROUTE_DB_PATH", "route_planner.db")
SCHEMA_PATH = Path(__file__).resolve().with_name("schema.sql")
VALID_ROLES = ("operator", "driver")


def _connect(db_path=None):
    target = DB_NAME if db_path is None else db_path
    conn = sqlite3.connect(target)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _utc_now_iso():
    return datetime.now(timezone.utc).isoformat()


def initialize_database(db_path=None):
    """Create the users, vehicles, trips and status_history tables."""
    with _connect(db_path) as conn:
        conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        columns = {row["name"] for row in conn.execute("PRAGMA table_info(users)")}
        if "vehicle_id" not in columns:
            conn.execute("ALTER TABLE users ADD COLUMN vehicle_id INTEGER REFERENCES vehicles(vehicle_id) ON DELETE SET NULL")

        trip_columns = {row["name"] for row in conn.execute("PRAGMA table_info(trips)")}
        for name, kind in (("package", "TEXT"), ("route_json", "TEXT"), ("miles", "REAL"), ("created", "TEXT")):
            if name not in trip_columns:
                conn.execute(f"ALTER TABLE trips ADD COLUMN {name} {kind}")


# Trip Management

def save_trip(trip, db_path=None):
    """Save a trip using schema.sql column names; return its new trip_id.

    Required keys: origin, destination, priority.
    Optional keys: vehicle_id, driver_id, status (defaults to 'Assigned').
    """
    if not isinstance(trip, dict):
        raise TypeError("trip must be a dictionary")
    required = ("origin", "destination", "priority")
    missing = [key for key in required if trip.get(key) is None]
    if missing:
        raise ValueError("Missing required trip fields: " + ", ".join(missing))

    with _connect(db_path) as conn:
        cursor = conn.execute(
            """INSERT INTO trips
               (origin, destination, priority, vehicle_id, driver_id, status)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (
                trip["origin"],
                trip["destination"],
                trip["priority"],
                trip.get("vehicle_id"),
                trip.get("driver_id"),
                trip.get("status", "Assigned"),
            ),
        )
        return cursor.lastrowid


def get_trip_by_id(trip_id, db_path=None):
    """Retrieve a single trip by ID as a dict, or None if not found."""
    with _connect(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM trips WHERE trip_id = ?",
            (trip_id,),
        ).fetchone()
    return dict(row) if row is not None else None


def get_trips(db_path=None):
    """Retrieve saved trips as dictionaries, ordered by trip_id."""
    with _connect(db_path) as conn:
        rows = conn.execute("SELECT * FROM trips ORDER BY trip_id").fetchall()
    return [dict(row) for row in rows]


def update_trip(trip_id, updates, db_path=None):
    """Update allowed fields on an existing trip; return the updated trip dict."""
    if not isinstance(updates, dict) or not updates:
        raise ValueError("updates must be a non-empty dictionary")

    allowed_fields = ("origin", "destination", "priority", "vehicle_id", "driver_id", "status", "package", "route_json", "miles", "created")
    set_clauses = []
    params = []
    for field in allowed_fields:
        if field in updates:
            set_clauses.append(f"{field} = ?")
            params.append(updates[field])

    if not set_clauses:
        raise ValueError("No valid trip fields provided to update")

    params.append(trip_id)
    with _connect(db_path) as conn:
        cursor = conn.execute(
            f"UPDATE trips SET {', '.join(set_clauses)} WHERE trip_id = ?",
            params,
        )
        if cursor.rowcount == 0:
            raise LookupError(f"Trip {trip_id} not found")
        row = conn.execute(
            "SELECT * FROM trips WHERE trip_id = ?",
            (trip_id,),
        ).fetchone()
    return dict(row)


def assign_trip_to_vehicle(trip_id, vehicle_id, db_path=None):
    """Assign a trip to a vehicle and mark it Assigned; return updated trip."""
    return update_trip(
        trip_id,
        {"vehicle_id": vehicle_id, "status": "Assigned"},
        db_path=db_path,
    )


def assign_trip_to_driver(trip_id, driver_id, db_path=None):
    """Assign a trip to a driver user; return updated trip."""
    with _connect(db_path) as conn:
        user_row = conn.execute(
            "SELECT role FROM users WHERE user_id = ?",
            (driver_id,),
        ).fetchone()
        if user_row is None:
            raise LookupError(f"User {driver_id} not found")
        if user_row["role"] != "driver":
            raise ValueError(f"User {driver_id} does not have the 'driver' role")

    return update_trip(trip_id, {"driver_id": driver_id}, db_path=db_path)


def get_trips_by_vehicle(vehicle_id, db_path=None):
    """Retrieve all trips assigned to a specific vehicle_id."""
    with _connect(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM trips WHERE vehicle_id = ? ORDER BY priority ASC, trip_id ASC",
            (vehicle_id,),
        ).fetchall()
    return [dict(row) for row in rows]


# Vehicle Management

def save_vehicle(vehicle, db_path=None):
    """Insert or update a vehicle record; return its vehicle_id."""
    if not isinstance(vehicle, dict):
        raise TypeError("vehicle must be a dictionary")
    vehicle_name = vehicle.get("vehicle_name")
    if not vehicle_name:
        raise ValueError("vehicle_name is required")

    status = vehicle.get("status", "Available")
    location = vehicle.get("location")

    with _connect(db_path) as conn:
        existing = conn.execute(
            "SELECT vehicle_id FROM vehicles WHERE vehicle_name = ?",
            (vehicle_name,),
        ).fetchone()
        if existing:
            conn.execute(
                """UPDATE vehicles
                   SET status = ?, location = ?
                   WHERE vehicle_id = ?""",
                (status, location, existing["vehicle_id"]),
            )
            return existing["vehicle_id"]

        cursor = conn.execute(
            """INSERT INTO vehicles (vehicle_name, status, location)
               VALUES (?, ?, ?)""",
            (vehicle_name, status, location),
        )
        return cursor.lastrowid


def get_vehicle_by_id(vehicle_id, db_path=None):
    """Retrieve a single vehicle by ID as a dict, or None if not found."""
    with _connect(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM vehicles WHERE vehicle_id = ?",
            (vehicle_id,),
        ).fetchone()
    return dict(row) if row is not None else None


def get_vehicles(db_path=None):
    """Retrieve all vehicles ordered by vehicle_id."""
    with _connect(db_path) as conn:
        rows = conn.execute("SELECT * FROM vehicles ORDER BY vehicle_id").fetchall()
    return [dict(row) for row in rows]


def update_vehicle_status_and_location(vehicle_id, status, location, db_path=None):
    """Update a vehicle's status and last reported location; return updated dict."""
    with _connect(db_path) as conn:
        cursor = conn.execute(
            """UPDATE vehicles
               SET status = ?, location = ?
               WHERE vehicle_id = ?""",
            (status, location, vehicle_id),
        )
        if cursor.rowcount == 0:
            raise LookupError(f"Vehicle {vehicle_id} not found")
        row = conn.execute(
            "SELECT * FROM vehicles WHERE vehicle_id = ?",
            (vehicle_id,),
        ).fetchone()
    return dict(row)


# User Management & Authentication Helpers

def create_user(username, password, role, vehicle_id=None, db_path=None):
    """Create an operator or driver account with a hashed password."""
    if role not in VALID_ROLES:
        raise ValueError(f"Invalid role '{role}'. Must be one of {VALID_ROLES}")
    if not isinstance(password, str) or not password:
        raise ValueError("password must be a non-empty string")
    password_hash = generate_password_hash(password)
    with _connect(db_path) as conn:
        cursor = conn.execute(
            """INSERT INTO users (username, password_hash, role, vehicle_id)
               VALUES (?, ?, ?, ?)""",
            (username, password_hash, role, vehicle_id),
        )
        return cursor.lastrowid


def get_user_by_username(username, db_path=None):
    """Retrieve user record for authentication."""
    with _connect(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE username = ?",
            (username,),
        ).fetchone()
    return dict(row) if row is not None else None


def get_user_by_id(user_id, db_path=None):
    """Retrieve public user profile fields."""
    with _connect(db_path) as conn:
        row = conn.execute(
            "SELECT user_id, username, role, vehicle_id FROM users WHERE user_id = ?",
            (user_id,),
        ).fetchone()
    return dict(row) if row is not None else None


def authenticate_user(username, password, db_path=None):
    """Verify credentials; return user profile dict without password_hash or None."""
    user = get_user_by_username(username, db_path=db_path)
    if user is None:
        return None
    if not check_password_hash(user["password_hash"], password):
        return None
    return {
        "user_id": user["user_id"],
        "username": user["username"],
        "role": user["role"],
        "vehicle_id": user["vehicle_id"],
    }


# Delivery Status History

def record_status_update(trip_id, user_id, status, updated_at=None, db_path=None):
    """Atomically update trip status and append a status_history entry."""
    """external caller place holder"""
    timestamp = updated_at or _utc_now_iso()
    with _connect(db_path) as conn:
        trip_cursor = conn.execute(
            "UPDATE trips SET status = ? WHERE trip_id = ?",
            (status, trip_id),
        )
        if trip_cursor.rowcount == 0:
            raise LookupError(f"Trip {trip_id} not found")

        hist_cursor = conn.execute(
            """INSERT INTO status_history (trip_id, user_id, status, updated_at)
               VALUES (?, ?, ?, ?)""",
            (trip_id, user_id, status, timestamp),
        )
        row = conn.execute(
            "SELECT * FROM status_history WHERE history_id = ?",
            (hist_cursor.lastrowid,),
        ).fetchone()
    return dict(row)


def get_status_history(trip_id, db_path=None):
    """Retrieve status history entries for a trip."""
    with _connect(db_path) as conn:
        rows = conn.execute(
            """SELECT sh.history_id,
                      sh.trip_id,
                      sh.user_id,
                      u.username,
                      u.role,
                      sh.status,
                      sh.updated_at
               FROM status_history sh
               JOIN users u ON u.user_id = sh.user_id
               WHERE sh.trip_id = ?
               ORDER BY sh.history_id ASC""",
            (trip_id,),
        ).fetchall()
    return [dict(row) for row in rows]


if __name__ == "__main__":
    initialize_database()
    sample = {
        "origin": "Stephenville",
        "destination": "Fort Worth",
        "priority": 2,
        "status": "Pending",
    }
    trip_id = save_trip(sample)
    print(f"Saved trip ID: {trip_id}")
    print("Retrieved trip:", get_trip_by_id(trip_id))
