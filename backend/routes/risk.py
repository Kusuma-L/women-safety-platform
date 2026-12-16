import logging

from datetime import datetime
from fastapi import APIRouter, Query, HTTPException

from schemas.risk import (
    RiskRequest,
    RiskResponse,
    RiskZonesResponse,
    RecentRisk
)

from services.risk_service import (
    calculate_risk,
    get_risk_zones
)

from services.recent_risk_service import (
    build_recent_snapshot,
    get_recent_risk
)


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

        response = calculate_risk(request)

        snapshot = build_recent_snapshot()

        response.recent_risk = RecentRisk(
            **get_recent_risk(lat, lon, snapshot)
        )

        if snapshot["is_demo"]:
            response.limitations += (
                " Recent incident assessment uses "
                "synthetic demonstration data."
            )

        response.limitations += (
            " Absence of recorded incidents does not "
            "guarantee safety."
        )

        return response

    except HTTPException:
        raise

    except Exception:
        logger.exception("Risk estimation failed")

        raise HTTPException(
            status_code=500,
            detail="Unable to process risk estimation."
        )


@router.get("/zones", response_model=RiskZonesResponse)
def list_risk_zones():

    try:

        response = RiskZonesResponse.model_validate(
            get_risk_zones()
        )

        snapshot = build_recent_snapshot()

        for zone in response.zones:

            center_lat = zone.cell_lat + zone.cell_size / 2
            center_lon = zone.cell_lon + zone.cell_size / 2

            zone.recent_risk = RecentRisk(
                **get_recent_risk(
                    center_lat,
                    center_lon,
                    snapshot
                )
            )

        if snapshot["is_demo"]:
            response.limitations += (
                " Recent incident assessment uses "
                "synthetic demonstration data."
            )

        response.limitations += (
            " Absence of recorded incidents does not "
            "guarantee safety."
        )

        return response

    except Exception:
        logger.exception("Risk zone loading failed")

        raise HTTPException(
            status_code=500,
            detail="Unable to load risk zones."
        )