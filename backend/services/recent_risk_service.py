import csv
import json
import math
import calendar
import os

from pathlib import Path
from datetime import date


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = PROJECT_ROOT / "module-b" / "recent_data"

CELL_DEG = 0.005


def subtract_months(value, months=3):

    month_index = value.year * 12 + value.month - 1 - months

    year, month = divmod(month_index, 12)
    month += 1

    day = min(
        value.day,
        calendar.monthrange(year, month)[1]
    )

    return date(year, month, day)


def get_cell_key(lat, lon):

    return (
        round(
            math.floor(lat / CELL_DEG + 1e-9)
            * CELL_DEG, 6
        ),
        round(
            math.floor(lon / CELL_DEG + 1e-9)
            * CELL_DEG, 6
        )
    )


def load_recent_data(mode="actual"):

    if mode not in ("actual", "demo"):
        raise ValueError("Invalid recent risk mode")

    incident_file = DATA_DIR / f"{mode}_incidents.csv"
    coverage_file = DATA_DIR / f"{mode}_coverage.json"

    if not incident_file.exists() or not coverage_file.exists():
        return None, []

    with coverage_file.open(
        encoding="utf-8-sig"
    ) as file:

        metadata = json.load(file)

    if not isinstance(metadata, dict):
        raise ValueError("Invalid coverage metadata")

    if metadata.get("mode") != mode:
        raise ValueError("Dataset mode mismatch")

    if metadata.get("is_synthetic") is not (mode == "demo"):
        raise ValueError("Invalid dataset provenance")

    incidents = []

    with incident_file.open(
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file, strict=True)

        required = {"date", "latitude", "longitude"}

        if not required.issubset(reader.fieldnames or []):
            raise ValueError("Missing required incident columns")

        for row in reader:

            if None in row or any(row.get(key) is None for key in required):
                raise ValueError("Malformed incident record")

            lat = float(row["latitude"])
            lon = float(row["longitude"])

            if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                raise ValueError("Invalid coordinates")

            incidents.append({
                "date": date.fromisoformat(row["date"]),
                "latitude": lat,
                "longitude": lon
            })

    return metadata, incidents


def build_recent_snapshot(mode=None, reference_date=None):

    mode = mode or os.getenv(
        "SAFEHER_RECENT_MODE", "actual"
    )

    end_date = reference_date or date.today()

    snapshot = {
        "mode": mode,
        "is_demo": mode == "demo",
        "available": False,
        "counts": {},
        "study_area": None,
        "window_start": None,
        "window_end": end_date.isoformat()
    }

    try:

        metadata, incidents = load_recent_data(mode)

        if metadata is None:
            return snapshot

        if mode == "demo" and reference_date is None:

            end_date = date.fromisoformat(
                metadata["reference_date"]
            )

        start_date = subtract_months(end_date)

        snapshot["window_start"] = start_date.isoformat()
        snapshot["window_end"] = end_date.isoformat()

        coverage_start = date.fromisoformat(
            metadata["coverage_start"]
        )

        coverage_end = date.fromisoformat(
            metadata["coverage_end"]
        )

        if (
            metadata.get("complete_coverage") is not True
            or coverage_start > start_date
            or coverage_end < end_date
            or metadata.get("cell_deg") != CELL_DEG
        ):
            return snapshot

        area = metadata["study_area"]

        if not (
            -90 <= area["lat_min"] < area["lat_max"] <= 90
            and -180 <= area["lon_min"] < area["lon_max"] <= 180
        ):
            return snapshot

        counts = {}

        for incident in incidents:

            if start_date <= incident["date"] <= end_date:

                key = get_cell_key(
                    incident["latitude"],
                    incident["longitude"]
                )

                counts[key] = counts.get(key, 0) + 1

        snapshot["available"] = True
        snapshot["counts"] = counts
        snapshot["study_area"] = area

    except (OSError, ValueError, KeyError, TypeError, csv.Error):

        return snapshot

    return snapshot


def get_recent_risk(lat, lon, snapshot=None):

    if snapshot is None:
        snapshot = build_recent_snapshot()

    result = {
        "recent_incident_count": None,
        "recent_status": "unknown",
        "window_start": snapshot["window_start"],
        "window_end": snapshot["window_end"],
        "is_demo": snapshot["is_demo"],
        "message": "Recent incident data unavailable"
    }

    if not snapshot["available"]:
        return result

    area = snapshot["study_area"]

    cell_lat, cell_lon = get_cell_key(lat, lon)

    if not (
        area["lat_min"] <= cell_lat
        and cell_lat + CELL_DEG <= area["lat_max"] + 1e-9
        and area["lon_min"] <= cell_lon
        and cell_lon + CELL_DEG <= area["lon_max"] + 1e-9
    ):
        return result

    count = snapshot["counts"].get(
        (cell_lat, cell_lon), 0
    )

    result["recent_incident_count"] = count

    prefix = "DEMO: " if snapshot["is_demo"] else ""

    if count == 0:

        result["recent_status"] = "incident_free"

        result["message"] = (
            prefix
            + "No recorded incidents in the last 3 months"
        )

    else:

        result["recent_status"] = "incidents_present"

        result["message"] = (
            prefix
            + f"{count} recorded incident(s) "
            + "in the last 3 months"
        )

    return result