#include <WiFi.h>
#include "driver/i2s.h"

const char* ssid = "hospot";
const char* password = "12345678";
const char* serverIP = "192.168.137.1";
const int serverPort = 12345;

#define BUTTON_PIN 4
#define I2S_SCK 14
#define I2S_WS 15
#define I2S_SD_IN 32
#define I2S_SD_OUT 25
#define I2S_PORT I2S_NUM_0

WiFiClient client;
bool wasPressed = false;

void i2s_install() {
  const i2s_config_t i2s_config = {
    .mode = (i2s_mode_t)(I2S_MODE_MASTER | I2S_MODE_RX | I2S_MODE_TX),
    .sample_rate = 16000,
    .bits_per_sample = I2S_BITS_PER_SAMPLE_16BIT,
    .channel_format = I2S_CHANNEL_FMT_ONLY_LEFT, // FIX: Mono Mic
    .communication_format = I2S_COMM_FORMAT_STAND_I2S, // FIX: Modern Standard
    .intr_alloc_flags = 0,
    .dma_buf_count = 8,
    .dma_buf_len = 1024,
    .use_apll = false
  };
  i2s_driver_install(I2S_PORT, &i2s_config, 0, NULL);

  const i2s_pin_config_t pin_config = {
    .bck_io_num = I2S_SCK,
    .ws_io_num = I2S_WS,
    .data_out_num = I2S_SD_OUT,
    .data_in_num = I2S_SD_IN
  };
  i2s_set_pin(I2S_PORT, &pin_config);
}

void setup() {
  Serial.begin(115200);
  pinMode(BUTTON_PIN, INPUT_PULLUP);
  i2s_install();
  WiFi.begin(ssid, password);
  while (WiFi.status() != WL_CONNECTED) { delay(500); Serial.print("."); }
  Serial.println("\nWiFi Connected");
}

void loop() {
  if (!client.connected()) {
    if (client.connect(serverIP, serverPort)) Serial.println("Connected to Server");
    else { delay(2000); return; }
  }

  // --- 1. RECEIVE PLAYBACK ---
  if (client.available() > 0) {
    uint8_t playBuffer[1024];
    int bytesRead = client.read(playBuffer, sizeof(playBuffer));
    if (bytesRead > 0) {
      size_t bytesWritten;
      i2s_write(I2S_PORT, playBuffer, bytesRead, &bytesWritten, portMAX_DELAY);
    }
  }

  // --- 2. RECORDING LOGIC (PTT) ---
  bool isPressed = (digitalRead(BUTTON_PIN) == LOW);

  if (isPressed) {
    if (!wasPressed) {
        client.println("START"); // FIX: String Command
        Serial.println("Recording Started...");
        delay(30); // FIX: Debounce
    }
    
    int16_t recBuffer[512];
    size_t bytesReadMic = 0;
    // FIX: Using portMAX_DELAY for stable recording
    esp_err_t res = i2s_read(I2S_PORT, &recBuffer, sizeof(recBuffer), &bytesReadMic, portMAX_DELAY);
    if (res == ESP_OK && bytesReadMic > 0) {
      client.write((const uint8_t*)recBuffer, bytesReadMic);
    }
  } 
  else if (wasPressed && !isPressed) {
    delay(30); // FIX: Debounce
    client.println("STOP"); // FIX: String Command
    Serial.println("Recording Stopped.");
  }

  wasPressed = isPressed;
}
