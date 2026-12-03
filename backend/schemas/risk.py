from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel, Field


class RiskRequest(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)
    time: datetime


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