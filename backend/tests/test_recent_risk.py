from datetime import date

from fastapi.testclient import TestClient
from main import app
from services import recent_risk_service as recent

client = TestClient(app)

REQUEST = {
    "origin": {"lat": 12.9756, "lon": 77.6068},
    "destination": {"lat": 12.9716, "lon": 77.5946},
    "time": "2026-12-16T18:00:00+05:30",
    "preference": "balanced"
}


def test_three_month_window():
    assert recent.subtract_months(
        date(2026, 12, 16)
    ) == date(2026, 9, 16)


def test_month_end_handling():
    assert recent.subtract_months(
        date(2026, 5, 31)
    ) == date(2026, 2, 28)


def test_demo_snapshot():
    snapshot = recent.build_recent_snapshot("demo")

    assert snapshot["available"] is True
    assert snapshot["is_demo"] is True
    assert snapshot["window_start"] == "2026-09-16"
    assert snapshot["window_end"] == "2026-12-16"


def test_area_with_recorded_incidents():
    snapshot = recent.build_recent_snapshot("demo")

    result = recent.get_recent_risk(
        12.9755, 77.5955, snapshot
    )

    assert result["recent_incident_count"] == 2
    assert result["recent_status"] == "incidents_present"
    assert result["is_demo"] is True


def test_area_with_zero_recorded_incidents():
    snapshot = recent.build_recent_snapshot("demo")

    result = recent.get_recent_risk(
        12.9716, 77.5946, snapshot
    )

    assert result["recent_incident_count"] == 0
    assert result["recent_status"] == "incident_free"
    assert result["is_demo"] is True


def test_area_outside_recent_coverage():
    snapshot = recent.build_recent_snapshot("demo")

    result = recent.get_recent_risk(
        13.1, 77.7, snapshot
    )

    assert result["recent_incident_count"] is None
    assert result["recent_status"] == "unknown"


def test_missing_actual_data(monkeypatch, tmp_path):
    monkeypatch.setattr(recent, "DATA_DIR", tmp_path)

    snapshot = recent.build_recent_snapshot("actual")

    result = recent.get_recent_risk(
        12.9716, 77.5946, snapshot
    )

    assert snapshot["available"] is False
    assert result["recent_incident_count"] is None
    assert result["recent_status"] == "unknown"
    assert result["is_demo"] is False


def test_expired_coverage():
    snapshot = recent.build_recent_snapshot(
        "demo", reference_date=date(2027, 1, 16)
    )

    assert snapshot["available"] is False


def test_incomplete_coverage(monkeypatch):
    metadata, incidents = recent.load_recent_data("demo")
    metadata["complete_coverage"] = False

    monkeypatch.setattr(
        recent,
        "load_recent_data",
        lambda mode: (metadata, incidents)
    )

    snapshot = recent.build_recent_snapshot("demo")

    assert snapshot["available"] is False


def test_demo_incident_free_route(monkeypatch):
    monkeypatch.setenv("SAFEHER_RECENT_MODE", "demo")

    response = client.post("/routing/", json=REQUEST)

    assert response.status_code == 200

    data = response.json()

    assert data["recent_data_available"] is True
    assert data["recent_is_demo"] is True
    assert data["recent_route_available"] is True

    routes = [
        route for route in data["routes"]
        if route["route_type"] == "recent_incident_free"
    ]

    assert len(routes) == 1
    assert routes[0]["recent_incident_count"] == 0
    assert routes[0]["recent_status"] == "incident_free"


def test_actual_mode_without_data(monkeypatch, tmp_path):
    monkeypatch.setenv("SAFEHER_RECENT_MODE", "actual")
    monkeypatch.setattr(recent, "DATA_DIR", tmp_path)

    response = client.post("/routing/", json=REQUEST)

    assert response.status_code == 200

    data = response.json()

    assert data["recent_data_available"] is False
    assert data["recent_route_available"] is False
    assert data["recent_is_demo"] is False

    for route in data["routes"]:
        assert route["route_type"] != "recent_incident_free"
        assert route["recent_incident_count"] is None
        assert route["recent_status"] == "unknown"


def test_historical_scores_unchanged(monkeypatch, tmp_path):
    monkeypatch.setenv("SAFEHER_RECENT_MODE", "demo")

    demo_response = client.post("/routing/", json=REQUEST)
    assert demo_response.status_code == 200

    monkeypatch.setenv("SAFEHER_RECENT_MODE", "actual")
    monkeypatch.setattr(recent, "DATA_DIR", tmp_path)

    actual_response = client.post("/routing/", json=REQUEST)
    assert actual_response.status_code == 200

    demo_scores = {
        route["route_type"]: route["risk_score"]
        for route in demo_response.json()["routes"]
        if route["route_type"] != "recent_incident_free"
    }

    actual_scores = {
        route["route_type"]: route["risk_score"]
        for route in actual_response.json()["routes"]
    }

    assert len(actual_scores) == 3
    assert demo_scores == actual_scores


def test_invalid_csv_headers(monkeypatch, tmp_path):
    import json

    metadata, _ = recent.load_recent_data("demo")

    (tmp_path / "demo_coverage.json").write_text(
        json.dumps(metadata), encoding="utf-8"
    )

    (tmp_path / "demo_incidents.csv").write_text(
        "incorrect,columns\n", encoding="utf-8"
    )

    monkeypatch.setattr(recent, "DATA_DIR", tmp_path)

    snapshot = recent.build_recent_snapshot("demo")

    assert snapshot["available"] is False

    result = recent.get_recent_risk(
        12.9716, 77.5946, snapshot
    )

    assert result["recent_status"] == "unknown"
    assert result["recent_incident_count"] is None


def test_invalid_coverage_metadata(monkeypatch, tmp_path):
    (tmp_path / "demo_coverage.json").write_text(
        "[]", encoding="utf-8"
    )

    (tmp_path / "demo_incidents.csv").write_text(
        "date,latitude,longitude\n", encoding="utf-8"
    )

    monkeypatch.setattr(recent, "DATA_DIR", tmp_path)

    snapshot = recent.build_recent_snapshot("demo")

    assert snapshot["available"] is False
