"""Vehicle queries and location updates backed by SQLite."""
import database

def get_vehicles():
    return database.get_vehicles()

def get_vehicle_status(vehicle_id):
    vehicle = database.get_vehicle_by_id(vehicle_id)
    return vehicle["status"] if vehicle else None

def update_vehicle_location(vehicle_id, location):
    if not isinstance(location, str) or not location.strip():
        return False
    with database._connect() as conn:
        cursor = conn.execute("UPDATE vehicles SET location=? WHERE vehicle_id=?", (location.strip(), vehicle_id))
        return cursor.rowcount == 1

def get_vehicle_trips(vehicle_id):
    return database.get_trips_by_vehicle(vehicle_id)
