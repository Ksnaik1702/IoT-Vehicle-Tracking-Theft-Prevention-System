"""
Step 7 — Cloud Analytics & Route History
Supports filtering GPS logs by date/time, minimum speed, and computing
total distance (km), average speed (km/h), and idle time (seconds).
"""

import json
import math
from datetime import datetime
from pathlib import Path
from typing import Any


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def filter_route(
    records: list[dict[str, Any]],
    start_iso: str | None = None,
    end_iso: str | None = None,
    min_speed: float | None = None,
) -> list[dict[str, Any]]:
    """Filter route records by ISO-8601 timestamp range and minimum speed."""
    start_dt = datetime.fromisoformat(start_iso) if start_iso else None
    end_dt = datetime.fromisoformat(end_iso) if end_iso else None

    filtered: list[dict[str, Any]] = []
    for rec in records:
        ts = datetime.fromisoformat(rec["timestamp"])
        if start_dt and ts < start_dt:
            continue
        if end_dt and ts > end_dt:
            continue
        if min_speed is not None and float(rec.get("speed", 0.0)) < min_speed:
            continue
        filtered.append(rec)
    return filtered


def summarize_route(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute total distance (km), average speed (km/h), max speed, and idle time (s)."""
    if not records:
        return {
            "total_distance_km": 0.0,
            "avg_speed_kmh": 0.0,
            "max_speed_kmh": 0.0,
            "idle_seconds": 0,
            "point_count": 0,
        }

    total_distance = 0.0
    idle_seconds = 0
    speeds = [float(r.get("speed", 0.0)) for r in records]

    for i in range(1, len(records)):
        prev, curr = records[i - 1], records[i]
        total_distance += haversine_km(prev["lat"], prev["lon"], curr["lat"], curr["lon"])
        dt = max(
            0,
            int(
                (
                    datetime.fromisoformat(curr["timestamp"])
                    - datetime.fromisoformat(prev["timestamp"])
                ).total_seconds()
            ),
        )
        if float(curr.get("speed", 0.0)) < 1.0:
            idle_seconds += dt

    return {
        "total_distance_km": round(total_distance, 4),
        "avg_speed_kmh": round(sum(speeds) / len(speeds), 2),
        "max_speed_kmh": round(max(speeds), 2),
        "idle_seconds": idle_seconds,
        "point_count": len(records),
    }


def export_influx_line_protocol(vehicle_id: str, records: list[dict[str, Any]]) -> list[str]:
    """Format GPS records as InfluxDB Line Protocol for time-series ingestion."""
    lines: list[str] = []
    for rec in records:
        ts_ns = int(datetime.fromisoformat(rec["timestamp"]).timestamp() * 1_000_000_000)
        locked = str(bool(rec.get("locked", False))).lower()
        lines.append(
            f"vehicle_telemetry,vehicle_id={vehicle_id} "
            f"lat={rec['lat']},lon={rec['lon']},speed={rec['speed']},locked={locked} {ts_ns}"
        )
    return lines


if __name__ == "__main__":
    sample_path = Path(__file__).with_name("sample_route.json")
    if sample_path.exists():
        data = json.loads(sample_path.read_text(encoding="utf-8"))
        print(json.dumps(summarize_route(data), indent=2))
