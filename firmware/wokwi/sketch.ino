// Estación meteorológica - simulación en Wokwi (ESP32 + DHT22)
//
// El ESP32 simulado se conecta a Wokwi-GUEST, pide un JWT con su sensor_id y su clave,
// envía una medición cada 15 segundos a la API de FastAPI y muestra cada resultado en el
// monitor serie. Renueva el token antes de que venza. Después de la décima medición
// consulta su última lectura y le aplica una corrección controlada.
//
// La API corre en su computador; Wokwi llega a ella por un túnel HTTPS de Cloudflare.
// Antes de simular, reemplace API_URL y CLAVE (vea el README). No guarde la clave real
// en un proyecto público de Wokwi ni en Git.

#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>
#include <DHTesp.h>

// ---------- Configuración ----------
const char* WIFI_SSID = "Wokwi-GUEST";
const char* WIFI_CLAVE = "";
const int WIFI_CANAL = 6;

// Dirección que imprime cloudflared (cambia en cada ejecución), sin barra final.
const char* API_URL = "https://REEMPLAZAR.trycloudflare.com";
const char* SENSOR_ID = "ESP32-01";
const char* CLAVE = "REEMPLAZAR";

const int PIN_DHT = 15;
const unsigned long INTERVALO_MS = 15000;          // una medición cada 15 s
const unsigned long MARGEN_RENOVACION_MS = 15000;  // renovar si al token le quedan menos de 15 s
const int LECTURAS_ANTES_DE_CORREGIR = 10;
const float CORRECCION_TEMP = -0.5;                // ajuste de calibración, en °C

// Certificado raíz "GTS Root R4" de Google Trust Services (válido hasta el 22-06-2036).
// Es la autoridad que firma el certificado de *.trycloudflare.com; con él se verifica el túnel.
// SHA-256: 349DFA4058C5E263123B398AE795573C4E1313C83FE68F93556CD5E8031B3C7D
const char* RAIZ_CA = R"PEM(
-----BEGIN CERTIFICATE-----
MIICCTCCAY6gAwIBAgINAgPlwGjvYxqccpBQUjAKBggqhkjOPQQDAzBHMQswCQYD
VQQGEwJVUzEiMCAGA1UEChMZR29vZ2xlIFRydXN0IFNlcnZpY2VzIExMQzEUMBIG
A1UEAxMLR1RTIFJvb3QgUjQwHhcNMTYwNjIyMDAwMDAwWhcNMzYwNjIyMDAwMDAw
WjBHMQswCQYDVQQGEwJVUzEiMCAGA1UEChMZR29vZ2xlIFRydXN0IFNlcnZpY2Vz
IExMQzEUMBIGA1UEAxMLR1RTIFJvb3QgUjQwdjAQBgcqhkjOPQIBBgUrgQQAIgNi
AATzdHOnaItgrkO4NcWBMHtLSZ37wWHO5t5GvWvVYRg1rkDdc/eJkTBa6zzuhXyi
QHY7qca4R9gq55KRanPpsXI5nymfopjTX15YhmUPoYRlBtHci8nHc8iMai/lxKvR
HYqjQjBAMA4GA1UdDwEB/wQEAwIBhjAPBgNVHRMBAf8EBTADAQH/MB0GA1UdDgQW
BBSATNbrdP9JNqPV2Py1PsVq8JQdjDAKBggqhkjOPQQDAwNpADBmAjEA6ED/g94D
9J+uHXqnLrmvT/aDHQ4thQEd0dlq7A/Cr8deVl5c1RxYIigL9zC2L7F8AjEA8GE8
p/SgguMh1YQdc4acLa/KNJvxn7kjNuK8YAOdgLOaVsjh4rsUecrNIdSUtUlD
-----END CERTIFICATE-----
)PEM";

// ---------- Estado ----------
WiFiClientSecure cliente;
DHTesp dht;

String token;
unsigned long tokenObtenidoMs = 0;
unsigned long tokenVigenciaMs = 0;
unsigned long ultimoEnvioMs = 0;
int lecturasEnviadas = 0;
bool correccionHecha = false;

// ---------- Wi-Fi ----------
void conectarWiFi() {
  Serial.printf("[WiFi] Conectando a %s", WIFI_SSID);
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_CLAVE, WIFI_CANAL);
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
  http.setTimeout(15000);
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

  TempAndHumidity medida = dht.getTempAndHumidity();
  if (dht.getStatus() != DHTesp::ERROR_NONE) {
    Serial.printf("[DHT22] Error de lectura: %s\n", dht.getStatusString());
    return;
  }

  // Un decimal, igual en el monitor serie, en la API y en la base de datos.
  String temp = String(medida.temperature, 1);
  String humedad = String(medida.humidity, 1);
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
  Serial.println("\nEstación meteorológica (simulación Wokwi) - " + String(SENSOR_ID));

  if (String(API_URL).indexOf("REEMPLAZAR") >= 0 || String(CLAVE).indexOf("REEMPLAZAR") >= 0) {
    Serial.println("[CONFIG] Reemplace API_URL y CLAVE al inicio del programa y vuelva a simular.");
    while (true) {
      delay(1000);
    }
  }

  dht.setup(PIN_DHT, DHTesp::DHT22);
  cliente.setCACert(RAIZ_CA);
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
