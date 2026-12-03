from fastapi import APIRouter
from schemas.routing import RouteRequest, RouteResponse

router = APIRouter(
    prefix="/routing",
    tags=["Route Recommendation"]
)


@router.post("/", response_model=RouteResponse)
def recommend_route(request: RouteRequest):

    return RouteResponse(
        origin=request.origin,
        destination=request.destination,
        routes=[],
        model_version=None,
        data_timestamp=None,
        limitations=(
            "Route recommendations are unavailable until "
            "the road network and risk model are integrated."
        ),
        is_mock=True
    )