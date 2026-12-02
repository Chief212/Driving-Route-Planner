import database
import trips
import vehicles

def test_persistent_delivery(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_NAME", str(tmp_path / "test.db"))
    database.initialize_database()
    v = database.save_vehicle({"vehicle_name": "Truck", "location": "Dallas"})
    other = database.save_vehicle({"vehicle_name": "Van"})
    operator = database.create_user("operator", "test-password", "operator")
    driver = database.create_user("driver", "test-password", "driver", v)
    wrong = database.create_user("wrong", "test-password", "driver", other)
    trip = trips.create_trip("Dallas", "Austin", 3)
    tid = trip["trip_id"]
    assert trips.assign_trip(tid, v, 1, operator)
    assert not trips.assign_trip(tid, other, 2, driver)
    assert not trips.update_status(tid, "Picked Up", wrong)
    assert not trips.update_status(tid, "Delivered", driver)
    assert trips.update_status(tid, "Picked Up", driver)
    assert not trips.assign_trip(tid, other)
    assert vehicles.get_vehicle_status(v) == "On Trip"
    assert trips.update_status(tid, "In Transit", driver)
    assert trips.update_status(tid, "Delivered", driver)
    database.initialize_database()
    assert trips.get_trip_status(tid) == "Delivered"
    assert vehicles.get_vehicle_status(v) == "Available"
    assert database.get_vehicle_by_id(v)["location"] == "Austin"
    assert len(database.get_status_history(tid)) == 4
    assert vehicles.get_vehicle_trips(v)[0]["priority"] == 1
