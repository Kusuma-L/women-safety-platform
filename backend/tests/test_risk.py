from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

VALID_PARAMS = {
    "lat": 13.1007,
    "lon": 77.5963,
    "time": "2026-12-03T18:00:00+05:30"
}


def test_valid_risk_request():
    response = client.get("/risk/", params=VALID_PARAMS)
    assert response.status_code == 200


def test_invalid_latitude():
    params = {**VALID_PARAMS, "lat": 100}
    response = client.get("/risk/", params=params)
    assert response.status_code == 422


def test_invalid_longitude():
    params = {**VALID_PARAMS, "lon": 200}
    response = client.get("/risk/", params=params)
    assert response.status_code == 422


def test_missing_parameters():
    response = client.get("/risk/")
    assert response.status_code == 422


def test_invalid_datetime():
    params = {**VALID_PARAMS, "time": "invalid"}
    response = client.get("/risk/", params=params)
    assert response.status_code == 422


def test_unknown_risk_response():
    response = client.get("/risk/", params=VALID_PARAMS)

    assert response.status_code == 200

    data = response.json()

    assert data["risk_score"] is None
    assert data["risk_level"] == "unknown"
    assert data["is_mock"] is True