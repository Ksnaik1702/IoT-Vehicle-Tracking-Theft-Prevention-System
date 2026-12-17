# Step 3 — Wiring & Circuit Connections

## Objective
Interfacing the NEO-6M GPS module, 5V Relay module, Buzzer/LED alert indicators, and optional SIM800L GSM module with the ESP32 safely and reliably.

---

## Pinout Table

### 1. NEO-6M GPS Module → ESP32 (UART2)
| NEO-6M Pin | ESP32 Pin | Notes |
|---|---|---|
| `VCC` | `3.3 V` | Regulated 3.3V supply from ESP32 |
| `GND` | `GND` | Common ground |
| `TX` | `GPIO 16` (`RX2`) | GPS transmits NMEA sentences to ESP32 RX2 |
| `RX` | `GPIO 17` (`TX2`) | ESP32 TX2 sends config commands to GPS RX |

### 2. Relay Module (Ignition Cut-Off) → ESP32
| Relay Pin | Connection | Notes |
|---|---|---|
| `IN` | `GPIO 25` | Active-LOW or Active-HIGH depending on relay board (firmware uses `LOW` = LOCK / cut-off, `HIGH` = UNLOCK) |
| `VCC` | `5 V` | 5V coil supply |
| `GND` | `GND` | Common ground |
| `COM` (Common) | Vehicle Ignition Positive (`+12 V` key switch feed) | High-current side |
| `NO` (Normally Open) | Ignition Output Line (to starter/ignition coil) | Engine runs only when relay is energized (`UNLOCK`) |

> **Safety Note:** Use an optocoupler-isolated relay module rated for at least 10A–30A DC (or drive an automotive 30A/40A 12V relay from the 5V relay) and place a flyback diode across inductive loads.

### 3. Buzzer & Status LED → ESP32
| Component | ESP32 Pin | Notes |
|---|---|---|
| Active Buzzer (`+`) | `GPIO 26` | Triggers local alarm when speed > 5 km/h while `LOCK` is active |
| Active Buzzer (`-`) | `GND` | Common ground |
| Status LED (`+` via 220 Ω resistor) | `GPIO 27` (optional) | Indicates lock/theft alert state |

### 4. Optional SIM800L GSM Module → ESP32 (UART1)
| SIM800L Pin | Connection | Notes |
|---|---|---|
| `VCC` | External `4.0 V` Regulator (≥ 2 A peak) | **Do NOT power directly from ESP32 3.3V or 5V** |
| `GND` | `GND` | Common ground shared with ESP32 |
| `TXD` | `GPIO 4` (`RX1`) | Use a voltage divider if needed |
| `RXD` | `GPIO 5` (`TX1`) | Use 1kΩ / 2kΩ voltage divider (3.3V safe) |

---

## Circuit Connection Diagram

```mermaid
flowchart TB
    subgraph PWR["Power Supply"]
        BAT["12V Vehicle Battery"] --> FUSE["1A Inline Fuse"]
        FUSE --> BUCK["LM2596 / 7805 5V Buck Converter"]
        FUSE --> REG4V["4V 2A Regulator (for SIM800L)"]
    end

    BUCK -->|"5V"| ESP["ESP32 DevKit"]
    BUCK -->|"5V"| RELAY["5V Relay Module"]

    subgraph SENSORS["GPS & Alerts"]
        GPS["NEO-6M GPS<br/>VCC->3.3V, TX->GPIO16, RX->GPIO17"]
        BUZ["Active Buzzer<br/>+ -> GPIO26"]
    end

    ESP <-->|"UART2 9600 baud"| GPS
    ESP -->|"GPIO 26"| BUZZER["Active Buzzer"]
    ESP -->|"GPIO 25"| RELAY
    ESP <-->|"UART1 (Optional)"| SIM["SIM800L GSM"]
    REG4V --> SIM

    RELAY -->|"COM / NO"| IGN["Vehicle Ignition Line"]
```
