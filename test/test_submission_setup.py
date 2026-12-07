import database
import services
import initialize_fleet
from app import app


def test_documented_fresh_install(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_NAME", str(tmp_path / "evaluation.db"))
    monkeypatch.setattr(services, "DEMO_ONLY", False)
    monkeypatch.setattr(services, "STRICT_MODE", False)
    monkeypatch.setattr(services, "_db_initialized", False)
    monkeypatch.setattr(services, "_graph_cache", None)
    monkeypatch.setattr(services, "_GRAPH_PATH", tmp_path / "missing.pkl")
    monkeypatch.setenv("OPERATOR_PASSWORD", "OperatorDemo2026!")
    for i in range(1, 4):
        monkeypatch.setenv(f"DRIVER{i}_PASSWORD", f"DriverDemo2026!{i}")
    initialize_fleet.initialize()
    initialize_fleet.initialize()
    assert len(database.get_vehicles()) == 3
    for username, password, dashboard in [
        ("operator", "OperatorDemo2026!", "/operator"),
        *[(f"driver{i}", f"DriverDemo2026!{i}", "/driver") for i in range(1, 4)]
    ]:
        client = app.test_client()
        client.get("/login")
        with client.session_transaction() as session:
            token = session["_csrf"]
        assert client.post("/login", data={"username": username,
            "password": password, "_csrf": token}).status_code == 302
        assert client.get(dashboard).status_code == 200
