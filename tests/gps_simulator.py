"""
Step 10 — GPS & Theft Simulator
Streams simulated GPS coordinates (normal drive, geofence breach, and theft while locked)
to the local web dashboard server (http://127.0.0.1:8080/api/telemetry).
"""

import json
import time
import urllib.request

BASE_URL = "http://127.0.0.1:8080"


def post_json(path: str, payload: dict) -> dict:
    req = urllib.request.Request(
        f"{BASE_URL}{path}",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=5) as resp:
        return json.loads(resp.read().decode("utf-8"))


def run_simulation() -> None:
    print("Resetting simulator state...")
    post_json("/api/reset", {})

    route = [
        ("Normal drive (inside zone)", 12.9718, 77.5948, 25.0),
        ("Normal drive (inside zone)", 12.9721, 77.5951, 38.0),
        ("Geofence breach (>200m)", 12.9745, 77.5975, 45.0),
    ]
    for label, lat, lon, spd in route:
        state = post_json("/api/telemetry", {"lat": lat, "lon": lon, "speed": spd})
        print(f"[{label}] lat={lat}, lon={lon}, speed={spd} km/h -> alerts={len(state['alerts'])}")
        time.sleep(0.5)

    print("Sending remote LOCK command...")
    post_json("/api/control", {"command": "LOCK"})
    state = post_json("/api/telemetry", {"lat": 12.9748, "lon": 77.5978, "speed": 18.0})
    print(f"[Theft simulation while LOCKED] latest alert: {state['alerts'][0]['message']}")


if __name__ == "__main__":
    run_simulation()
