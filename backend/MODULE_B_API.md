# SafeHer - Module B Backend API

## 1. Overview

Module B provides location-based safety risk estimation
and risk-aware route recommendations for women passengers.

The backend is developed using FastAPI and Python.

## 2. Base URL

http://127.0.0.1:8000

Swagger Documentation:
http://127.0.0.1:8000/docs

## 3. Safety Risk API

Endpoint: GET /risk/

### Input Parameters

- lat: Latitude (-90 to 90)
- lon: Longitude (-180 to 180)
- time: Travel date and time in ISO 8601 format

### Sample Response

```json
{
  "lat": 13.1007,
  "lon": 77.5963,
  "time": "2026-12-03T18:00:00+05:30",
  "risk_score": null,
  "risk_level": "unknown",
  "model_version": null,
  "data_timestamp": null,
  "coverage": "Not evaluated",
  "limitations": "Risk estimation is unavailable until the ML model and safety dataset are integrated.",
  "is_mock": true
}
```

## 4. Route Recommendation API

Endpoint: POST /routing/

### Sample Request

```json
{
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
```

### Route Preferences

- shortest: Minimum travel distance.
- lower_risk: Lower estimated risk.
- balanced: Combination of distance and estimated risk.

### Sample Response

```json
{
  "origin": {
    "lat": 13.1007,
    "lon": 77.5963
  },
  "destination": {
    "lat": 13.0358,
    "lon": 77.597
  },
  "routes": [],
  "model_version": null,
  "data_timestamp": null,
  "limitations": "Route recommendations are unavailable until the road network and risk model are integrated.",
  "is_mock": true
}
```

## 5. HTTP Status Codes

- 200: Successful request.
- 400: Identical origin and destination.
- 422: Invalid or missing input.
- 500: Internal server error.

## 6. Team Dependencies

### Member 1 - Frontend

- Connect the map interface to both APIs.
- Display risk levels and route alternatives.
- Handle loading states and error messages.
- Display unavailable risk information clearly.

### Member 3 - Geospatial

Required deliverables:

- Road network graph.
- Node and edge coordinates.
- Edge distances in metres.
- Coordinate reference system details.
- Spatial lookup and edge risk mapping.
- Graph loading instructions.

### Member 4 - Data and ML

Required deliverables:

- Trained model or prediction interface.
- Required input features and preprocessing.
- Risk score interpretation and thresholds.
- Model version.
- Dataset timestamp and geographical coverage.
- Model evaluation results and limitations.

The proposed risk score range is 0 to 1.
The final interpretation must be agreed with Member 4.

## 7. Backend Architecture

Frontend -> API Routes -> Service Layer

Risk service connects to the ML model.
Routing service connects to the road network
and estimated risk information.

## 8. Running the Backend

From the backend directory:

```bash
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload
```

## 9. Automated Testing

```bash
python -m pytest tests -v
```

Current test results:

- Risk API: 6 passed
- Routing API: 6 passed
- Total: 12 passed

## 10. Current Development Status

- API contracts: Completed
- Input validation: Completed
- Service layer: Completed
- Basic error handling: Completed
- Initial automated testing: Completed
- ML model connection: Pending
- Road network connection: Pending
- Actual risk estimation: Pending
- Actual route calculation: Pending
- Final integration testing: Pending

## 11. Safety Limitations

The current APIs return placeholder responses.

Risk scores represent estimated reported-incident
patterns, not the probability of personal harm.

Recommended routes cannot guarantee personal safety.

Unknown risk must not be displayed as low risk.