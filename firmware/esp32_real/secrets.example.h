// Copie este archivo como secrets.h (en esta misma carpeta) y escriba sus datos.
// secrets.h está en .gitignore: nunca lo suba a Git.

// Red Wi-Fi de 2,4 GHz (el ESP32 no usa redes de 5 GHz).
#define WIFI_SSID "REEMPLAZAR"
#define WIFI_CLAVE "REEMPLAZAR"

// Dirección IPv4 del computador que ejecuta la API, en la misma red, sin barra final.
// En Windows se consulta con ipconfig; en macOS, con: ipconfig getifaddr en0
#define API_URL "http://REEMPLAZAR:8000"

// Dispositivo registrado con: python -m scripts.registrar_sensor ESP32-05 --permisos ...
#define SENSOR_ID "ESP32-05"
#define CLAVE "REEMPLAZAR"
