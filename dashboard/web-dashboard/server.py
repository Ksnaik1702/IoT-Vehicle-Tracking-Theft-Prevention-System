"""
Local IoT Vehicle Tracking & Theft Prevention Server (Steps 5, 6, 7, 8, 10)
Zero external dependencies - uses Python standard library.
Run: python dashboard/web-dashboard/server.py
"""

import json
import math
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

WEB_DIR = Path(__file__).resolve().parent

DEFAULT_BASE_LAT = 12.9716
DEFAULT_BASE_LON = 77.5946
DEFAULT_GEOFENCE_DEG = 0.002  # ~200 m radius as in Step 6 Node-RED snippet


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute great-circle distance in kilometers between two GPS points."""
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def check_theft_and_geofence(
    lat: float,
    lon: float,
    speed: float,
    locked: bool,
    base_lat: float = DEFAULT_BASE_LAT,
    base_lon: float = DEFAULT_BASE_LON,
    threshold_deg: float = DEFAULT_GEOFENCE_DEG,
) -> list[str]:
    """Step 6 theft detection: geofence radius + speed > 5 km/h while LOCKED."""
    alerts: list[str] = []
    dist = math.sqrt((lat - base_lat) ** 2 + (lon - base_lon) ** 2)
    if dist > threshold_deg:
        alerts.append(f"⚠️ Vehicle Moved Outside Zone (dist={dist:.4f}°)")
    if locked and speed > 5.0:
        alerts.append(
            f"🚨 THEFT ALERT: Vehicle moving at {speed:.1f} km/h while Engine LOCKED!"
        )
    return alerts


def compute_route_analytics(history: list[dict[str, Any]]) -> dict[str, Any]:
    """Step 7 analytics: total distance (km), average speed (km/h), idle time (s)."""
    if not history:
        return {"total_distance_km": 0.0, "avg_speed_kmh": 0.0, "idle_seconds": 0, "points": 0}

    total_dist = 0.0
    speeds = [float(p.get("speed", 0.0)) for p in history]
    idle_seconds = 0

    for i in range(1, len(history)):
        prev, curr = history[i - 1], history[i]
        total_dist += haversine_km(prev["lat"], prev["lon"], curr["lat"], curr["lon"])
        try:
            t1 = datetime.fromisoformat(prev["timestamp"])
            t2 = datetime.fromisoformat(curr["timestamp"])
            dt = max(0, int((t2 - t1).total_seconds()))
        except (KeyError, ValueError):
            dt = 0
        if float(curr.get("speed", 0.0)) < 1.0:
            idle_seconds += dt

    avg_speed = sum(speeds) / len(speeds)
    return {
        "total_distance_km": round(total_dist, 4),
        "avg_speed_kmh": round(avg_speed, 2),
        "idle_seconds": idle_seconds,
        "points": len(history),
    }


class VehicleState:
    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self.lat = DEFAULT_BASE_LAT
        self.lon = DEFAULT_BASE_LON
        self.speed = 0.0
        self.locked = False
        self.status = "Engine Unlocked"
        self.base_lat = DEFAULT_BASE_LAT
        self.base_lon = DEFAULT_BASE_LON
        self.threshold_deg = DEFAULT_GEOFENCE_DEG
        self.alerts: list[dict[str, str]] = []
        self.history: list[dict[str, Any]] = [
            {
                "lat": self.lat,
                "lon": self.lon,
                "speed": 0.0,
                "locked": False,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        ]

    def update_telemetry(self, lat: float, lon: float, speed: float) -> dict[str, Any]:
        self.lat = lat
        self.lon = lon
        self.speed = speed
        ts = datetime.now(timezone.utc).isoformat()
        self.history.append(
            {
                "lat": lat,
                "lon": lon,
                "speed": speed,
                "locked": self.locked,
                "timestamp": ts,
            }
        )
        new_alerts = check_theft_and_geofence(
            lat, lon, speed, self.locked, self.base_lat, self.base_lon, self.threshold_deg
        )
        for msg in new_alerts:
            self.alerts.insert(0, {"timestamp": ts, "message": msg})
        self.alerts = self.alerts[:25]
        return self.to_dict()

    def set_control(self, command: str) -> dict[str, Any]:
        cmd = command.strip().upper()
        if cmd == "LOCK":
            self.locked = True
            self.status = "Engine Locked"
        elif cmd == "UNLOCK":
            self.locked = False
            self.status = "Engine Unlocked"
        else:
            raise ValueError(f"Unsupported command: {command}")
        return self.to_dict()

    def to_dict(self) -> dict[str, Any]:
        return {
            "lat": self.lat,
            "lon": self.lon,
            "speed": self.speed,
            "locked": self.locked,
            "status": self.status,
            "geofence": {
                "base_lat": self.base_lat,
                "base_lon": self.base_lon,
                "threshold_deg": self.threshold_deg,
            },
            "alerts": self.alerts,
            "analytics": compute_route_analytics(self.history),
            "history": self.history[-100:],
        }


STATE = VehicleState()


class TrackerHandler(BaseHTTPRequestHandler):
    def _send_json(self, code: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length > 0 else b"{}"
        return json.loads(raw.decode("utf-8"))

    def do_GET(self) -> None:
        if self.path == "/api/state":
            self._send_json(200, STATE.to_dict())
            return
        if self.path.startswith("/api/history"):
            min_speed = 0.0
            if "min_speed=" in self.path:
                try:
                    min_speed = float(self.path.split("min_speed=")[1].split("&")[0])
                except ValueError:
                    min_speed = 0.0
            filtered = [p for p in STATE.history if float(p.get("speed", 0.0)) >= min_speed]
            self._send_json(200, {"history": filtered[-100:], "count": len(filtered)})
            return
        if self.path == "/logo.svg":
            svg = (WEB_DIR / "logo.svg").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "image/svg+xml")
            self.send_header("Content-Length", str(len(svg)))
            self.end_headers()
            self.wfile.write(svg)
            return
        if self.path in ("/", "/index.html"):
            html = (WEB_DIR / "index.html").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html)))
            self.end_headers()
            self.wfile.write(html)
            return
        self.send_error(404, "Not Found")

    def do_POST(self) -> None:
        try:
            data = self._read_json()
            if self.path == "/api/telemetry":
                lat = float(data["lat"])
                lon = float(data["lon"])
                speed = float(data.get("speed", 0.0))
                self._send_json(200, STATE.update_telemetry(lat, lon, speed))
                return
            if self.path == "/api/control":
                cmd = str(data.get("command", ""))
                self._send_json(200, STATE.set_control(cmd))
                return
            if self.path == "/api/reset":
                STATE.reset()
                self._send_json(200, STATE.to_dict())
                return
            self.send_error(404, "Not Found")
        except (KeyError, ValueError, json.JSONDecodeError) as exc:
            self._send_json(400, {"error": str(exc)})

    def log_message(self, format: str, *args: Any) -> None:
        return  # Keep console clean


def run_server(host: str = "127.0.0.1", port: int = 8080) -> None:
    server = ThreadingHTTPServer((host, port), TrackerHandler)
    print(f"IoT Vehicle Tracker Dashboard running at http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server.")
    finally:
        server.server_close()


if __name__ == "__main__":
    run_server()
