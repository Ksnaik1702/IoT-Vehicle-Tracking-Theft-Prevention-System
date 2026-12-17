# Step 5 (Option B) — Blynk IoT App Setup

## Objective
Configure the Blynk IoT mobile/web dashboard for live GPS tracking and remote engine lock/unlock control.

---

## 1. Template & Datastreams
Create a new Template in Blynk Console (e.g., `Vehicle Tracker ESP32`) and define the following Virtual Pins:

| Virtual Pin | Name | Data Type | Range / Values | Purpose |
|---|---|---|---|---|
| `V0` | Latitude | Double | `-90` to `90` | Live GPS latitude |
| `V1` | Longitude | Double | `-180` to `180` | Live GPS longitude |
| `V2` | Speed | Double | `0` to `180` | Speed in km/h |
| `V3` | Engine Control | Integer | `0` (UNLOCK) / `1` (LOCK) | Remote relay switch |
| `V4` | Lock LED Indicator | Integer | `0` (Unlocked) / `255` (Locked) | Visual lock status |
| `V5` | Location Stream | Location (String) | `lat,lon` | Map widget pin |

---

## 2. Mobile Dashboard Widgets
Add the following widgets in the Blynk IoT app:
1. **Map Widget** → Linked to `V5` (Location) to plot the vehicle's live position.
2. **Button / Switch Widget** → Linked to `V3` (`0` = Engine ON / Unlocked, `1` = Engine OFF / Locked).
3. **LED Indicator Widget** → Linked to `V4` (Red = Locked, Green = Unlocked).
4. **Gauge Widget** → Linked to `V2` (Speed in km/h).

---

## 3. Automations / Notifications (Step 8)
- In **Blynk Automations**, add a trigger:
  - **When** `V2 > 5` **AND** `V3 == 1` (Engine Locked) → **Send Push Notification / Email**: `"ALERT: Unauthorized vehicle movement detected!"`
