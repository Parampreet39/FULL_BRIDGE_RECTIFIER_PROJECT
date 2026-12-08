#include <Arduino.h>

void setup() {
  Serial.begin(115200);
}

void loop() {
  int raw = analogRead(A0);
  float voltage = (raw * (5.0 / 1023.0)) * 4.0;
  Serial.println(voltage, 3);
  delay(20); // Streams 50 readings per second continuously
}
