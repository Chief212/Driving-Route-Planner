import database
import services
import routing
from app import app
from werkzeug.security import check_password_hash

def test_real_workflow(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_NAME", str(tmp_path / "acceptance.db"))
    monkeypatch.setattr(services, "DEMO_ONLY", False)
    monkeypatch.setattr(services, "STRICT_MODE", True)
    monkeypatch.setattr(services, "_db_initialized", False)
    monkeypatch.setattr(services, "_graph_cache", None)
    graph_path = tmp_path / "graph.pkl"
    routing.build_sample_graph().save(graph_path)
    monkeypatch.setattr(services, "_GRAPH_PATH", graph_path)
    database.initialize_database()
    vehicle = database.save_vehicle({"vehicle_name": "Acceptance Truck", "location": "Dallas"})
    operator = database.create_user("operator", "test-operator-password", "operator")
    driver = database.create_user("driver", "test-driver-password", "driver", vehicle)
    assert check_password_hash(services.get_user_by_username("operator")["password_hash"], "test-operator-password")
    with app.test_client() as client:
        with client.session_transaction() as session:
            session["username"] = "operator"
            session["_csrf"] = "test-token"
        assert client.get("/operator").status_code == 200
        for i in range(10):
            response = client.post("/operator/trips/new", data={"_csrf": "test-token", "origin": "Dallas", "destination": "Waco", "package": f"Package {i}", "priority": "2", "vehicle_id": str(vehicle)})
            assert response.status_code == 302
        rows = services.list_trips()
        assert len(rows) == 10
        tid = rows[-1]["id"]
        assert services.get_trip(tid)["package"] == "Package 0"
        with client.session_transaction() as session:
            session["username"] = "driver"
        for status in ("Picked Up", "In Transit", "Delivered"):
            assert client.post(f"/trips/{tid}/status", data={"_csrf": "test-token", "status": status}).status_code == 302
        assert client.get(f"/trips/{tid}").status_code == 200
    monkeypatch.setattr(services, "_db_initialized", False)
    trip = services.get_trip(tid)
    assert trip["status"] == "Delivered"
    assert len(trip["history"]) == 3
    assert trip["path"] == ["Dallas", "Waco"]
    assert len(services.list_trips()) == 10
