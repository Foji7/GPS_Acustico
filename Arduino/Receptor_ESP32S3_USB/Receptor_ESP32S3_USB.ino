/*
  GPS ACUSTICO - RECEPTOR ESP32-S3 + MICROFONO ANALOGICO MAX9814
  Version de pruebas: grabacion cruda en PC a traves de USB.

  CONEXIONES:
    MAX9814 VDD  -> ESP32-S3 3V3
    MAX9814 GND  -> ESP32-S3 GND
    MAX9814 OUT  -> ESP32-S3 GPIO4 (ADC1 canal 3)
    MAX9814 GAIN -> sin conectar
    MAX9814 AR   -> sin conectar

  Arduino IDE: ESP32S3 Dev Module
  Core: esp32 by Espressif Systems 3.x
  USB: puerto rotulado COM (USB-UART); velocidad 921600 baudios

  NO ABRIR el Monitor Serie ni el Trazador Serie: este firmware envia
  datos BINARIOS, no texto. El programa Python inicia la captura.

  Formato de trama (little-endian):
    4 bytes  firma 'GPA1'
    uint32   numero de trama
    uint32   contador de desbordamientos ADC acumulados
    uint32   cantidad de muestras (1..256)
    uint16[] muestras ADC sin procesar (valores 0..4095)

  IMPORTANTE: comprobar fisicamente frecuencia real, perdidas, saturacion
  y capacidad de grabacion. No se ha verificado en tu placa.
*/
#include <Arduino.h>
#include "esp_adc/adc_continuous.h"
#include "soc/soc_caps.h"

static constexpr uint32_t FS_HZ = 32000;
static constexpr uint32_t BAUD = 921600;
static constexpr int MIC_GPIO = 4;
static constexpr adc_channel_t ADC_CANAL = ADC_CHANNEL_3;
static constexpr size_t BYTES_DMA = 1024;       // 256 conversiones x 4 bytes
static constexpr size_t MAX_MUESTRAS = BYTES_DMA / SOC_ADC_DIGI_RESULT_BYTES;

adc_continuous_handle_t adcHandle = nullptr;
volatile uint32_t desbordamientosADC = 0;
uint32_t numeroTrama = 0;
uint8_t bloqueDMA[BYTES_DMA];
uint16_t bloqueAudio[MAX_MUESTRAS];

static bool IRAM_ATTR alDesbordar(adc_continuous_handle_t h,
                                   const adc_continuous_evt_data_t *evt,
                                   void *usuario) {
  desbordamientosADC++;
  return false; // No se despierta otra tarea
}

static void enviarU32(uint32_t v) {
  // El ESP32-S3 usa orden de bytes little-endian.
  Serial.write(reinterpret_cast<const uint8_t *>(&v), sizeof(v));
}

static void configurarADC() {
  adc_continuous_handle_cfg_t init_cfg = {};
  init_cfg.max_store_buf_size = 32768;
  init_cfg.conv_frame_size = BYTES_DMA;

  if (adc_continuous_new_handle(&init_cfg, &adcHandle) != ESP_OK) {
    while (true) delay(1000);
  }

  adc_digi_pattern_config_t patron = {};
  patron.atten = ADC_ATTEN_DB_12;
  patron.channel = ADC_CANAL;
  patron.unit = ADC_UNIT_1;
  patron.bit_width = ADC_BITWIDTH_12;

  adc_continuous_config_t config = {};
  config.sample_freq_hz = FS_HZ;
  config.conv_mode = ADC_CONV_SINGLE_UNIT_1;
  config.format = ADC_DIGI_OUTPUT_FORMAT_TYPE2;
  config.pattern_num = 1;
  config.adc_pattern = &patron;

  if (adc_continuous_config(adcHandle, &config) != ESP_OK) {
    while (true) delay(1000);
  }

  adc_continuous_evt_cbs_t eventos = {};
  eventos.on_pool_ovf = alDesbordar;
  adc_continuous_register_event_callbacks(adcHandle, &eventos, nullptr);
}

void setup() {
  Serial.begin(BAUD);
  Serial.setTimeout(100);
  delay(250);
  configurarADC();
}

void loop() {
  // Se espera START para no perder muestras mientras Python se conecta.
  if (!Serial.available()) {
    delay(5);
    return;
  }
  String comando = Serial.readStringUntil('\n');
  comando.trim();
  if (comando != "START") return;

  desbordamientosADC = 0;
  numeroTrama = 0;
  if (adc_continuous_start(adcHandle) != ESP_OK) return;

  while (true) {
    if (Serial.available()) {
      String entrada = Serial.readStringUntil('\n');
      entrada.trim();
      if (entrada == "STOP") break;
    }

    uint32_t recibidos = 0;
    esp_err_t estado = adc_continuous_read(
      adcHandle, bloqueDMA, sizeof(bloqueDMA), &recibidos, 100);

    if (estado == ESP_ERR_TIMEOUT) continue;
    if (estado != ESP_OK) {
      // Contador de problemas de lectura para advertir a Python.
      desbordamientosADC++;
      continue;
    }

    uint32_t cantidad = 0;
    for (uint32_t pos = 0;
         pos + SOC_ADC_DIGI_RESULT_BYTES <= recibidos;
         pos += SOC_ADC_DIGI_RESULT_BYTES) {
      adc_digi_output_data_t *dato =
        reinterpret_cast<adc_digi_output_data_t *>(&bloqueDMA[pos]);
      if (dato->type2.unit == ADC_UNIT_1 &&
          dato->type2.channel == ADC_CANAL) {
        bloqueAudio[cantidad++] = static_cast<uint16_t>(dato->type2.data);
      }
    }
    if (!cantidad) continue;

    // Encabezado y datos crudos, sin filtrado ni AGC por software.
    Serial.write(reinterpret_cast<const uint8_t *>("GPA1"), 4);
    enviarU32(numeroTrama++);
    enviarU32(desbordamientosADC);
    enviarU32(cantidad);
    Serial.write(reinterpret_cast<const uint8_t *>(bloqueAudio),
                 cantidad * sizeof(uint16_t));
  }

  adc_continuous_stop(adcHandle);
}
