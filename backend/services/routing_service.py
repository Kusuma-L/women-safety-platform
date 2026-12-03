from schemas.routing import RouteRequest, RouteResponse


def calculate_routes(request: RouteRequest) -> RouteResponse:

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