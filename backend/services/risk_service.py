from schemas.risk import RiskRequest, RiskResponse


def calculate_risk(request: RiskRequest) -> RiskResponse:

    return RiskResponse(
        lat=request.lat,
        lon=request.lon,
        time=request.time,
        risk_score=None,
        risk_level="unknown",
        model_version=None,
        data_timestamp=None,
        coverage="Not evaluated",
        limitations=(
            "Risk estimation is unavailable until "
            "the ML model and safety dataset are integrated."
        ),
        is_mock=True
    )