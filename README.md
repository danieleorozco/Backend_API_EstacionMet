# API Estación Meteorológica - BIU
API local construida con FastAPI y MySQL que recibe, consulta y corrige las mediciones de la
estación meteorológica. Quien se autentica no es un usuario sino un **dispositivo IoT**
registrado en la tabla `sensores`: con su `sensor_id` y su clave obtiene un JWT que lleva
sus permisos. Incluye documentación Swagger, una colección de Postman, la simulación en
Wokwi y el programa para un ESP32 físico.

Este proyecto parte del repositorio
[czambranouteq2026/Backend_API_EstacionMet](https://github.com/czambranouteq2026/Backend_API_EstacionMet)
y reemplaza Supabase por MySQL local y la autenticación de usuarios por la de dispositivos.

## Requisitos

- Python 3.12 o posterior
- MySQL Community Server 8.4 LTS y MySQL Workbench
- Git
- Windows, Linux o macOS
- Node.js, solo para ejecutar la colección de Postman con Newman
- Para la simulación: una cuenta gratuita en [Wokwi](https://wokwi.com/) y `cloudflared`
- Para la placa real: Arduino IDE 2, un ESP32 y un sensor BME280

## Estructura

| Ruta | Contenido |
|---|---|
| `main.py` | Crea la aplicación FastAPI e incluye las rutas |
| `app/` | Ajustes, conexión a MySQL, tablas, modelos Pydantic, seguridad y rutas |
| `sql/` | `esquema.sql` (base y tablas) y `permisos.sql` (usuario de MySQL con privilegios mínimos) |
| `scripts/` | Registrar dispositivos y firmar un token vencido para las pruebas |
| `postman/` | Colección y entorno de Postman |
| `firmware/wokwi/` | Programa, diagrama y librerías de la simulación |
| `firmware/esp32_real/` | Programa para el ESP32 físico |

## Instalación desde cero

### 1. Instalar MySQL

Descarga e instala **MySQL Community Server 8.4 LTS** y **MySQL Workbench** desde
[dev.mysql.com/downloads](https://dev.mysql.com/downloads/). Durante la configuración elige
una contraseña para `root`, deja el puerto `3306` y guarda esa contraseña: la necesitas en
el paso 4.

En Windows también puedes instalarlos con `winget`:

```powershell
winget install Oracle.MySQL
winget install Oracle.MySQLWorkbench
```

### 2. Obtener el proyecto

```powershell
git clone https://github.com/danieleorozco/Backend_API_EstacionMet.git
cd Backend_API_EstacionMet
```

### 3. Crear el entorno virtual e instalar las dependencias

En Windows PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Si PowerShell bloquea la activación, puedes ejecutar el Python del entorno sin activarlo:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

En Linux o macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Con el entorno activado:

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 4. Crear la base de datos y el usuario de la API

1. Abre [sql/permisos.sql](sql/permisos.sql) y sustituye `REEMPLAZAR` por una contraseña
   propia para el usuario `estacion_api`. No subas ese cambio a Git.
2. En MySQL Workbench, conéctate como `root`, abre y ejecuta
   [sql/esquema.sql](sql/esquema.sql) y después [sql/permisos.sql](sql/permisos.sql).

También puedes hacerlo desde una terminal, si `mysql` está en el PATH:

```bash
mysql -u root -p -e "source sql/esquema.sql"
mysql -u root -p -e "source sql/permisos.sql"
```

`esquema.sql` crea la base `estacion_met` con dos tablas:

| Tabla | Columnas |
|---|---|
| `sensores` | `id`, `sensor_id` (único), `clave_hash` (Argon2), `activo`, `permisos`, `created_at` |
| `datos_sensores` | `id`, `sensor_id` (clave foránea a `sensores.sensor_id`), `temp`, `humedad`, `created_at`, `updated_at` |

`permisos.sql` crea el usuario `estacion_api`, que solo puede leer, insertar y actualizar
filas de `estacion_met`. No puede borrar filas ni cambiar tablas. La API nunca usa `root`.

### 5. Configurar las variables de entorno

En Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

En Linux o macOS:

```bash
cp .env.example .env
```

Edita `.env`:

| Variable | Valor |
|---|---|
| `DB_HOST`, `DB_PUERTO` | Servidor MySQL: `127.0.0.1` y `3306` |
| `DB_USUARIO`, `DB_NOMBRE` | `estacion_api` y `estacion_met` |
| `DB_CLAVE` | La contraseña que escribiste en `sql/permisos.sql` |
| `JWT_SECRETO` | Secreto para firmar los tokens, de 32 caracteres o más |
| `JWT_ALGORITMO` | `HS256` |
| `TOKEN_EXPIRA_MINUTOS` | Vigencia del token. `30` por defecto; usa `2` en las demostraciones |

Genera el secreto con:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

La API se niega a iniciar si queda algún valor `REEMPLAZAR` o si el secreto es muy corto.
No subas `.env` a Git ni lo incluyas en paquetes públicos.

### 6. Registrar los dispositivos

Cada dispositivo se registra con su identificador y sus permisos. El programa genera la
clave, la muestra **una sola vez** y guarda en la base solo su hash Argon2.

```powershell
python -m scripts.registrar_sensor ESP32-01 --permisos lecturas:crear lecturas:leer lecturas:actualizar
python -m scripts.registrar_sensor ESP32-02 --permisos lecturas:crear lecturas:leer lecturas:actualizar
python -m scripts.registrar_sensor ESP32-03 --permisos lecturas:crear lecturas:leer
python -m scripts.registrar_sensor ESP32-04 --permisos lecturas:crear lecturas:leer lecturas:actualizar --inactivo
python -m scripts.registrar_sensor ESP32-05 --permisos lecturas:crear lecturas:leer lecturas:actualizar
```

| Dispositivo | Permisos | Estado | Uso |
|---|---|---|---|
| `ESP32-01` | Los tres | Activo | Simulación en Wokwi y pruebas de Postman |
| `ESP32-02` | Los tres | Activo | Prueba de aislamiento entre dispositivos |
| `ESP32-03` | Crear y leer | Activo | Prueba de permiso insuficiente (403) |
| `ESP32-04` | Los tres | Inactivo | Prueba de dispositivo inactivo (401) |
| `ESP32-05` | Los tres | Activo | ESP32 físico |

Para cambiar la clave de un dispositivo que ya existe:

```powershell
python -m scripts.registrar_sensor ESP32-01 --nueva-clave
```

Para desactivar un dispositivo o cambiar sus permisos, ejecuta como `root` en Workbench:

```sql
UPDATE estacion_met.sensores SET activo = 0 WHERE sensor_id = 'ESP32-02';
UPDATE estacion_met.sensores SET permisos = 'lecturas:crear,lecturas:leer' WHERE sensor_id = 'ESP32-02';
```

El cambio aplica de inmediato, incluso para los tokens ya emitidos.

### 7. Ejecutar la API

Con el entorno activado:

```powershell
python -m uvicorn main:app --reload
```

Abre:

- API: http://localhost:8000/
- Documentación Swagger: http://localhost:8000/docs
- Documentación ReDoc: http://localhost:8000/redoc

La raíz `/` solo confirma que FastAPI inició.

## Uso de la API

### Obtener un token

Desde `/docs`:

1. Pulsa **Authorize**.
2. En `username`, escribe el `sensor_id` del dispositivo, por ejemplo `ESP32-01`.
3. En `password`, escribe su clave.
4. Deja `client_id` y `client_secret` vacíos.
5. Pulsa **Authorize** y después **Close**.

También puedes pedir el token con JSON, que es lo que hace el ESP32:

```powershell
Invoke-RestMethod -Method Post `
  -Uri "http://localhost:8000/api/auth/token" `
  -ContentType "application/json" `
  -Body '{"sensor_id":"ESP32-01","clave":"la-clave-del-dispositivo"}'
```

```bash
curl -X POST http://localhost:8000/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"sensor_id":"ESP32-01","clave":"la-clave-del-dispositivo"}'
```

La respuesta contiene el token y su vigencia en segundos:

```json
{ "access_token": "eyJ...", "token_type": "bearer", "expires_in": 1800 }
```

En las demás peticiones envíalo así:

```text
Authorization: Bearer <access_token>
```

### Operaciones

| Método y ruta | Función | Permiso | Éxito | Errores |
|---|---|---|---|---|
| `POST /api/auth/token` | Valida las credenciales y emite el JWT | `sensor_id` y clave | 200 | 401, 415, 422 |
| `POST /api/lecturas` | Guarda una medición y devuelve el registro creado | `lecturas:crear` | 201 | 401, 403, 422 |
| `GET /api/lecturas` | Lista las mediciones propias con filtros de fecha y paginación | `lecturas:leer` | 200 | 401, 403, 422 |
| `GET /api/lecturas/ultima` | Última medición del dispositivo | `lecturas:leer` | 200 | 401, 403, 404 |
| `GET /api/lecturas/promedios` | Promedios diarios de temperatura y humedad | `lecturas:leer` | 200 | 401, 403, 422 |
| `PATCH /api/lecturas/{id}` | Corrige una medición propia y devuelve el registro actualizado | `lecturas:actualizar` | 200 | 401, 403, 404, 422 |

Detalles:

- **El dispositivo se toma del JWT.** Una medición solo lleva `temp` y `humedad`; si el
  cuerpo incluye `sensor_id` u otro campo, la API responde 422.
- **Validación.** `temp` va de -40 a 85 °C y `humedad` de 0 a 100 %, los límites del BME280
  (el DHT22 de la simulación queda dentro de ese rango). Deben ser números JSON: un texto
  como `"24.5"` se rechaza.
- **Listado.** `desde` y `hasta` son fechas con hora, ambas incluidas. `limit` va de 1 a 200
  (20 por defecto) y `offset` empieza en 0. El resultado va de la más reciente a la más antigua.
- **Promedios.** `desde` y `hasta` son días opcionales. Cada elemento trae `fecha`,
  `temp_promedio`, `humedad_promedio` y `total_lecturas`.
- **Corrección.** Envía `temp`, `humedad` o ambos. Cada medición nueva crea una fila; la
  corrección cambia esa fila y guarda la fecha en `updated_at`, que es `null` hasta entonces.
- **Fechas.** Todas se guardan y se devuelven en UTC. Los promedios agrupan por día UTC.

Ejemplo de medición:

```json
{
  "id": 17,
  "sensor_id": "ESP32-01",
  "temp": 24.0,
  "humedad": 40.0,
  "created_at": "2026-12-16T21:03:15Z",
  "updated_at": null
}
```

### Códigos de estado

| Código | Significado |
|---|---|
| 200 | Consulta o actualización correcta |
| 201 | Medición creada |
| 401 | Autenticación inválida: credenciales incorrectas, dispositivo inactivo, token ausente, alterado o expirado |
| 403 | El dispositivo no tiene el permiso requerido |
| 404 | El registro no existe o pertenece a otro dispositivo |
| 422 | Datos inválidos: campos incompletos, tipos incorrectos o valores fuera de rango |

## Seguridad y permisos

La firma, la verificación y el hash siguen la
[documentación de seguridad con JWT de FastAPI](https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/),
adaptada a la identidad de los dispositivos:

- Las claves se guardan con Argon2 (`pwdlib`). Cuando el `sensor_id` no existe se verifica
  igualmente un hash ficticio, para que la respuesta tarde lo mismo.
- El JWT se firma con HS256 (`PyJWT`) y lleva el dispositivo en `sub`, los permisos en
  `scope`, la emisión en `iat` y la expiración en `exp`.
- Para obtener un token el dispositivo debe existir, su clave debe ser correcta y debe
  estar activo. El `sensor_id` solo no basta.
- En cada petición protegida se validan la firma y la expiración, que el dispositivo siga
  existiendo y activo, y que el permiso requerido esté en el token **y** siga concedido en
  la base de datos.

Dos diferencias deliberadas con el ejemplo de la documentación:

- Los permisos salen solo del registro del dispositivo. El cliente no puede pedirlos; por
  eso **Authorize** no muestra casillas de permisos.
- Un permiso faltante responde 403 en lugar de 401.

Además:

- Usa HTTP solo en la red local. Fuera de ella usa HTTPS.
- No publiques claves, tokens, `.env` ni `firmware/esp32_real/secrets.h`.
- Cambia las claves de demostración con `--nueva-clave` después de mostrarlas.

## Pruebas con Postman

La carpeta [postman](postman) contiene la colección `EstacionMet.postman_collection.json`,
con 31 peticiones en seis carpetas: autenticación, lecturas, tokens inválidos, permisos,
aislamiento entre dispositivos y validación. Cada petición tiene su descripción, sus
pruebas y un ejemplo guardado de la respuesta.

1. Copia `EstacionMet.postman_environment.json` como
   `EstacionMet.local.postman_environment.json`. Ese nombre está en `.gitignore`.
2. En la copia, escribe las claves de `ESP32-01` a `ESP32-04` en `clave_01` a `clave_04`.
3. Genera un token vencido y pégalo en `token_expirado`:

   ```powershell
   python -m scripts.token_expirado ESP32-01
   ```

4. Con la API en ejecución, importa la colección y el entorno en Postman y ejecuta las
   carpetas en orden, o usa Newman:

   ```powershell
   npx newman run postman/EstacionMet.postman_collection.json -e postman/EstacionMet.local.postman_environment.json
   ```

## Simulación en Wokwi

El simulador de Wokwi corre en el navegador y no puede llegar a `localhost`. Un túnel
gratuito de Cloudflare publica la API con una dirección HTTPS temporal mientras dura la
prueba.

1. En `.env`, pon `TOKEN_EXPIRA_MINUTOS=2` para que la renovación del token ocurra durante
   la prueba, y reinicia la API.
2. Instala `cloudflared` (en Windows, `winget install Cloudflare.cloudflared`) y abre el
   túnel en otra terminal:

   ```powershell
   cloudflared tunnel --url http://localhost:8000
   ```

   Copia la dirección `https://....trycloudflare.com` que imprime. Cambia en cada ejecución.
3. En [wokwi.com](https://wokwi.com/) crea un proyecto de ESP32 y reemplaza `sketch.ino` y
   `diagram.json` por los de [firmware/wokwi](firmware/wokwi).
4. En **Library Manager** agrega `DHT sensor library for ESPx` y `ArduinoJson`, las mismas
   de `libraries.txt`.
5. Al inicio de `sketch.ino`, escribe la dirección del túnel en `API_URL` y la clave de
   `ESP32-01` en `CLAVE`. No guardes la clave real en un proyecto público de Wokwi.
6. Inicia la simulación. El monitor serie muestra la conexión Wi-Fi, el token, cada
   medición con su respuesta y la renovación del token. Después de la décima medición
   consulta la última lectura y le resta 0,5 °C como corrección de calibración.
7. Al terminar, cierra el túnel con `Ctrl+C`, cambia la clave del dispositivo con
   `--nueva-clave` y vuelve a poner `TOKEN_EXPIRA_MINUTOS=30`.

El programa verifica el certificado del túnel con el certificado raíz **GTS Root R4** de
Google Trust Services, que firma `*.trycloudflare.com`. Si Cloudflare cambia de autoridad
y la conexión falla, reemplaza `RAIZ_CA` por el certificado raíz que muestre el candado del
navegador al abrir la dirección del túnel.

Para cambiar los valores del sensor, haz clic en el DHT22 durante la simulación.

## ESP32 físico

El programa de [firmware/esp32_real](firmware/esp32_real) es independiente del de Wokwi:
lee un sensor BME280, se conecta a tu Wi-Fi y llama a la API por HTTP dentro de la red local.
Del BME280 solo se usan la temperatura y la humedad.

1. Conecta el BME280 por I2C, con la placa desconectada del computador:

   | BME280 | ESP32 |
   |---|---|
   | `VIN` o `VCC` | `3V3` |
   | `GND` | `GND` |
   | `SDA` (o `SDI`) | GPIO 21 |
   | `SCL` (o `SCK`) | GPIO 22 |

   Si el módulo tiene los pines `CSB` y `SDO`, déjalos sin conectar. El programa busca el
   sensor en las direcciones `0x76` y `0x77`. Un BMP280 se ve igual pero no mide humedad:
   el programa lo avisa en el monitor serie.
2. En Arduino IDE 2 instala la placa **esp32** de Espressif Systems y las librerías
   `Adafruit BME280 Library` (acepta instalar sus dependencias) y `ArduinoJson`.
3. Registra `ESP32-05` (paso 6 de la instalación) y guarda su clave.
4. Copia `secrets.example.h` como `secrets.h` en la misma carpeta y escribe el nombre y la
   contraseña del Wi-Fi, la dirección de la API y la clave. El ESP32 solo usa redes de
   2,4 GHz.
5. Ejecuta la API escuchando en la red:

   ```powershell
   python -m uvicorn main:app --host 0.0.0.0 --port 8000
   ```

6. Permite las conexiones entrantes. En Windows, desde PowerShell como administrador:

   ```powershell
   New-NetFirewallRule -DisplayName "EstacionMet API 8000" -Direction Inbound -Protocol TCP -LocalPort 8000 -Action Allow -Profile Private
   ```

   La regla aplica a redes marcadas como privadas. En macOS, acepta el aviso de conexiones
   entrantes de Python.
7. En `API_URL` usa la dirección IPv4 del computador (`ipconfig` en Windows,
   `ipconfig getifaddr en0` en macOS), por ejemplo `http://192.168.1.50:8000`.
8. Selecciona la placa **ESP32 Dev Module** y el puerto de la placa, carga el programa y
   abre el monitor serie a 115200 baudios. Si la carga se queda en `Connecting...`, mantén
   presionado el botón `BOOT` de la placa hasta que empiece.

Si la placa no llega a la API, revisa que ambos estén en la misma red. Las redes de
invitados suelen aislar los equipos entre sí; un punto de acceso del teléfono sirve.

Para quitar la regla del firewall al terminar:

```powershell
Remove-NetFirewallRule -DisplayName "EstacionMet API 8000"
```

## Verificar las diez mediciones

Las mismas mediciones deben coincidir en tres lugares:

1. **Monitor serie:** las líneas `[LECTURA n]` con `temp`, `humedad` y la respuesta de la API.
2. **API:** `GET /api/lecturas?limit=10` con el token del dispositivo, desde `/docs` o Postman.
3. **Base de datos**, en MySQL Workbench:

   ```sql
   SELECT id, sensor_id, temp, humedad, created_at, updated_at
   FROM estacion_met.datos_sensores
   WHERE sensor_id = 'ESP32-01'
   ORDER BY id DESC
   LIMIT 10;
   ```

Para la placa real, usa `'ESP32-05'` en la consulta y el token de ese dispositivo.

La fila corregida es la única con `updated_at` distinto de `NULL`.

## Desplegar en AWS Elastic Beanstalk

La práctica se ejecuta en local. Estos pasos adaptan los del repositorio original a MySQL.

1. Crea una base MySQL 8.4 accesible desde el entorno, por ejemplo en Amazon RDS, y ejecuta
   en ella `sql/esquema.sql` y `sql/permisos.sql`. En `permisos.sql`, cambia `localhost`
   por el origen desde el que se conectará la API.
2. Empaqueta el proyecto sin `.venv`, `.env`, cachés ni otros archivos locales.
3. Crea un entorno de Elastic Beanstalk con plataforma Python.
4. Usa el puerto `8000`.
5. Añade estas variables en **Environment properties**:

   ```text
   DB_HOST=TU-SERVIDOR-MYSQL
   DB_PUERTO=3306
   DB_USUARIO=estacion_api
   DB_CLAVE=TU_CONTRASEÑA
   DB_NOMBRE=estacion_met
   JWT_SECRETO=TU_SECRETO
   JWT_ALGORITMO=HS256
   TOKEN_EXPIRA_MINUTOS=30
   ```

6. Registra los dispositivos con `scripts/registrar_sensor.py` apuntando a esa base.
7. Verifica el despliegue con `/` y `/docs`.
8. Configura HTTPS antes de usar autenticación en producción.
