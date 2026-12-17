/*
 * IoT Vehicle Tracking & Theft Prevention System - Step 4 Firmware
 * Microcontroller: ESP32
 * GPS Module: NEO-6M (UART2: RX2=GPIO16, TX2=GPIO17)
 * Relay Module: GPIO 25 (HIGH = Engine Unlocked, LOW = Engine Locked)
 * Active Buzzer: GPIO 26 (Local theft alert when speed > 5 km/h while LOCKED)
 */

#include <WiFi.h>
#include <PubSubClient.h>
#include <TinyGPSPlus.h>

const char* ssid = "Your_SSID";
const char* pass = "Your_Password";
const char* mqtt_server = "broker.hivemq.com";
const int mqtt_port = 1883;

const char* TOPIC_DATA = "vehicle/data";
const char* TOPIC_CONTROL = "vehicle/control";
const char* TOPIC_STATUS = "vehicle/status";

WiFiClient espClient;
PubSubClient client(espClient);
TinyGPSPlus gps;

#define RX2 16
#define TX2 17
#define RELAY 25
#define BUZZER 26
#define STATUS_LED 27

HardwareSerial gpsSerial(2);

bool engineLocked = false;
unsigned long lastReconnectAttempt = 0;

void setBuzzer(bool active) {
  digitalWrite(BUZZER, active ? HIGH : LOW);
  digitalWrite(STATUS_LED, active ? HIGH : LOW);
}

void callback(char* topic, byte* payload, unsigned int length) {
  String msg;
  for (unsigned int i = 0; i < length; i++) {
    msg += (char)payload[i];
  }
  msg.trim();

  if (msg == "LOCK") {
    engineLocked = true;
    digitalWrite(RELAY, LOW);
    client.publish(TOPIC_STATUS, "Engine Locked");
    Serial.println("[CONTROL] Engine Locked");
  } else if (msg == "UNLOCK") {
    engineLocked = false;
    digitalWrite(RELAY, HIGH);
    setBuzzer(false);
    client.publish(TOPIC_STATUS, "Engine Unlocked");
    Serial.println("[CONTROL] Engine Unlocked");
  }
}

boolean reconnect() {
  if (client.connect("vehicleNode1")) {
    client.subscribe(TOPIC_CONTROL);
    client.publish(TOPIC_STATUS, engineLocked ? "Engine Locked" : "Engine Unlocked");
    Serial.println("[MQTT] Connected and subscribed to vehicle/control");
  }
  return client.connected();
}

void setup() {
  Serial.begin(115200);
  gpsSerial.begin(9600, SERIAL_8N1, RX2, TX2);

  pinMode(RELAY, OUTPUT);
  pinMode(BUZZER, OUTPUT);
  pinMode(STATUS_LED, OUTPUT);

  digitalWrite(RELAY, HIGH); // Start unlocked
  setBuzzer(false);

  WiFi.begin(ssid, pass);
  Serial.print("Connecting to Wi-Fi");
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println("\n[WiFi] Connected");

  client.setServer(mqtt_server, mqtt_port);
  client.setCallback(callback);
}

void loop() {
  if (!client.connected()) {
    unsigned long now = millis();
    if (now - lastReconnectAttempt > 5000) {
      lastReconnectAttempt = now;
      if (reconnect()) {
        lastReconnectAttempt = 0;
      }
    }
  } else {
    client.loop();
  }

  while (gpsSerial.available()) {
    gps.encode(gpsSerial.read());
    if (gps.location.isUpdated()) {
      float lat = gps.location.lat();
      float lon = gps.location.lng();
      float spd = gps.speed.kmph();

      // Step 6: Theft alert if vehicle moves > 5 km/h while LOCK is active
      if (engineLocked && spd > 5.0) {
        setBuzzer(true);
        if (client.connected()) {
          client.publish(TOPIC_STATUS, "ALERT: Unauthorized Movement While Locked!");
        }
      }

      char payload[256];
      snprintf(payload, sizeof(payload),
               "{\"lat\":%.6f,\"lon\":%.6f,\"speed\":%.2f,\"locked\":%s}",
               lat, lon, spd, engineLocked ? "true" : "false");

      if (client.connected()) {
        client.publish(TOPIC_DATA, payload);
      }
      Serial.println(payload);
    }
  }
}
