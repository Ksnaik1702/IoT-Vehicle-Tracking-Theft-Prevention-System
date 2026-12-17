# Step 9 — Enclosure & Power Integration

## Objective
Integrating all electronic components safely inside the vehicle to ensure durability, vibration resistance, thermal safety, and stable operation without draining the vehicle battery.

---

## Checklist & Best Practices

1. **Mounting & Enclosure**
   - House the ESP32, buck converter, relay module, and buzzer inside a flame-retardant **ABS plastic enclosure** (IP54 or better if near firewall).
   - Mount securely **under the dashboard** using zip-ties or vibration-damping foam pads, keeping the NEO-6M GPS ceramic patch antenna facing upward with a clear view through the windshield (avoid metal shielding above the antenna).

2. **Power Regulation (12 V → 5 V)**
   - Step down the vehicle's nominal 12 V (11.5 V–14.4 V alternator charging) to a clean **5 V** using a **LM2596 buck converter** (preferred for efficiency and low heat) or a **7805 linear regulator** with heatsink.
   - Add a **TVS diode / transient suppressor** on the 12 V input to protect against automotive load-dump voltage spikes.

3. **Fuse Protection**
   - Install a **1 A inline blade/glass fuse** as close as possible to the 12 V battery/fuse-tap source to prevent fire hazards in case of a short circuit.

4. **Relay Contact Isolation**
   - Keep the high-current ignition wiring (`COM` and `NO`) physically separated from the low-voltage 3.3 V / 5 V ESP32 logic traces.
   - Use insulated spade/crimp terminals and heat-shrink tubing on all ignition splices.
   - Verify the relay is wired **Normally Open (NO)** so that `LOCK` (`GPIO 25 = LOW`) de-energizes the relay and opens the ignition circuit safely.

5. **Backup Battery (Optional)**
   - Add a small **3.7 V Li-ion backup battery** with a TP4056 charger + boost/power-path circuit so the tracker continues sending GPS coordinates and tamper alerts if a thief disconnects the main 12 V car battery.
