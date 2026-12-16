from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel, Field


RouteType = Literal[
    "shortest",
    "lower_risk",
    "balanced",
    "recent_incident_free"
]


class Location(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)


class RouteRequest(BaseModel):
    origin: Location
    destination: Location
    time: datetime

    preference: RouteType = "balanced"


class RoadSegment(BaseModel):
    name: str
    metres: float = Field(ge=0)
    points: list[list[float]]


class RouteOption(BaseModel):
    route_type: RouteType

    distance_km: float = Field(ge=0)
    estimated_duration_min: Optional[float] = None

    risk_score: Optional[float] = Field(
        default=None, ge=0, le=1
    )

    geometry: list[Location]

    coverage_pct: Optional[float] = Field(
        default=None, ge=0, le=100
    )

    road_segments: list[RoadSegment] = Field(
        default_factory=list
    )

    recent_incident_count: Optional[int] = Field(
        default=None, ge=0
    )

    recent_status: Literal[
        "incident_free",
        "incidents_present",
        "unknown"
    ] = "unknown"

    is_demo: bool = False


class RouteResponse(BaseModel):
    origin: Location
    destination: Location
    routes: list[RouteOption]

    model_version: Optional[str] = None
    data_timestamp: Optional[datetime] = None
    limitations: str
    is_mock: bool = True

    recent_data_available: bool = False
    recent_window_start: Optional[str] = None
    recent_window_end: Optional[str] = None
    recent_is_demo: bool = False
    recent_route_available: bool = False

    recent_message: str = (
        "Recent incident data unavailable"
    )