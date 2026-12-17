/*
 * IoT Vehicle Tracking & Theft Prevention System - Extended Firmware with SIM800L GSM Backup
 * Covers Steps 1, 2, 3, 4, 6 & 8 (SMS fallback when Wi-Fi is unavailable)
 *
 * Wiring:
 * - NEO-6M GPS: RX2=GPIO16, TX2=GPIO17
 * - Relay: GPIO 25
 * - Buzzer: GPIO 26
 * - SIM800L: RX1=GPIO4 (to SIM800L TXD), TX1=GPIO5 (to SIM800L RXD via divider), 4V 2A external supply
 */

#include <WiFi.h>
#include <PubSubClient.h>
#include <TinyGPSPlus.h>

const char* ssid = "Your_SSID";
const char* pass = "Your_Password";
const char* mqtt_server = "broker.hivemq.com";
const char* owner_phone = "+919999999999"; // Replace with owner's mobile number

WiFiClient espClient;
PubSubClient client(espClient);
TinyGPSPlus gps;

#define RX2 16
#define TX2 17
#define SIM_RX 4
#define SIM_TX 5
#define RELAY 25
#define BUZZER 26

HardwareSerial gpsSerial(2);
HardwareSerial sim800(1);

bool engineLocked = false;
bool theftSmsSent = false;

void sendSMS(const String& message) {
  sim800.println("AT+CMGF=1");
  delay(200);
  sim800.print("AT+CMGS=\"");
  sim800.print(owner_phone);
  sim800.println("\"");
  delay(200);
  sim800.print(message);
  delay(100);
  sim800.write(26); // CTRL+Z
  delay(1000);
  Serial.println("[GSM] SMS sent: " + message);
}

void applyLockState(bool lock, const char* source) {
  engineLocked = lock;
  digitalWrite(RELAY, lock ? LOW : HIGH);
  if (!lock) {
    digitalWrite(BUZZER, LOW);
    theftSmsSent = false;
  }
  String statusMsg = lock ? "Engine Locked" : "Engine Unlocked";
  if (client.connected()) {
    client.publish("vehicle/status", statusMsg.c_str());
  }
  Serial.println(String("[") + source + "] " + statusMsg);
}

void callback(char* topic, byte* payload, unsigned int length) {
  String msg;
  for (unsigned int i = 0; i < length; i++) msg += (char)payload[i];
  msg.trim();
  if (msg == "LOCK") applyLockState(true, "MQTT");
  if (msg == "UNLOCK") applyLockState(false, "MQTT");
}

void checkIncomingSMS() {
  if (!sim800.available()) return;
  String sms = sim800.readString();
  sms.toUpperCase();
  if (sms.indexOf("LOCK") >= 0 && sms.indexOf("UNLOCK") < 0) {
    applyLockState(true, "SMS");
    sendSMS("Vehicle Engine LOCKED via SMS command.");
  } else if (sms.indexOf("UNLOCK") >= 0) {
    applyLockState(false, "SMS");
    sendSMS("Vehicle Engine UNLOCKED via SMS command.");
  }
}

void setup() {
  Serial.begin(115200);
  gpsSerial.begin(9600, SERIAL_8N1, RX2, TX2);
  sim800.begin(9600, SERIAL_8N1, SIM_RX, SIM_TX);

  pinMode(RELAY, OUTPUT);
  pinMode(BUZZER, OUTPUT);
  digitalWrite(RELAY, HIGH);
  digitalWrite(BUZZER, LOW);

  // Configure SIM800L to forward incoming SMS to serial
  sim800.println("AT+CMGF=1");
  delay(300);
  sim800.println("AT+CNMI=2,2,0,0,0");
  delay(300);

  WiFi.begin(ssid, pass);
  unsigned long wifiStart = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - wifiStart < 10000) {
    delay(500);
  }
  client.setServer(mqtt_server, 1883);
  client.setCallback(callback);
}

void loop() {
  if (WiFi.status() == WL_CONNECTED) {
    if (!client.connected()) {
      if (client.connect("vehicleNode1")) {
        client.subscribe("vehicle/control");
      }
    } else {
      client.loop();
    }
  }

  checkIncomingSMS();

  while (gpsSerial.available()) {
    gps.encode(gpsSerial.read());
    if (gps.location.isUpdated()) {
      float lat = gps.location.lat();
      float lon = gps.location.lng();
      float spd = gps.speed.kmph();

      if (engineLocked && spd > 5.0) {
        digitalWrite(BUZZER, HIGH);
        if (!theftSmsSent) {
          String alert = "ALERT: Unauthorized movement! Speed: " + String(spd, 1) +
                         " km/h. Location: https://maps.google.com/?q=" +
                         String(lat, 6) + "," + String(lon, 6);
          sendSMS(alert);
          theftSmsSent = true;
        }
      }

      if (client.connected()) {
        char payload[220];
        snprintf(payload, sizeof(payload),
                 "{\"lat\":%.6f,\"lon\":%.6f,\"speed\":%.2f,\"locked\":%s}",
                 lat, lon, spd, engineLocked ? "true" : "false");
        client.publish("vehicle/data", payload);
      }
    }
  }
}
