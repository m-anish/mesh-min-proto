#include <Arduino.h>
#include "meshtastic_proto.h"
#include <SoftwareSerial.h>

// PMS7003 sensor setup
#define PMS_RX_PIN 0  // PB0
#define PMS_TX_PIN 1  // PB1
#define PMS_BAUDRATE 9600

SoftwareSerial pmsSerial(PMS_RX_PIN, PMS_TX_PIN);

// PMS7003 data structure
struct PMS7003_data {
  uint16_t pm1_0;  // PM1.0 concentration (μg/m³)
  uint16_t pm2_5;  // PM2.5 concentration (μg/m³)
  uint16_t pm10;   // PM10 concentration (μg/m³)
  bool success;    // Whether the last read was successful
} pmsData;

void setup() {
  Serial.begin(38400);
  pmsSerial.begin(PMS_BAUDRATE);
  delay(20000);  // 20s initial delay for sensor warm up and stabilization
  Serial.println("PMS7003 Air Quality Monitor");
}

void test_messages() {
  // Test 1: Basic test (very short)
  send_message("[T1] A");
  delay(1000);
  
  // Test 2: Empty string
  send_message("[T2] ");
  delay(1000);
  
  // Test 3: Short message (8 chars)
  send_message("[T3] ABCDEFGH");
  delay(1000);
  
  // Test 4: 16 characters (power of 2)
  send_message("[T4] 16_CHARS_1234");
  delay(1000);
  
  // Test 5: 24 characters
  send_message("[T5] 24_CHARS_1234567890");
  delay(1000);
  
  // Test 6: 32 characters (max safe with protocol overhead)
  send_message("[T6] 32_CHARS_1234567890123456");
  delay(1000);
}

// Read data from PMS7003 sensor
bool readPMS7003() {
  uint8_t buffer[32];
  
  // Look for start sequence (0x42 0x4D)
  if (pmsSerial.available() >= 2) {
    if (pmsSerial.read() == 0x42 && pmsSerial.read() == 0x4D) {
      // Read the rest of the data frame (30 bytes)
      for (int i = 0; i < 30; i++) {
        while (!pmsSerial.available());
        buffer[i] = pmsSerial.read();
      }
      
      // Verify checksum
      uint16_t checksum = 0x42 + 0x4D;
      for (int i = 0; i < 28; i++) {
        checksum += buffer[i];
      }
      
      uint16_t received_checksum = (buffer[28] << 8) | buffer[29];
      
      if (checksum == received_checksum) {
        // Extract data
        pmsData.pm1_0 = (buffer[10] << 8) | buffer[11];
        pmsData.pm2_5 = (buffer[12] << 8) | buffer[13];
        pmsData.pm10 = (buffer[14] << 8) | buffer[15];
        pmsData.success = true;
        return true;
      }
    }
  }
  
  pmsData.success = false;
  return false;
}

void loop() {
  // Read from PMS7003
  if (readPMS7003() && pmsData.success) {
    // Create a message with the sensor data
    char message[64];
    snprintf(message, sizeof(message), 
             "PM1.0: %d, PM2.5: %d, PM10: %d", 
             pmsData.pm1_0, pmsData.pm2_5, pmsData.pm10);
             
    // Send the data
    send_message(message);
    
    // Also print to serial for debugging
    // Serial.println(message);
  }
  
  // 10 second delay between readings
  delay(10000);
  
  // Uncomment to run test messages instead
  // test_messages();
  // delay(5000);
}


