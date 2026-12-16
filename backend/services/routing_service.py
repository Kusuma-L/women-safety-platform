import math
from pathlib import Path
from functools import lru_cache
from datetime import datetime

import networkx as nx

from pyproj import Transformer
from shapely import wkt
from shapely.geometry import LineString, box
from fastapi import HTTPException

from schemas.routing import (
    Location,
    RouteRequest,
    RouteResponse,
    RouteOption
)

from services.risk_service import get_cell_risk

from services.recent_risk_service import (
    build_recent_snapshot,
    get_recent_risk,
    get_cell_key,
    CELL_DEG
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

GRAPH_FILE = PROJECT_ROOT / "bengaluru_road_graph.graphml"

CENTER_LAT = 12.9716
CENTER_LON = 77.5946
STUDY_RADIUS = 3000
MAX_SNAP_DISTANCE = 300

TO_METRIC = Transformer.from_crs(
    "EPSG:4326", "EPSG:32643", always_xy=True
)

TO_GEO = Transformer.from_crs(
    "EPSG:32643", "EPSG:4326", always_xy=True
)

CENTER_X, CENTER_Y = TO_METRIC.transform(
    CENTER_LON, CENTER_LAT
)


def get_edge_line(graph, u, v, data):

    start = (
        float(graph.nodes[u]["x"]),
        float(graph.nodes[u]["y"])
    )

    end = (
        float(graph.nodes[v]["x"]),
        float(graph.nodes[v]["y"])
    )

    if data.get("geometry"):
        line = wkt.loads(data["geometry"])
    else:
        line = LineString([start, end])

    coords = list(line.coords)

    if math.dist(coords[-1], start) < math.dist(
        coords[0], start
    ):
        line = LineString(coords[::-1])

    return line


def get_line_cells(line):

    coordinates = [
        TO_GEO.transform(x, y)
        for x, y in line.coords
    ]

    geo_line = LineString(coordinates)

    min_lon, min_lat, max_lon, max_lat = (
        geo_line.bounds
    )

    min_lat_index = math.floor(
        min_lat / CELL_DEG
    ) - 1

    max_lat_index = math.floor(
        max_lat / CELL_DEG
    ) + 1

    min_lon_index = math.floor(
        min_lon / CELL_DEG
    ) - 1

    max_lon_index = math.floor(
        max_lon / CELL_DEG
    ) + 1

    cells = set()

    for i in range(
        min_lat_index, max_lat_index + 1
    ):

        for j in range(
            min_lon_index, max_lon_index + 1
        ):

            lat = round(i * CELL_DEG, 6)
            lon = round(j * CELL_DEG, 6)

            cell_polygon = box(
                lon,
                lat,
                round(lon + CELL_DEG, 6),
                round(lat + CELL_DEG, 6)
            )

            if geo_line.intersects(cell_polygon):

                cells.add((lat, lon))

    return frozenset(cells)


@lru_cache(maxsize=1)
def load_road_graph():

    raw_graph = nx.read_graphml(
        GRAPH_FILE, force_multigraph=True
    )

    if not raw_graph.is_directed():
        raise RuntimeError(
            "Expected a directed road graph"
        )

    graph = nx.MultiDiGraph()

    for node, data in raw_graph.nodes(data=True):

        x = float(data["x"])
        y = float(data["y"])

        if math.hypot(
            x - CENTER_X, y - CENTER_Y
        ) <= STUDY_RADIUS:

            graph.add_node(node, x=x, y=y)

    for u, v, key, data in raw_graph.edges(
        keys=True, data=True
    ):

        if u not in graph or v not in graph:
            continue

        length = float(data["length"])

        if not math.isfinite(length) or length <= 0:
            continue

        line = get_edge_line(
            raw_graph, u, v, data
        )

        if any(
            math.hypot(x - CENTER_X, y - CENTER_Y)
            > STUDY_RADIUS
            for x, y in line.coords
        ):
            continue

        sample_count = max(
            1, math.ceil(line.length / 50)
        )

        scores = []
        unknown = False

        for i in range(sample_count + 1):

            point = line.interpolate(
                i / sample_count,
                normalized=True
            )

            lon, lat = TO_GEO.transform(
                point.x, point.y
            )

            row = get_cell_risk(lat, lon)

            if row is None or not row["risk_score"]:
                unknown = True
            else:
                scores.append(
                    float(row["risk_score"])
                )

        risk = (
            None if unknown or not scores
            else sum(scores) / len(scores)
        )

        graph.add_edge(
            u,
            v,
            key=key,
            length=length,
            geometry=line,
            name=str(data.get("name") or "Unnamed road"),
            risk=risk,
            cells=get_line_cells(line),
            shortest=length,
            lower_risk=(
                length * (0.1 + risk)
                if risk is not None else None
            ),
            balanced=(
                length * (1 + 2 * risk)
                if risk is not None else None
            )
        )

    graph.remove_nodes_from(
        list(nx.isolates(graph))
    )

    return graph


def nearest_node(graph, location):

    x, y = TO_METRIC.transform(
        location.lon, location.lat
    )

    if math.hypot(
        x - CENTER_X, y - CENTER_Y
    ) > STUDY_RADIUS:

        raise HTTPException(
            status_code=400,
            detail="Location is outside the study area"
        )

    node = min(
        graph.nodes,
        key=lambda n: math.hypot(
            graph.nodes[n]["x"] - x,
            graph.nodes[n]["y"] - y
        )
    )

    distance = math.hypot(
        graph.nodes[node]["x"] - x,
        graph.nodes[node]["y"] - y
    )

    if distance > MAX_SNAP_DISTANCE:

        raise HTTPException(
            status_code=400,
            detail="No nearby road network node found"
        )

    return node


def assess_cells(cells, snapshot):

    if not snapshot["available"] or not cells:

        return {
            "recent_incident_count": None,
            "recent_status": "unknown"
        }

    total_incidents = 0

    for lat, lon in cells:

        result = get_recent_risk(
            lat + CELL_DEG / 2,
            lon + CELL_DEG / 2,
            snapshot
        )

        if result["recent_status"] == "unknown":

            return {
                "recent_incident_count": None,
                "recent_status": "unknown"
            }

        total_incidents += (
            result["recent_incident_count"]
        )

    return {
        "recent_incident_count": total_incidents,
        "recent_status": (
            "incident_free"
            if total_incidents == 0
            else "incidents_present"
        )
    }


def create_route(
    graph,
    source,
    target,
    route_type,
    snapshot=None,
    endpoint_cells=None
):

    if snapshot is None:
        snapshot = build_recent_snapshot()

    endpoint_cells = endpoint_cells or set()

    @lru_cache(maxsize=None)
    def assess_edge(cells):

        return assess_cells(cells, snapshot)

    def edge_weight(edge):

        if route_type == "recent_incident_free":

            result = assess_edge(edge["cells"])

            if result["recent_status"] == "incident_free":
                return edge["length"]

            return None

        return edge[route_type]

    def weight(u, v, edges):

        values = [
            value
            for edge in edges.values()
            if (value := edge_weight(edge)) is not None
        ]

        return min(values) if values else None

    try:

        path = nx.dijkstra_path(
            graph,
            source,
            target,
            weight=weight
        )

    except nx.NetworkXNoPath:
        return None

    total_distance = 0
    total_risk = 0
    unknown_risk = False

    geometry = []
    road_segments = []
    scored_metres = 0
    route_cells = set(endpoint_cells)

    for u, v in zip(path[:-1], path[1:]):

        candidates = [
            edge
            for edge in graph[u][v].values()
            if edge_weight(edge) is not None
        ]

        edge = min(
            candidates,
            key=edge_weight
        )

        length = edge["length"]

        total_distance += length

        route_cells.update(edge["cells"])

        if edge["risk"] is None:
            unknown_risk = True
        else:
            total_risk += length * edge["risk"]
            scored_metres += length

        segment_points = []

        for x, y in edge["geometry"].coords:

            lon, lat = TO_GEO.transform(x, y)

            segment_points.append([lat, lon])

            point = Location(lat=lat, lon=lon)

            if not geometry or geometry[-1] != point:
                geometry.append(point)

        road_segments.append({
            "name": edge.get("name") or "Unnamed road",
            "metres": length,
            "points": segment_points
        })

    coverage_pct = (
        round(scored_metres / total_distance * 100, 2)
        if total_distance > 0 else 0
    )

    risk_score = (
        None
        if unknown_risk or total_distance == 0
        else round(total_risk / total_distance, 4)
    )

    recent = assess_cells(
        route_cells, snapshot
    )

    if (
        route_type == "recent_incident_free"
        and recent["recent_status"] != "incident_free"
    ):
        return None

    return RouteOption(
        route_type=route_type,
        distance_km=round(
            total_distance / 1000, 3
        ),
        estimated_duration_min=None,
        risk_score=risk_score,
        geometry=geometry,
        coverage_pct=coverage_pct,
        road_segments=road_segments,
        recent_incident_count=(
            recent["recent_incident_count"]
        ),
        recent_status=recent["recent_status"],
        is_demo=snapshot["is_demo"]
    )


def calculate_routes(
    request: RouteRequest
) -> RouteResponse:

    graph = load_road_graph()

    source = nearest_node(
        graph, request.origin
    )

    target = nearest_node(
        graph, request.destination
    )

    if source == target:

        raise HTTPException(
            status_code=400,
            detail="Origin and destination are too close"
        )

    snapshot = build_recent_snapshot()

    endpoint_cells = {
        get_cell_key(
            request.origin.lat,
            request.origin.lon
        ),
        get_cell_key(
            request.destination.lat,
            request.destination.lon
        )
    }

    # Check the cells between selected locations
    # and their snapped road network nodes.

    for location, node in (
        (request.origin, source),
        (request.destination, target)
    ):

        x, y = TO_METRIC.transform(
            location.lon, location.lat
        )

        connector = LineString([
            (x, y),
            (
                graph.nodes[node]["x"],
                graph.nodes[node]["y"]
            )
        ])

        endpoint_cells.update(
            get_line_cells(connector)
        )

    endpoint_assessment = assess_cells(
        endpoint_cells, snapshot
    )

    routes = []

    preferences = [
        "shortest",
        "lower_risk",
        "balanced"
    ]

    if (
        snapshot["available"]
        and endpoint_assessment["recent_status"]
        == "incident_free"
    ):

        preferences.append(
            "recent_incident_free"
        )

    if request.preference in preferences:

        preferences.remove(request.preference)

        preferences.insert(
            0, request.preference
        )

    for route_type in preferences:

        route = create_route(
            graph,
            source,
            target,
            route_type,
            snapshot,
            endpoint_cells
        )

        if route is not None:
            routes.append(route)

    if not routes:

        raise HTTPException(
            status_code=404,
            detail="No connected route found"
        )

    recent_route_available = any(
        route.route_type == "recent_incident_free"
        for route in routes
    )

    if not snapshot["available"]:

        recent_message = (
            "Recent incident data unavailable."
        )

    elif recent_route_available:

        recent_message = (
            "A route with no recorded incidents "
            "in the assessed three-month period "
            "is available."
        )

    else:

        recent_message = (
            "No eligible recently incident-free "
            "route was found."
        )

    if snapshot["is_demo"]:

        recent_message = "DEMO: " + recent_message

    limitations = (
        "Historical relative risk estimates are "
        "not real-time predictions. "
        "Restricted to central Bengaluru. "
        "Historical risk-based routes exclude "
        "edges with unknown historical risk. "
        "Recent incident-free routes require "
        "complete recent data coverage. "
        "Absence of recorded incidents does not "
        "guarantee safety. "
        "Incident counts refer to traversed grid "
        "cells, not exact road locations. "
        "Some routes may be unavailable or identical. "
        "Routes are snapped to nearby road nodes. "
        "Off-network connectors are not verified "
        "as traversable roads. "
        "Road data: OpenStreetMap contributors."
    )

    if snapshot["is_demo"]:

        limitations += (
            " Recent incident assessment uses "
            "synthetic demonstration data only."
        )

    return RouteResponse(
        origin=request.origin,
        destination=request.destination,
        routes=routes,
        model_version="logreg-v1.0",
        data_timestamp=datetime.fromisoformat(
            "2023-12-31T23:59:59"
        ),
        limitations=limitations,
        is_mock=False,
        recent_data_available=snapshot["available"],
        recent_window_start=snapshot["window_start"],
        recent_window_end=snapshot["window_end"],
        recent_is_demo=snapshot["is_demo"],
        recent_route_available=recent_route_available,
        recent_message=recent_message
    )