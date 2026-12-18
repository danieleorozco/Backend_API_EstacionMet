# 05. Technical design

Built from the decisions in `04_decisions_log.md`. The **[Ox]** tags mark choices that were open after
discovery; **all of them except O13/O14 were decided on 2026-12-17** (rounds 5–8) and the text below shows the
decided choice. All project text (identifiers, messages, README, Postman, serial output) is **Spanish**.

## 1. Repository layout (in the fork, branch `sem5-mysql-jwt`)

```
Backend_API_EstacionMet/
├─ main.py                    # crea la app FastAPI e incluye las rutas → `uvicorn main:app` sigue igual [O2]
├─ app/
│  ├─ __init__.py
│  ├─ config.py               # Settings (pydantic-settings) desde .env; se niega a iniciar con valores de ejemplo
│  ├─ db.py                   # engine SQLAlchemy + PyMySQL, sesión por petición, time_zone UTC
│  ├─ modelos.py              # tablas ORM: Sensor, DatoSensor
│  ├─ esquemas.py             # Pydantic: credenciales, token, lecturas, promedios
│  ├─ seguridad.py            # Argon2 + DUMMY_HASH, emitir/validar JWT, dependencia de permisos
│  └─ rutas/
│     ├─ __init__.py
│     ├─ auth.py              # POST /api/auth/token
│     └─ lecturas.py          # las 5 rutas /api/lecturas
├─ sql/
│  ├─ esquema.sql             # CREATE DATABASE + tablas
│  └─ permisos.sql            # usuario MySQL de la API con privilegios mínimos [O3]
├─ scripts/
│  ├─ registrar_sensor.py     # registra un dispositivo, genera su clave y la muestra una sola vez
│  └─ token_expirado.py       # firma un token ya vencido para la prueba de Postman
├─ postman/
│  ├─ EstacionMet.postman_collection.json
│  └─ EstacionMet.postman_environment.json   # marcadores; las claves reales solo en una copia local ignorada
├─ firmware/
│  ├─ esp32_real/             # ESP32 físico + BME280, red local, http
│  │  ├─ esp32_real.ino
│  │  └─ secrets.example.h    # copiar a secrets.h (ignorado por git)
│  └─ wokwi/                  # simulación, Wokwi-GUEST, túnel https
│     ├─ sketch.ino
│     ├─ diagram.json
│     └─ libraries.txt
├─ handoff/                   # these notes (decision R5-4: saved inside the public fork)
├─ requirements.txt           # versiones exactas, como el repo
├─ .env.example
├─ .gitignore                 # .env, .venv/, __pycache__/, firmware/esp32_real/secrets.h, postman/*.local.*
├─ Procfile                   # [O4] kept exactly as the instructor wrote it (R6-3)
└─ README.md                  # español, Windows + macOS; Beanstalk section rewritten for MySQL (R6-3)
```

The two firmware folders are **fully separate** (decision R3-1). No shared header between them.

## 2. Configuration (`.env.example`)

```dotenv
DB_HOST=127.0.0.1
DB_PUERTO=3306
DB_USUARIO=estacion_api
DB_CLAVE=REEMPLAZAR
DB_NOMBRE=estacion_met
# python -c "import secrets; print(secrets.token_hex(32))"
JWT_SECRETO=REEMPLAZAR
JWT_ALGORITMO=HS256
TOKEN_EXPIRA_MINUTOS=30
```

- Separate DB fields, built with `sqlalchemy.engine.URL.create(...)` so special characters in the password are safe.
- Like the repo's startup check, refuse to start if any value contains `REEMPLAZAR` or `JWT_SECRETO` is shorter than 32 bytes.
- `TOKEN_EXPIRA_MINUTOS=2` for the Wokwi and real-board demos (decision R4-4).

## 3. Database (MySQL 8.4), draft `sql/esquema.sql`

```sql
CREATE DATABASE IF NOT EXISTS estacion_met
  CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
USE estacion_met;

CREATE TABLE IF NOT EXISTS sensores (
  id          INT UNSIGNED NOT NULL AUTO_INCREMENT,
  sensor_id   VARCHAR(50)  NOT NULL,
  clave_hash  VARCHAR(255) NOT NULL,                       -- Argon2 ($argon2id$...), nunca la clave
  activo      BOOLEAN      NOT NULL DEFAULT TRUE,
  permisos    SET('lecturas:crear','lecturas:leer','lecturas:actualizar') NOT NULL DEFAULT '',
  created_at  DATETIME     NOT NULL DEFAULT (UTC_TIMESTAMP()),
  PRIMARY KEY (id),
  CONSTRAINT uq_sensores_sensor_id UNIQUE (sensor_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS datos_sensores (
  id          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  sensor_id   VARCHAR(50) NOT NULL,
  temp        DOUBLE      NOT NULL,
  humedad     DOUBLE      NOT NULL,
  created_at  DATETIME    NOT NULL DEFAULT (UTC_TIMESTAMP()),   -- UTC (decisión R3-4)
  updated_at  DATETIME    NULL,                                  -- NULL hasta la primera corrección (R4-1)
  PRIMARY KEY (id),
  KEY ix_datos_sensores_sensor_fecha (sensor_id, created_at),
  CONSTRAINT fk_datos_sensores_sensor FOREIGN KEY (sensor_id)
    REFERENCES sensores (sensor_id) ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB;
```

Notes:
- Expression defaults `DEFAULT (UTC_TIMESTAMP())` are valid since MySQL 8.0.13; **check on 8.4 when building**. The API
  also sets `created_at` / `updated_at` itself from `datetime.now(timezone.utc)`, and every connection runs
  `SET time_zone = '+00:00'` (PyMySQL `init_command`), so `DATE()` grouping is in UTC.
- `permisos` maps to SQLAlchemy `sqlalchemy.dialects.mysql.SET` and comes back as a Python `set`.
- No `presion` column (decision R2-4; confirmed in R10-1 after the real board moved to a BME280, which could
  measure it). Column names `temp` / `humedad` / `created_at` follow the repo.
- `sql/permisos.sql` [O3]: `CREATE USER 'estacion_api'@'localhost' IDENTIFIED BY '...'`; `GRANT SELECT, INSERT, UPDATE
  ON estacion_met.* TO 'estacion_api'@'localhost'`. No DELETE and no DDL.
- Evidence query for the 10 readings:
  `SELECT id, sensor_id, temp, humedad, created_at, updated_at FROM datos_sensores WHERE sensor_id='ESP32-01' ORDER BY id DESC LIMIT 10;`

## 4. Pydantic models (`app/esquemas.py`)

All have `model_config = ConfigDict(extra="forbid", allow_inf_nan=False)` (repo convention). Measurements use
**strict floats** [O5], so `"24.5"` and `true` get 422 instead of being silently converted.

| Model | Fields |
|---|---|
| `CredencialesDispositivo` | `sensor_id: str` (1–50 chars), `clave: SecretStr` (1–256) |
| `Token` | `access_token: str`, `token_type: Literal["bearer"]`, `expires_in: int` (seconds); same shape as the repo's `Sesion` |
| `LecturaNueva` | `temp: float` (−40…85, the BME280's limits, decision R10-2), `humedad: float` (0…100); both required; **any other key, including `sensor_id`, gets 422** (R3-3) |
| `LecturaCorreccion` | `temp: float \| None`, `humedad: float \| None` (same ranges); ≥1 field required ("Indique al menos un campo", repo text); explicit `null` gets 422 |
| `Lectura` (response) | `id`, `sensor_id`, `temp`, `humedad`, `created_at`, `updated_at \| None`; `from_attributes=True`; naive datetimes from MySQL get UTC tzinfo attached, so JSON shows `...Z` |
| `PromedioDiario` | `fecha: date` (UTC day), `temp_promedio: float`, `humedad_promedio: float` (2 decimals), `total_lecturas: int` |

## 5. Security (`app/seguridad.py`), adapted from the FastAPI docs

```python
password_hash = PasswordHash.recommended()            # pwdlib, Argon2
DUMMY_HASH = password_hash.hash("clave-ficticia")      # timing guard from the docs

oauth = OAuth2PasswordBearer(tokenUrl="api/auth/token", auto_error=False,
                             description="username = sensor_id, password = clave del dispositivo")
# [O6] the 3 permissions are NOT listed in scopes={...}, so Swagger shows no "choose your scopes" boxes

def autenticar(db, sensor_id, clave) -> Sensor:
    sensor = <SELECT sensores WHERE sensor_id = :sensor_id>
    if sensor is None:
        password_hash.verify(clave, DUMMY_HASH); raise 401 "Credenciales incorrectas"
    if not password_hash.verify(clave, sensor.clave_hash): raise 401 "Credenciales incorrectas"
    if not sensor.activo: raise 401 "Dispositivo inactivo"   # only revealed after the key was proven
    return sensor

def emitir_token(sensor) -> Token:
    ahora = datetime.now(timezone.utc); exp = ahora + timedelta(minutes=cfg.TOKEN_EXPIRA_MINUTOS)
    claims = {"sub": sensor.sensor_id, "scope": " ".join(sorted(sensor.permisos)), "iat": ahora, "exp": exp}
    return Token(access_token=jwt.encode(claims, cfg.JWT_SECRETO, algorithm=cfg.JWT_ALGORITMO),
                 token_type="bearer", expires_in=int((exp - ahora).total_seconds()))

def dispositivo_actual(security_scopes: SecurityScopes, token=Depends(oauth), db=Depends(get_db)) -> Sensor:
    if not token: raise 401 "Se requiere un token"
    try: payload = jwt.decode(token, cfg.JWT_SECRETO, algorithms=[cfg.JWT_ALGORITMO],
                              options={"require": ["sub", "exp", "iat"]})
    except ExpiredSignatureError: raise 401 "Token expirado"
    except InvalidTokenError:     raise 401 "Token inválido"
    sensor = <SELECT sensores WHERE sensor_id = payload["sub"]>
    if sensor is None or not sensor.activo: raise 401 "Dispositivo inexistente o inactivo"
    en_token = set(payload.get("scope", "").split())
    for permiso in security_scopes.scopes:
        if permiso not in en_token or permiso not in sensor.permisos:   # token AND database
            raise 403 f"Permiso insuficiente: {permiso}"
    return sensor
```

- Each route declares its permission: `sensor: Annotated[Sensor, Security(dispositivo_actual, scopes=["lecturas:leer"])]`.
- Every 401 carries `WWW-Authenticate: Bearer`.
- Deliberate deviations from the docs: **403** for a missing permission (docs: 401); permissions only from the DB (docs: client-requested).
- Permissions are **never** read from the request. The token endpoint ignores any `scope` form field. A JSON
  body with extra keys such as `permisos` or `scope` gets 422.

## 6. API contract

| Route | Permission | Success | Errors |
|---|---|---|---|
| `GET /` | none | 200 `{"estado":"API iniciada","docs":"/docs"}` | none |
| `POST /api/auth/token` | key | 200 `Token`, headers `Cache-Control: no-store`, `Pragma: no-cache` | 401 wrong id/key, 401 inactive, 415 other content type, 422 missing/invalid fields |
| `POST /api/lecturas` | `lecturas:crear` | **201** `Lectura` | 401, 403, 422 |
| `GET /api/lecturas` | `lecturas:leer` | 200 `list[Lectura]` (plain list like the repo) [O7] | 401, 403, 422 |
| `GET /api/lecturas/ultima` | `lecturas:leer` | 200 `Lectura` | 401, 403, 404 "El dispositivo no tiene lecturas" |
| `GET /api/lecturas/promedios` | `lecturas:leer` | 200 `list[PromedioDiario]` (empty list if none) | 401, 403, 422 |
| `PATCH /api/lecturas/{id}` | `lecturas:actualizar` | 200 `Lectura` with `updated_at` set | 401, 403, 404 "Lectura inexistente o de otro dispositivo", 422 |

Details:
- **Token request**:
  - JSON `{"sensor_id":"ESP32-01","clave":"..."}`, **or** form `username=ESP32-01&password=...`.
  - The form is parsed like the repo does it (manual `parse_qs`, `max_num_fields=16`, no `python-multipart`).
  - Both bodies are documented through `openapi_extra`.
- **GET /api/lecturas** query params:
  - `desde`, `hasta`: datetimes, inclusive. A naive value is treated as UTC; an aware one is converted to UTC.
  - `limit`: 1–200, default 20. `offset`: ≥0, default 0.
  - Ordered `created_at DESC, id DESC`.
  - `desde > hasta` gets 422.
  - Always filtered by `sensor_id = <token sub>`.
- **/ultima**: same order, `LIMIT 1`.
- **/promedios**:
  - `desde` / `hasta` are optional **dates**: `created_at >= desde 00:00` and `< hasta + 1 day`, UTC.
  - Groups by `DATE(created_at)`; returns `ROUND(AVG(...), 2)` and `COUNT(*)`, ordered by `fecha DESC`.
- **PATCH**:
  - `id` is `Path(ge=1)`; a non-number gets 422.
  - Loads with `WHERE id = :id AND sensor_id = :sub`; not found (missing or another device's) gets 404.
  - Applies `exclude_unset` fields, sets `updated_at = now UTC`, commits, returns the row.
- Every DB access goes through the SQLAlchemy ORM (parameterized), which meets R12.
- Each route lists its 401/403/404/422 responses in `responses={...}`, so `/docs` shows them.

Example `Lectura`:
```json
{"id": 17, "sensor_id": "ESP32-01", "temp": 24.0, "humedad": 40.0,
 "created_at": "2026-12-16T21:03:15Z", "updated_at": null}
```

## 7. Scripts

- `python -m scripts.registrar_sensor ESP32-01 --permisos lecturas:crear lecturas:leer lecturas:actualizar [--inactivo] [--clave X]`
  - Generates a key with `secrets.token_urlsafe(24)` unless `--clave` is given.
  - Stores only the Argon2 hash and prints the key **once**.
  - Fails if the device already exists.
- Demo devices (decisions table):

  | Device | Permissions | Status | Used for |
  |---|---|---|---|
  | `ESP32-01` | all 3 | active | the Wokwi simulation and the Postman tests |
  | `ESP32-02` | all 3 | active | the isolation test |
  | `ESP32-03` | `crear` + `leer` | active | the 403 test |
  | `ESP32-04` | (any) | inactive (`--inactivo`) | the 401 test |
  | `ESP32-05` | all 3 | active | the physical board (decision R7-4) |
- `python -m scripts.token_expirado ESP32-01` prints a correctly signed token with `exp` in the past. Paste it
  into the Postman environment as `token_expirado`.
- Deactivating later: `UPDATE sensores SET activo = 0 WHERE sensor_id = '...'` (shown in the README).

## 8. Postman collection plan (`postman/`)

Environment variables:
- `base_url` (`http://localhost:8000`)
- `sensor_01`…`sensor_04` and `clave_01`…`clave_04`
- `token_01`, `token_02`, `token_03` (set by tests)
- `token_alterado` (set by a pre-request script that flips one character of `token_01`'s payload)
- `token_expirado` (pasted from the script)
- `lectura_id`, `lectura_ajena_id`

Run order matters (Newman runs top to bottom). Every request gets `pm.test` checks for the status code and
response shape, plus a **saved example response** (documentation, P9).

| # | Folder / request | Expected |
|---|---|---|
| 1.1 | Autenticación / Token válido ESP32-01 (JSON) → saves `token_01`; checks `token_type`, `expires_in>0`, decoded `sub`, `scope` | 200 |
| 1.2 | Token ESP32-02 → `token_02` | 200 |
| 1.3 | Token ESP32-03 → `token_03`; `scope` has no `lecturas:actualizar` | 200 |
| 1.4 | Token vía formulario (Swagger form) | 200 |
| 1.5 | Clave incorrecta | 401 |
| 1.6 | Sensor inexistente (same message as 1.5) | 401 |
| 1.7 | Solo sensor_id, sin clave | 422 |
| 1.8 | Dispositivo inactivo ESP32-04 | 401 |
| 1.9 | Intento de autoasignarse permisos (extra `scope` key in JSON) | 422 |
| 2.1 | Lecturas / Crear lectura ESP32-01 → `lectura_id`; `sensor_id`=ESP32-01; `updated_at` null | 201 |
| 2.2 | Crear lectura ESP32-02 → `lectura_ajena_id` | 201 |
| 2.3 | Listar con filtros y paginación; every `sensor_id` = ESP32-01; length ≤ limit | 200 |
| 2.4 | Última lectura | 200 |
| 2.5 | Promedios diarios | 200 |
| 2.6 | Corregir lectura propia (PATCH temp); `updated_at` set | 200 |
| 3.1 | Tokens inválidos / Sin token | 401 |
| 3.2 | Token alterado | 401 |
| 3.3 | Token expirado | 401 |
| 4.1 | Permisos / ESP32-03 intenta PATCH | 403 |
| 5.1 | Aislamiento / ESP32-01 corrige lectura de ESP32-02 | 404 |
| 5.2 | ESP32-01 lista: no `sensor_id` other than ESP32-01 | 200 |
| 5.3 | PATCH id inexistente (999999999) | 404 |
| 6.1 | Validación / Campos incompletos (solo temp) | 422 |
| 6.2 | Tipo incorrecto (`"temp":"caliente"`) | 422 |
| 6.3 | Fuera de rango (`temp: 120`) | 422 |
| 6.4 | Fuera de rango (`humedad: -5`) | 422 |
| 6.5 | `sensor_id` en el cuerpo | 422 |
| 6.6 | PATCH sin campos | 422 |
| 6.7 | id no numérico (`/api/lecturas/abc`) | 422 |
| 6.8 | Paginación inválida (`limit=0`) | 422 |
| 6.9 | `desde` posterior a `hasta` | 422 |

- Run with: `npx newman run postman/EstacionMet.postman_collection.json -e postman/EstacionMet.local.postman_environment.json`
  (the `.local.` copy holds the real keys and is git-ignored).
- **Run once on final code** (user rule).
- Saved examples can be filled from a Newman `--reporters json` run.

## 9. Firmware (Arduino C++, two separate sketches)

Behaviour both sketches implement, each in its own self-contained code:
1. `Serial.begin(115200)`; JSON via **ArduinoJson** (v7). Sensor: in Wokwi a DHT22 via **DHTesp** ("DHT sensor
   library for ESPx", Wokwi's recommended library); on the real board a **BME280 over I2C** via the **Adafruit
   BME280 Library** (round 10), temperature and humidity only.
2. Connect to Wi-Fi and print the IP; reconnect if it drops.
3. `POST /api/auth/token` with JSON `{sensor_id, clave}`; store the token, `expires_in` and the `millis()` it was obtained.
4. Every `INTERVALO_MS = 15000`:
   - Renew the token if fewer than 15 s are left (overflow-safe `millis()` arithmetic).
   - Read the sensor; if the reading is an error, print it and skip this cycle.
   - `POST /api/lecturas` `{"temp": t, "humedad": h}` (1 decimal).
   - On **401**, get a new token and retry once.
   - Print every request's method, route, status and JSON body.
5. After the **10th** successful reading (once):
   - `GET /api/lecturas/ultima` and print it.
   - `PATCH /api/lecturas/{id}` with a controlled correction [O10, decided R8-1: `temp + CORRECCION_TEMP` where
     `CORRECCION_TEMP = -0.5`], and print the result showing `updated_at`.
6. Keep sending readings afterwards.

Serial lines (Spanish), e.g.:
```
[WiFi] Conectado. IP: 10.10.0.2
[TOKEN] 200 OK, expira en 120 s
[LECTURA 3] temp=24.0 humedad=40.0 -> POST /api/lecturas 201 {"id":17,...}
[TOKEN] Renovando: vence en 12 s
[ULTIMA] 200 {"id":26,...}
[CORRECCION] PATCH /api/lecturas/26 -> 200 {"id":26,"temp":23.5,...,"updated_at":"..."}
```

| | `firmware/wokwi/` | `firmware/esp32_real/` |
|---|---|---|
| Wi-Fi | `WiFi.begin("Wokwi-GUEST", "", 6)` | `WIFI_SSID` / `WIFI_CLAVE` from `secrets.h` (2.4 GHz network) |
| API address | Cloudflare tunnel `https://<random>.trycloudflare.com` (changes every run) | `http://<PC LAN IPv4>:8000` (API started with `--host 0.0.0.0`, firewall open) |
| HTTP client | `WiFiClientSecure` + **`setCACert(<root certificate>)`** [O8, decided R8-2: verify the tunnel's certificate; no `setInsecure()`] | plain `WiFiClient` |
| Credentials | constants at the top; key is a **placeholder** in git, real key pasted only in the Wokwi editor [O9] | `secrets.h` (git-ignored), with a `secrets.example.h` template |
| Device | `ESP32-01` | its own device, **`ESP32-05`** [O11, decided R7-4] |
| Extras | `diagram.json`: `board-esp32-devkit-c-v4` + `wokwi-dht22` (VCC→3V3, GND→GND, SDA→GPIO 15); `libraries.txt`: `DHT sensor library for ESPx`, `ArduinoJson` | Arduino IDE 2 + Espressif ESP32 board package; `Adafruit BME280 Library` (with its dependencies) and `ArduinoJson` via Library Manager; BME280 wired VIN→3V3, GND→GND, SDA→GPIO 21, SCL→GPIO 22; the sketch tries addresses 0x76 and 0x77 and says so if the part is a BMP280 (no humidity) |

**Demo for W8:**
1. `TOKEN_EXPIRA_MINUTOS=2`; run the API and the tunnel; run Wokwi for ≥12 readings (~3 min, which includes ≥1 renewal).
2. Capture the serial monitor.
3. Show `GET /api/lecturas?limit=10` (Postman/Swagger).
4. Run the Workbench evidence query (§3).
5. Check the ids, values and the corrected row match across all three.

## 10. README (Spanish) outline

1. Requisitos
2. Instalar MySQL 8.4 + Workbench (Windows / macOS)
3. Crear base y usuario (`sql/esquema.sql`, `sql/permisos.sql`)
4. Entorno virtual y dependencias (Windows / macOS)
5. `.env`
6. Registrar dispositivos de demostración
7. Ejecutar la API: local, and on the network for the ESP32 with `--host 0.0.0.0` + firewall
8. Swagger Authorize (username = sensor_id, password = clave)
9. Endpoints table (permission + status codes)
10. Postman / Newman
11. Wokwi + túnel Cloudflare
12. ESP32 físico (Arduino IDE 2, `secrets.h`)
13. Verificación de las 10 lecturas
14. Notas de seguridad: http only on the local network; never commit `.env` / `secrets.h`; rotate demo keys
15. Desplegar en AWS Elastic Beanstalk: the instructor's section, **rewritten for MySQL** (decision R6-3)
16. Credit: based on `czambranouteq2026/Backend_API_EstacionMet`

## 11. Requirements (exact pins, chosen at build time)

- Keep the repo's pins: `fastapi==0.168.0`, `uvicorn==0.56.0`, `pydantic==2.14.4`, `python-dotenv==1.2.4`.
- Add (latest at build time): `pydantic-settings`, `SQLAlchemy` 2.x, `PyMySQL`, `cryptography` (PyMySQL needs it
  for MySQL 8's `caching_sha2_password`), `PyJWT`, `pwdlib[argon2]`.
- Drop `httpx` (it was only for Supabase).
- Verify they install on **Python 3.12 / Windows** here, and that wheels exist for **3.15 / macOS arm64**
  (partner), e.g. `pip download --only-binary=:all: --platform macosx_11_0_arm64 --python-version 3.15 --implementation cp -r requirements.txt -d <tmp>`.
