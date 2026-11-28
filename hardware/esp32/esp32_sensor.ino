// 智灌云 ESP32 固件示例
// 接口：/api/telemetry

#include <WiFi.h>
#include <HTTPClient.h>

const char* ssid = "YOUR_WIFI";
const char* password = "YOUR_PASSWORD";
const char* server = "http://SERVER_IP:5000/api/telemetry";

#define SOIL_PIN 34
#define WATER_PIN 35

void setup() {
  Serial.begin(115200);
  WiFi.begin(ssid, password);
  while (WiFi.status() != WL_CONNECTED) {
    delay(300);
  }
}

void loop() {
  if (WiFi.status() == WL_CONNECTED) {
    int soilRaw = analogRead(SOIL_PIN);
    int waterRaw = analogRead(WATER_PIN);
    int soilMo = map(soilRaw, 4095, 1500, 0, 100);
    int waterLevel = map(waterRaw, 0, 4095, 0, 100);

    HTTPClient http;
    http.begin(server);
    http.addHeader("Content-Type", "application/json");
    String payload = "{\"field_id\":\"field-1\",\"soil_mo\":" + String(soilMo)
                   + ",\"water_level\":" + String(waterLevel) + "}";
    http.POST(payload);
    http.end();
  }
  delay(5000);
}
