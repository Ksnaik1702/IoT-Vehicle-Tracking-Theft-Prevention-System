# Step 7 — Cloud Analytics & Route History (InfluxDB / Grafana & Firebase)

## Option 1: InfluxDB + Grafana
1. **Store Telemetry in InfluxDB**
   - Measurement: `vehicle_telemetry`
   - Tags: `vehicle_id=vehicleNode1`
   - Fields: `lat` (float), `lon` (float), `speed` (float), `locked` (bool)
   - Use `cloud-analytics/route_analytics.py` (`export_influx_line_protocol`) or Node-RED's `node-red-contrib-influxdb` node connected to `vehicle/data`.

2. **Visualize in Grafana**
   - **Geomap Panel**: Plot `lat` and `lon` over time to display the full route trail.
   - **Time Series Panel**: Plot `speed` with date/time range picker.
   - **Stat Panels**: Total distance, average speed, and idle duration.

---

## Option 2: Firebase Realtime Database + Google Maps API
- Push each GPS packet from Node-RED or ESP32 HTTP client to `/vehicles/vehicleNode1/history/{timestamp}`.
- See [firebase_schema.json](firebase_schema.json) for the JSON structure.
- Query by timestamp (`orderByKey().startAt(...).endAt(...)`) to draw a `google.maps.Polyline` route history.
