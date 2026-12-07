"""Real Flask and SQLite integration; small deterministic routing fixture."""
import database
import routing
import services
from app import app


def test_fleet_acceptance(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_NAME", str(tmp_path / "fleet.db"))
    monkeypatch.setattr(services, "DEMO_ONLY", False)
    monkeypatch.setattr(services, "STRICT_MODE", True)
    monkeypatch.setattr(services, "_db_initialized", False)
    monkeypatch.setattr(services, "_graph_cache", None)
    graph = tmp_path / "sample.pkl"
    routing.build_sample_graph().save(graph)
    monkeypatch.setattr(services, "_GRAPH_PATH", graph)
    database.initialize_database()
    vids = [database.save_vehicle({"vehicle_name": f"Test vehicle {i}", "location": "Dallas"}) for i in range(3)]
    database.create_user("fleetoperator", "fixture-password", "operator")
    for i, vid in enumerate(vids):
        database.create_user(f"fleetdriver{i}", "fixture-password", "driver", vid)

    def login(client, username, password="fixture-password"):
        client.get("/login")
        with client.session_transaction() as s:
            token = s["_csrf"]
        return client.post("/login", data={"username": username, "password": password, "_csrf": token})

    def post(client, url, **data):
        with client.session_transaction() as s:
            data["_csrf"] = s["_csrf"]
        return client.post(url, data=data)

    op = app.test_client()
    assert op.get("/operator").status_code == 302
    assert login(op, "fleetoperator", "wrong").status_code == 200
    assert login(op, "fleetoperator").status_code == 302
    assert op.get("/operator").status_code == 200
    assert op.get("/driver").status_code == 403
    assert op.post("/operator/trips/new", data={}).status_code == 400
    for i in range(10):
        assert post(op, "/operator/trips/new", origin="Dallas", destination="Waco",
                    package=f"Fleet package {i}", priority=str(5-i%5),
                    vehicle_id=str(vids[i%3])).status_code == 302
    rows = services.list_trips()
    assert len(rows) == 10
    assert {t["package"] for t in rows} == {f"Fleet package {i}" for i in range(10)}
    assert all(t["path"] == ["Dallas", "Waco"] and t["miles"] == 95 for t in rows)
    assert post(op, "/operator/trips/new", origin="Dallas", destination="El Paso",
                priority="1", vehicle_id=str(vids[0])).status_code == 302
    assert len(services.list_trips()) == 10

    for i, vid in enumerate(vids):
        driver = app.test_client()
        assert login(driver, f"fleetdriver{i}").status_code == 302
        assert driver.get("/driver").status_code == 200
        assert driver.get("/operator").status_code == 403
        queue = services.list_trips_for_vehicle(vid)
        assert len(queue) == (4 if i == 0 else 3)
        assert [(t["priority"], t["id"]) for t in queue] == sorted((t["priority"], t["id"]) for t in queue)
        foreign = next(t for t in rows if t["vehicle_id"] != vid)
        assert driver.get(f'/trips/{foreign["id"]}').status_code == 404
        assert post(driver, f'/trips/{foreign["id"]}/status', status="Picked Up").status_code == 404
        first = queue[0]["id"]
        for later in queue[1:]:
            post(driver, f'/trips/{later["id"]}/status', status="Picked Up")
            assert services.get_trip(later["id"])["status"] == "Assigned"
        assert post(driver, f"/trips/{first}/status", status="Delivered").status_code == 302
        assert services.get_trip(first)["status"] == "Assigned"
        for t in queue:
            tid = t["id"]
            for status in ("Picked Up", "In Transit", "Delivered"):
                assert post(driver, f"/trips/{tid}/status", status=status).status_code == 302
                assert services.get_trip(tid)["status"] == status
                if status == "Picked Up":
                    assert services.get_vehicle(vid)["status"] == "On Trip"
                    for other in services.list_trips_for_vehicle(vid):
                        if other["status"] == "Assigned":
                            post(driver, f'/trips/{other["id"]}/status', status="Picked Up")
                            assert services.get_trip(other["id"])["status"] == "Assigned"
                            break
            assert services.get_vehicle(vid)["status"] == "Available"
            assert services.get_vehicle(vid)["location"] == "Waco"
            assert len(services.get_trip(tid)["history"]) == 3
        assert post(driver, "/vehicle/location", city="Austin").status_code == 302
        assert services.get_vehicle(vid)["location"] == "Austin"

    monkeypatch.setattr(services, "_db_initialized", False)
    assert len(services.list_trips()) == 10
    assert all(t["status"] == "Delivered" for t in services.list_trips())
    assert all(services.get_vehicle(v)["location"] == "Austin" for v in vids)
