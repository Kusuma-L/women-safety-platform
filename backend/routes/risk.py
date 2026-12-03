from datetime import datetime
from fastapi import APIRouter, Query
from schemas.risk import RiskResponse

router = APIRouter(
    prefix="/risk",
    tags=["Safety Risk"]
)


@router.get("/", response_model=RiskResponse)
def get_risk(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
    time: datetime = Query(...)
):
    return RiskResponse(
        lat=lat,
        lon=lon,
        time=time,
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