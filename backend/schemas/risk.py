from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel, Field


class RiskRequest(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)
    time: datetime


class RecentRisk(BaseModel):

    recent_incident_count: Optional[int] = Field(
        default=None, ge=0
    )

    recent_status: Literal[
        "incident_free",
        "incidents_present",
        "unknown"
    ] = "unknown"

    window_start: Optional[str] = None
    window_end: Optional[str] = None

    is_demo: bool = False

    message: str = "Recent incident data unavailable"


class RiskResponse(BaseModel):
    lat: float
    lon: float
    time: datetime

    risk_score: Optional[float] = Field(
        default=None, ge=0, le=1
    )

    risk_level: Literal[
        "low", "medium", "high", "unknown"
    ]

    model_version: Optional[str] = None
    data_timestamp: Optional[datetime] = None
    coverage: str
    limitations: str
    is_mock: bool = True

    recent_risk: Optional[RecentRisk] = None


class RiskZone(BaseModel):
    cell_lat: float
    cell_lon: float
    cell_size: float = 0.005

    risk_score: Optional[float] = Field(
        default=None, ge=0, le=1
    )

    risk_level: Literal[
        "low", "medium", "high", "unknown"
    ]

    coverage: str

    recent_risk: Optional[RecentRisk] = None


class RiskZonesResponse(BaseModel):
    zones: list[RiskZone]
    total_zones: int
    model_version: str
    data_timestamp: datetime
    limitations: str
    is_mock: bool = False