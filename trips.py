"""Persistent delivery lifecycle and authorization."""
import database

ALLOWED_NEXT = {"Assigned": "Picked Up", "Picked Up": "In Transit", "In Transit": "Delivered"}

class Trips:
    def __init__(self, trip_id, origin, destination, priority):
        self.tripID = trip_id
        self.origin = origin
        self.destination = destination
        self.priority = priority
        self.status = "Pending"
        self.route = []
        self.vehicle_id = None

def create_trip(origin, destination, priority):
    if not isinstance(origin, str) or not isinstance(destination, str) or not origin.strip() or not destination.strip() or origin == destination:
        raise ValueError("Distinct origin and destination required")
    if type(priority) is not int or priority not in range(1, 6):
        raise ValueError("Priority must be 1 through 5")
    trip_id = database.save_trip({"origin": origin, "destination": destination, "priority": priority, "status": "Pending"})
    return database.get_trip_by_id(trip_id)

def assign_trip(trip_id, vehicle_id, priority=None, user_id=None):
    if priority is not None and (type(priority) is not int or priority not in range(1, 6)):
        return False
    with database._connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        if user_id is not None:
            user = conn.execute("SELECT role FROM users WHERE user_id=?", (user_id,)).fetchone()
            if user is None or user["role"] != "operator":
                return False
        trip = conn.execute("SELECT * FROM trips WHERE trip_id=?", (trip_id,)).fetchone()
        if trip is None or trip["status"] not in ("Pending", "Assigned"):
            return False
        if vehicle_id is not None and conn.execute("SELECT 1 FROM vehicles WHERE vehicle_id=?", (vehicle_id,)).fetchone() is None:
            return False
        status = "Assigned" if vehicle_id is not None else "Pending"
        conn.execute("UPDATE trips SET vehicle_id=?, driver_id=NULL, priority=?, status=? WHERE trip_id=?", (vehicle_id, trip["priority"] if priority is None else priority, status, trip_id))
        if user_id is not None and status != trip["status"]:
            conn.execute("INSERT INTO status_history(trip_id,user_id,status,updated_at) VALUES (?,?,?,?)", (trip_id,user_id,status,database._utc_now_iso()))
    return True

def update_status(trip_id, status, user_id):
    with database._connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        trip = conn.execute("SELECT * FROM trips WHERE trip_id=?", (trip_id,)).fetchone()
        user = conn.execute("SELECT * FROM users WHERE user_id=?", (user_id,)).fetchone()
        if trip is None or user is None or ALLOWED_NEXT.get(trip["status"]) != status or trip["vehicle_id"] is None:
            return False
        if user["role"] != "driver" or user["vehicle_id"] != trip["vehicle_id"]:
            return False
        if trip["driver_id"] is not None and trip["driver_id"] != user_id:
            return False
        if status == "Picked Up":
            active = conn.execute("SELECT 1 FROM trips WHERE vehicle_id=? AND status IN ('Picked Up','In Transit') AND trip_id!=?", (trip["vehicle_id"],trip_id)).fetchone()
            if active:
                return False
            first = conn.execute("SELECT trip_id FROM trips WHERE vehicle_id=? AND status='Assigned' ORDER BY priority, trip_id LIMIT 1", (trip["vehicle_id"],)).fetchone()
            if first is None or first["trip_id"] != trip_id:
                return False
        conn.execute("UPDATE trips SET status=?, driver_id=? WHERE trip_id=?", (status,user_id,trip_id))
        conn.execute("INSERT INTO status_history(trip_id,user_id,status,updated_at) VALUES (?,?,?,?)", (trip_id,user_id,status,database._utc_now_iso()))
        if status == "Delivered":
            conn.execute("UPDATE vehicles SET location=?,status='Available' WHERE vehicle_id=?", (trip["destination"],trip["vehicle_id"]))
        else:
            conn.execute("UPDATE vehicles SET status='On Trip' WHERE vehicle_id=?", (trip["vehicle_id"],))
    return True

def get_trip_status(trip_id):
    trip = database.get_trip_by_id(trip_id)
    return trip["status"] if trip else None
