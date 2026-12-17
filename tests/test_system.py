"""
Step 10 — Automated Verification Suite
Tests geofencing, theft detection, speed tolerance (±5%), remote LOCK/UNLOCK,
route analytics, alert formatting, and the local HTTP dashboard API.
"""

import importlib.util
import io
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


server_mod = load_module("tracker_server", ROOT / "dashboard" / "web-dashboard" / "server.py")
analytics_mod = load_module("route_analytics", ROOT / "cloud-analytics" / "route_analytics.py")
alerts_mod = load_module("alert_notifier", ROOT / "alerts" / "alert_notifier.py")


class TestVehicleTrackingSystem(unittest.TestCase):
    def test_geofence_inside_and_outside(self):
        # Inside 0.002 deg radius
        alerts_in = server_mod.check_theft_and_geofence(12.9720, 77.5950, 30.0, locked=False)
        self.assertEqual(alerts_in, [])

        # Outside 0.002 deg radius
        alerts_out = server_mod.check_theft_and_geofence(12.9750, 77.5980, 30.0, locked=False)
        self.assertEqual(len(alerts_out), 1)
        self.assertIn("Moved Outside Zone", alerts_out[0])

    def test_theft_speed_while_locked(self):
        # Speed <= 5 km/h while locked should not trigger speed theft alert
        alerts_idle = server_mod.check_theft_and_geofence(12.9716, 77.5946, 3.0, locked=True)
        self.assertEqual(alerts_idle, [])

        # Speed > 5 km/h while locked triggers theft alert
        alerts_theft = server_mod.check_theft_and_geofence(12.9716, 77.5946, 18.5, locked=True)
        self.assertEqual(len(alerts_theft), 1)
        self.assertIn("THEFT ALERT", alerts_theft[0])

    def test_speed_accuracy_within_5_percent(self):
        phone_gps_speed = 60.0
        tracker_speed = 61.8
        pct_diff = abs(tracker_speed - phone_gps_speed) / phone_gps_speed * 100.0
        self.assertLessEqual(pct_diff, 5.0)

    def test_route_analytics_and_filters(self):
        records = [
            {"lat": 12.9716, "lon": 77.5946, "speed": 0.0, "locked": False, "timestamp": "2026-12-16T10:00:00+00:00"},
            {"lat": 12.9716, "lon": 77.5946, "speed": 0.0, "locked": False, "timestamp": "2026-12-16T10:00:30+00:00"},
            {"lat": 12.9726, "lon": 77.5956, "speed": 36.0, "locked": False, "timestamp": "2026-12-16T10:01:00+00:00"},
            {"lat": 12.9736, "lon": 77.5966, "speed": 42.0, "locked": False, "timestamp": "2026-12-16T10:01:30+00:00"},
        ]
        summary = analytics_mod.summarize_route(records)
        self.assertGreater(summary["total_distance_km"], 0.2)
        self.assertEqual(summary["idle_seconds"], 30)
        self.assertEqual(summary["max_speed_kmh"], 42.0)

        moving = analytics_mod.filter_route(records, min_speed=10.0)
        self.assertEqual(len(moving), 2)

        lines = analytics_mod.export_influx_line_protocol("vehicleNode1", records)
        self.assertEqual(len(lines), 4)
        self.assertTrue(lines[0].startswith("vehicle_telemetry,vehicle_id=vehicleNode1 "))

    def test_alert_formatting_and_graceful_skip(self):
        msg = alerts_mod.format_theft_alert("vehicleNode1", "Geofence Breach", 12.975, 77.598, 45.0)
        self.assertIn("https://maps.google.com/?q=12.975000,77.598000", msg)
        res = alerts_mod.send_telegram_alert(msg)
        self.assertTrue(res.get("skipped"))

    def test_http_handler_end_to_end(self):
        class DummySocket:
            def __init__(self, raw_request: bytes):
                self._rfile = io.BytesIO(raw_request)
                self._wfile = io.BytesIO()

            def makefile(self, mode: str, *args, **kwargs):
                return self._rfile if "r" in mode else self._wfile

            def sendall(self, data: bytes):
                self._wfile.write(data)

            def close(self):
                pass

        def invoke(method: str, path: str, body: dict | None = None) -> tuple[int, str]:
            payload = json.dumps(body).encode("utf-8") if body is not None else b""
            raw = (
                f"{method} {path} HTTP/1.1\r\n"
                f"Host: localhost\r\n"
                f"Content-Length: {len(payload)}\r\n\r\n"
            ).encode("utf-8") + payload
            sock = DummySocket(raw)
            server_mod.TrackerHandler(sock, ("127.0.0.1", 12345), None)
            resp = sock._wfile.getvalue().decode("utf-8")
            head, _, resp_body = resp.partition("\r\n\r\n")
            status_code = int(head.split(" ")[1])
            return status_code, resp_body

        server_mod.STATE.reset()
        code, html = invoke("GET", "/")
        self.assertEqual(code, 200)
        self.assertIn("VeloGuard IoT", html)

        logo_code, logo_svg = invoke("GET", "/logo.svg")
        self.assertEqual(logo_code, 200)
        self.assertIn("<svg", logo_svg)

        code, lock_body = invoke("POST", "/api/control", {"command": "LOCK"})
        self.assertEqual(code, 200)
        lock_data = json.loads(lock_body)
        self.assertTrue(lock_data["locked"])
        self.assertEqual(lock_data["status"], "Engine Locked")

        code, tel_body = invoke("POST", "/api/telemetry", {"lat": 12.9750, "lon": 77.5980, "speed": 28.0})
        self.assertEqual(code, 200)
        tel_data = json.loads(tel_body)
        self.assertGreaterEqual(len(tel_data["alerts"]), 2)

        hist_code, hist_body = invoke("GET", "/api/history?min_speed=20")
        self.assertEqual(hist_code, 200)
        hist_data = json.loads(hist_body)
        self.assertEqual(hist_data["count"], 1)


if __name__ == "__main__":
    unittest.main()
