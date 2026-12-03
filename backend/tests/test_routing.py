from fastapi.testclient import TestClient
from main import app
from copy import deepcopy

client = TestClient(app)

VALID_REQUEST = {
    "origin": {
        "lat": 13.1007,
        "lon": 77.5963
    },
    "destination": {
        "lat": 13.0358,
        "lon": 77.5970
    },
    "time": "2026-12-03T18:00:00+05:30",
    "preference": "balanced"
}


def test_valid_route_request():
    response = client.post("/routing/", json=VALID_REQUEST)
    assert response.status_code == 200


def test_invalid_coordinates():
    data = deepcopy(VALID_REQUEST)
    data["origin"]["lat"] = 100

    response = client.post("/routing/", json=data)
    assert response.status_code == 422


def test_same_origin_destination():
    data = deepcopy(VALID_REQUEST)
    data["destination"] = data["origin"].copy()

    response = client.post("/routing/", json=data)
    assert response.status_code == 400


def test_invalid_preference():
    data = deepcopy(VALID_REQUEST)
    data["preference"] = "invalid"

    response = client.post("/routing/", json=data)
    assert response.status_code == 422


def test_missing_required_fields():
    response = client.post("/routing/", json={})
    assert response.status_code == 422


def test_empty_route_response():
    response = client.post("/routing/", json=VALID_REQUEST)

    assert response.status_code == 200

    data = response.json()

    assert data["routes"] == []
    assert data["is_mock"] is True