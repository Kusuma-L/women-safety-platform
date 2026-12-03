import logging
from datetime import datetime
from fastapi import APIRouter, Query, HTTPException
from schemas.risk import RiskRequest, RiskResponse
from services.risk_service import calculate_risk

logger = logging.getLogger(__name__)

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
    request = RiskRequest(
        lat=lat,
        lon=lon,
        time=time
    )

    try:
        return calculate_risk(request)

    except HTTPException:
        raise

    except Exception:
        logger.exception("Risk estimation failed")

        raise HTTPException(
            status_code=500,
            detail="Unable to process risk estimation."
        )