// Estación meteorológica - ESP32 físico con sensor BME280 (I2C)
//
// La placa se conecta a la red Wi-Fi local (2,4 GHz), pide un JWT con su sensor_id y su
// clave, envía una medición de temperatura y humedad cada 15 segundos a la API de FastAPI
// y muestra cada resultado en el monitor serie (115200 baudios). Renueva el token antes de
// que venza. Después de la décima medición consulta su última lectura y le aplica una
// corrección controlada.
//
// La API debe estar escuchando en la red local:
//   python -m uvicorn main:app --host 0.0.0.0 --port 8000
//
// Copie secrets.example.h como secrets.h y escriba allí sus datos. secrets.h no se sube a Git.

#include <WiFi.h>
#include <HTTPClient.h>
#include <Wire.h>
#include <ArduinoJson.h>
#include <Adafruit_BME280.h>

#include "secrets.h"  // WIFI_SSID, WIFI_CLAVE, API_URL, SENSOR_ID, CLAVE

// ---------- Configuración ----------
const int PIN_SDA = 21;                            // I2C del BME280: datos
const int PIN_SCL = 22;                            // I2C del BME280: reloj
const unsigned long INTERVALO_MS = 15000;          // una medición cada 15 s
const unsigned long MARGEN_RENOVACION_MS = 15000;  // renovar si al token le quedan menos de 15 s
const int LECTURAS_ANTES_DE_CORREGIR = 10;
const float CORRECCION_TEMP = -0.5;                // ajuste de calibración, en °C

// ---------- Estado ----------
WiFiClient cliente;
Adafruit_BME280 bme;

String token;
unsigned long tokenObtenidoMs = 0;
unsigned long tokenVigenciaMs = 0;
unsigned long ultimoEnvioMs = 0;
int lecturasEnviadas = 0;
bool correccionHecha = false;

// ---------- Sensor ----------
// Busca el BME280 en las dos direcciones I2C habituales: 0x76 y 0x77.
bool iniciarSensor() {
  if (bme.begin(0x76, &Wire) || bme.begin(0x77, &Wire)) {
    Serial.println("[BME280] Sensor encontrado.");
    return true;
  }
  uint32_t id = bme.sensorID();
  if (id == 0x56 || id == 0x57 || id == 0x58) {
    Serial.println("[BME280] El sensor conectado es un BMP280: no mide humedad.");
  } else {
    Serial.println("[BME280] No se encontró el sensor. Revise VCC, GND, SDA y SCL.");
  }
  return false;
}

// ---------- Wi-Fi ----------
void conectarWiFi() {
  Serial.printf("[WiFi] Conectando a %s", WIFI_SSID);
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_CLAVE);
  while (WiFi.status() != WL_CONNECTED) {
    delay(250);
    Serial.print(".");
  }
  Serial.printf("\n[WiFi] Conectado. IP: %s\n", WiFi.localIP().toString().c_str());
}

// ---------- HTTP ----------
// Envía una petición a la API. Devuelve el código HTTP y deja el cuerpo en `respuesta`.
int enviar(const char* metodo, const String& ruta, const String& cuerpo, bool conToken, String& respuesta) {
  HTTPClient http;
  http.setReuse(false);
  http.setTimeout(10000);
  if (!http.begin(cliente, String(API_URL) + ruta)) {
    respuesta = "no se pudo abrir la conexión";
    return -1;
  }
  if (conToken) {
    http.addHeader("Authorization", "Bearer " + token);
  }
  if (cuerpo.length() > 0) {
    http.addHeader("Content-Type", "application/json");
  }
  int codigo = http.sendRequest(metodo, cuerpo);
  respuesta = codigo > 0 ? http.getString() : http.errorToString(codigo);
  http.end();
  return codigo;
}

// ---------- Token ----------
unsigned long segundosRestantesToken() {
  unsigned long usado = millis() - tokenObtenidoMs;  // correcto aunque millis() se desborde
  return usado >= tokenVigenciaMs ? 0 : (tokenVigenciaMs - usado) / 1000UL;
}

bool tokenPorVencer() {
  if (token.isEmpty()) {
    return true;
  }
  unsigned long usado = millis() - tokenObtenidoMs;
  return usado + MARGEN_RENOVACION_MS >= tokenVigenciaMs;
}

// Pide un JWT con el identificador y la clave del dispositivo.
bool pedirToken() {
  JsonDocument credenciales;
  credenciales["sensor_id"] = SENSOR_ID;
  credenciales["clave"] = CLAVE;
  String cuerpo;
  serializeJson(credenciales, cuerpo);

  String respuesta;
  int codigo = enviar("POST", "/api/auth/token", cuerpo, false, respuesta);
  JsonDocument datos;
  if (codigo != 200 || deserializeJson(datos, respuesta) || !datos["access_token"].is<const char*>()) {
    Serial.printf("[TOKEN] POST /api/auth/token -> %d %s\n", codigo, respuesta.c_str());
    token = "";
    return false;
  }
  token = datos["access_token"].as<String>();
  tokenVigenciaMs = datos["expires_in"].as<unsigned long>() * 1000UL;
  tokenObtenidoMs = millis();
  Serial.printf("[TOKEN] POST /api/auth/token -> 200 OK, expira en %lu s\n", tokenVigenciaMs / 1000UL);
  return true;
}

// ---------- Mediciones ----------
void enviarLectura() {
  if (tokenPorVencer()) {
    if (!token.isEmpty()) {
      Serial.printf("[TOKEN] Renovando: vence en %lu s\n", segundosRestantesToken());
    }
    if (!pedirToken()) {
      return;
    }
  }

  float temperatura = bme.readTemperature();   // °C
  float humedadRelativa = bme.readHumidity();  // %
  if (isnan(temperatura) || isnan(humedadRelativa)) {
    Serial.println("[BME280] Error de lectura.");
    return;
  }

  // Un decimal, igual en el monitor serie, en la API y en la base de datos.
  String temp = String(temperatura, 1);
  String humedad = String(humedadRelativa, 1);
  JsonDocument lectura;
  lectura["temp"] = serialized(temp);
  lectura["humedad"] = serialized(humedad);
  String cuerpo;
  serializeJson(lectura, cuerpo);

  String respuesta;
  int codigo = enviar("POST", "/api/lecturas", cuerpo, true, respuesta);
  if (codigo == 401) {
    Serial.printf("[TOKEN] 401 %s. Se pide un token nuevo.\n", respuesta.c_str());
    if (pedirToken()) {
      codigo = enviar("POST", "/api/lecturas", cuerpo, true, respuesta);
    }
  }
  int numero = codigo == 201 ? ++lecturasEnviadas : lecturasEnviadas + 1;
  Serial.printf("[LECTURA %d] temp=%s humedad=%s -> POST /api/lecturas %d %s\n",
                numero, temp.c_str(), humedad.c_str(), codigo, respuesta.c_str());
}

// Consulta la última lectura y corrige su temperatura con el ajuste de calibración.
void demostrarCorreccion() {
  String respuesta;
  int codigo = enviar("GET", "/api/lecturas/ultima", "", true, respuesta);
  Serial.printf("[ULTIMA] GET /api/lecturas/ultima -> %d %s\n", codigo, respuesta.c_str());
  JsonDocument ultima;
  if (codigo != 200 || deserializeJson(ultima, respuesta)) {
    return;
  }

  String id = ultima["id"].as<String>();
  float tempAnterior = ultima["temp"].as<float>();
  String tempCorregida = String(tempAnterior + CORRECCION_TEMP, 1);
  JsonDocument correccion;
  correccion["temp"] = serialized(tempCorregida);
  String cuerpo;
  serializeJson(correccion, cuerpo);

  codigo = enviar("PATCH", "/api/lecturas/" + id, cuerpo, true, respuesta);
  Serial.printf("[CORRECCION] temp %.1f -> %s | PATCH /api/lecturas/%s -> %d %s\n",
                tempAnterior, tempCorregida.c_str(), id.c_str(), codigo, respuesta.c_str());
  correccionHecha = codigo == 200;
}

// ---------- Programa ----------
void setup() {
  Serial.begin(115200);
  delay(200);
  Serial.println("\nEstación meteorológica (ESP32 físico) - " + String(SENSOR_ID));

  if (String(WIFI_SSID).indexOf("REEMPLAZAR") >= 0 || String(API_URL).indexOf("REEMPLAZAR") >= 0
      || String(CLAVE).indexOf("REEMPLAZAR") >= 0) {
    Serial.println("[CONFIG] Complete secrets.h con sus datos y vuelva a cargar el programa.");
    while (true) {
      delay(1000);
    }
  }

  Wire.begin(PIN_SDA, PIN_SCL);
  while (!iniciarSensor()) {
    delay(2000);
  }
  conectarWiFi();
  pedirToken();
  ultimoEnvioMs = millis() - INTERVALO_MS;  // la primera medición sale de inmediato
}

void loop() {
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("[WiFi] Conexión perdida.");
    conectarWiFi();
  }
  if (millis() - ultimoEnvioMs >= INTERVALO_MS) {
    ultimoEnvioMs = millis();
    enviarLectura();
    if (lecturasEnviadas >= LECTURAS_ANTES_DE_CORREGIR && !correccionHecha) {
      demostrarCorreccion();
    }
  }
  delay(10);
}
