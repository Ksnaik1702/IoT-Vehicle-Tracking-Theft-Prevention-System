<p align="center">
  <img src="dashboard/web-dashboard/logo.svg" alt="VeloGuard IoT Logo" width="84" height="84" />
</p>

<h1 align="center">VeloGuard IoT — Vehicle Tracking &amp; Theft Prevention System</h1>

<p align="center">
  Real-time GPS vehicle telematics, geofencing, route analytics, and remote engine lock/unlock control using ESP32, NEO-6M GPS, MQTT, Node-RED, and a live web dashboard.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Microcontroller-ESP32-0F766E?style=flat-square" alt="ESP32" />
  <img src="https://img.shields.io/badge/GPS-NEO--6M-115E59?style=flat-square" alt="NEO-6M" />
  <img src="https://img.shields.io/badge/Protocol-MQTT%20%2F%20HTTP-059669?style=flat-square" alt="MQTT / HTTP" />
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square" alt="Python" />
  <img src="https://img.shields.io/badge/License-MIT-111827?style=flat-square" alt="License" />
</p>

---

## Objective
Develop a GPS- and IoT-enabled system that tracks vehicle location in real time, streams live telemetry to the cloud, detects unauthorized movement via geofencing and speed thresholds, and enables remote engine lock/unlock commands for theft prevention.

## Industry Relevance
Vehicle telematics is one of the fastest-growing IoT sectors (projected to surpass **USD 130 billion by 2032**). Companies such as **Fleet Complete**, **Bosch Mobility**, and **Tata Telematics** deploy GPS + IoT systems to monitor fleets, reduce theft losses and fuel consumption by up to **25%**, and enable predictive maintenance.

---

## Key Features
- **Live GPS Tracking:** Parses NMEA coordinates and speed from the NEO-6M GPS module and plots live movement on an interactive Leaflet street/satellite map.
- **Remote Ignition Cut-Off:** Controls a 5V relay (`GPIO 25`) via MQTT (`vehicle/control`) or HTTP API (`LOCK` / `UNLOCK`) to immobilize or re-enable the engine.
- **Dual Theft Detection Logic:** Triggers alerts when the vehicle exits the **200 m geofence** (`0.002°`) or moves faster than **5 km/h** while locked (activating the local buzzer on `GPIO 26` and cloud notifications).
- **SIM800L GSM SMS Backup:** Optional cellular fallback for `"ENGINE STARTED"` / theft SMS alerts and SMS `LOCK`/`UNLOCK` commands when Wi-Fi is unavailable.
- **Route History & Analytics:** Computes total distance (Haversine), average/max speed, and idle time, with speed filtering and InfluxDB/Firebase schemas.
- **Multi-Channel Alerts:** Supports Node-RED Email/Telegram, Twilio SMS/WhatsApp, and local dashboard alert banners.

---

## System Architecture (Step 1)

```mermaid
flowchart LR
    GPS["NEO-6M GPS Module"] --> ESP["ESP32 Microcontroller"]
    ESP -->|"MQTT over Wi-Fi / HTTP API"| CLOUD["Cloud Broker / Dashboard<br/>(HiveMQ / Node-RED / Blynk / Web UI)"]
    ESP -.->|"GSM SMS Backup (SIM800L)"| OWNER["Owner Phone"]
    CLOUD -->|"Geofence & Speed Alerts"| ALERT["Email / Telegram / Twilio SMS"]
    CLOUD -->|"LOCK / UNLOCK Command"| ESP
    ESP -->|"GPIO 25"| RELAY["Relay Module -> Ignition Circuit"]
    ESP -->|"GPIO 26"| BUZZER["Buzzer & LED Alert"]
```

Flow: **GPS → ESP32 → MQTT/HTTP → Cloud Dashboard → Alert/Control → Relay/Motor**

---

## Hardware Components (Step 2)

| Component | Function |
|---|---|
| **ESP32** | Processes GPS data & connects to Wi-Fi (and Bluetooth) |
| **NEO-6M GPS Module** | Provides latitude, longitude, speed, and timestamp |
| **Relay Module** | Enables/disables vehicle ignition circuit remotely |
| **SIM800L (optional)** | SMS backup if Wi-Fi is unavailable |
| **Buzzer & LED** | Local theft or unauthorized ignition alert |
| **Power Supply** | 5 V regulated (12 V car battery via LM2596/7805 buck converter + 1 A fuse, or USB) |

---

## Repository Structure (Steps 1–10)

| Path | Brief Step | Description |
|---|---|---|
| [`hardware/wiring_diagram.md`](hardware/wiring_diagram.md) | Step 3 | Pinout tables & circuit wiring for ESP32, NEO-6M, Relay, Buzzer/LED, SIM800L |
| [`hardware/enclosure_and_power.md`](hardware/enclosure_and_power.md) | Step 9 | Under-dashboard enclosure, 12V-to-5V buck converter, 1A fuse, relay isolation, Li-ion backup |
| [`firmware/esp32_tracker/esp32_tracker.ino`](firmware/esp32_tracker/esp32_tracker.ino) | Step 4 | ESP32 Arduino firmware (Wi-Fi, MQTT, `TinyGPSPlus`, Relay & Buzzer) |
| [`firmware/esp32_tracker_gsm/esp32_tracker_gsm.ino`](firmware/esp32_tracker_gsm/esp32_tracker_gsm.ino) | Steps 1, 2, 4, 8 | Extended ESP32 firmware with SIM800L GSM SMS fallback |
| [`firmware/platformio.ini`](firmware/platformio.ini) | Step 4 | PlatformIO build configuration (`PubSubClient`, `TinyGPSPlus`) |
| [`dashboard/node-red/flows.json`](dashboard/node-red/flows.json) | Steps 5A, 6, 8 | Importable Node-RED flow (MQTT, Worldmap, Speed Gauge, Geofence, Alerts) |
| [`dashboard/blynk/blynk_setup.md`](dashboard/blynk/blynk_setup.md) | Step 5B | Blynk IoT App virtual pins (`V0`–`V5`), widgets & automations |
| [`dashboard/web-dashboard/server.py`](dashboard/web-dashboard/server.py) | Steps 5, 6, 7, 10 | Zero-dependency Python HTTP server & REST API |
| [`dashboard/web-dashboard/index.html`](dashboard/web-dashboard/index.html) | Steps 5, 6, 7, 10 | Interactive Leaflet street/satellite map, speedometer, engine control & simulator |
| [`dashboard/web-dashboard/logo.svg`](dashboard/web-dashboard/logo.svg) | Branding | Custom VeloGuard IoT vector logo |
| [`cloud-analytics/route_analytics.py`](cloud-analytics/route_analytics.py) | Step 7 | Distance, average/max speed, idle time, date/speed filters & InfluxDB export |
| [`cloud-analytics/influxdb_grafana_setup.md`](cloud-analytics/influxdb_grafana_setup.md) | Step 7 | InfluxDB + Grafana & Firebase + Google Maps setup guide |
| [`cloud-analytics/firebase_schema.json`](cloud-analytics/firebase_schema.json) | Step 7 | Firebase Realtime Database JSON schema |
| [`alerts/alert_notifier.py`](alerts/alert_notifier.py) | Step 8 | Telegram Bot, Twilio SMS/WhatsApp & SMTP Email alert integrations |
| [`tests/gps_simulator.py`](tests/gps_simulator.py) | Step 10 | Python script to stream simulated drives, geofence breaches & theft events |
| [`tests/test_system.py`](tests/test_system.py) | Step 10 | Automated `unittest` suite validating geofencing, speed tolerance & API |
| [`docs/interview_qa_and_facts.md`](docs/interview_qa_and_facts.md) | Facts & Q&A | Market facts, Q&A project explanation & 8 predicted interview questions |

---

## Quick Start

### 1. Run the Live Web Dashboard (No Hardware Required)
```bash
python dashboard/web-dashboard/server.py
```
Open **`http://127.0.0.1:8080`** in your browser. Use the built-in buttons (**Simulate Realistic Drive**, **Test Geofence Breach**, **Test Theft (Locked Move)**, **LOCK ENGINE**, **UNLOCK ENGINE**) or stream telemetry from a second terminal:
```bash
python tests/gps_simulator.py
```

### 2. Run Automated Tests (Step 10)
```bash
python -m unittest discover -s tests -v
```

### 3. Flash ESP32 Firmware (Step 4)
1. Open `firmware/esp32_tracker/esp32_tracker.ino` in Arduino IDE (or build with PlatformIO via `firmware/platformio.ini`).
2. Update `ssid` and `pass` with your Wi-Fi credentials.
3. Install `PubSubClient` and `TinyGPSPlus`, select **ESP32 Dev Module**, and upload.

### 4. Import Node-RED Flow (Step 5A)
Import `dashboard/node-red/flows.json` into Node-RED (`Menu → Import`) and install `node-red-dashboard` and `node-red-contrib-web-worldmap`.

---

## License
Released under the [MIT License](LICENSE).
