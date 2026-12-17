# 01. The assignment (transcribed from `reference/SEM5 Assignment.pdf`, 3 pages)

## Verbatim text

> **SEM5 - Building and Testing the Local FastAPI–MySQL Backend with JWT Authentication for IoT Devices**
>
> **Instructions**
>
> Develop a local backend with FastAPI and MySQL that can receive, query and update the weather station's
> measurements. Authentication must be performed through IoT devices registered in a *sensores* table, instead
> of a users table.
>
> Each device will have its own identifier and an access key configured in its program. The backend will verify
> these credentials and generate a JWT associated with the registered device. **The sensor identifier alone will
> not be enough to obtain a token.**
>
> For this exercise, each record in sensores will represent an IoT board or node that can capture several
> environmental variables. The *sensor_id* field will be unique and will be used as a foreign key in
> datos_sensores.
>
> **Implement JWT authentication and permissions**
>
> Create the POST ***/api/auth/token*** endpoint, which will receive the *sensor_id* and the device's key.
>
> The backend must:
> - Verify that the device exists, is active and that its key is correct.
> - Generate a signed JWT that includes the device identifier in sub, the expiration date and its permissions.
> - Assign the permissions from the device's record in the database; the client must not be able to grant
>   itself permissions.
> - Return the token and its validity period.
> - Validate the signature, the expiration, the device status and the required permission on every protected
>   request.
>
> Define the permissions lecturas:crear, lecturas:leer and lecturas:actualizar. The device will send the token in
> the **Authorization: Bearer &lt;token&gt;** header.
>
> Adapt the signing, verification and hashing procedure described in the FastAPI JWT security documentation
> (link: https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/) to the identity of the devices.
>
> **Implement the API operations**
>
> | Method and route | Function | Required permission |
> |---|---|---|
> | POST /api/auth/token | Validate the credentials and issue the JWT. | Device credentials. |
> | POST /api/lecturas | Save a measurement and return the created record with its identifier. | lecturas:crear |
> | GET /api/lecturas | Query the device's own measurements with date filters and pagination. | lecturas:leer |
> | GET /api/lecturas/ultima | Return the latest measurement of the authenticated device. | lecturas:leer |
> | GET /api/lecturas/promedios | Query the device's daily temperature and humidity averages. | lecturas:leer |
> | PATCH /api/lecturas/{id} | Partially update one of the device's own measurements and return the updated record. | lecturas:actualizar |
>
> The backend must obtain the device's identity from the validated JWT. It must not trust a **sensor_id** sent in
> the body of a reading to decide whom the reading belongs to.
>
> Validate the data with Pydantic and use parameterized queries or an ORM. Each new measurement must create a
> new record; the update will be used to correct a specific reading, keeping a record of its modification date.
>
> **Test the backend with Postman**
>
> Create a collection that demonstrates:
> - Obtaining the JWT with valid credentials.
> - Rejection of incorrect credentials and inactive devices.
> - Creating, querying and updating measurements.
> - Querying the latest reading and the daily averages.
> - Rejection of requests with no token, or with a tampered or expired token.
> - Rejection of operations the device does not have permission for.
> - Inability to query or modify another device's readings.
> - Validation of incomplete fields, incorrect types and values outside the defined ranges.
>
> Document the requests, JSON responses and HTTP status codes: 201 for creation, 200 for queries or updates,
> 401 for invalid authentication, 403 for insufficient permissions, 404 for nonexistent records or records
> belonging to another device, and 422 for invalid data.
>
> **Integrate the prototype with Wokwi**
>
> Configure a simulated ESP32 with a temperature and humidity sensor. The program must:
> - Connect to Wi-Fi.
> - Use its identifier and key to request a JWT.
> - Periodically send the measurements to FastAPI.
> - Display the result of the requests on the serial monitor.
> - Obtain a new token when the previous one expires.
> - Query the latest reading and demonstrate a controlled update on one of its own records.
>
> Record at least ten measurements and verify that they match across the serial monitor, the FastAPI responses
> and the datos_sensores table.

## Requirement checklist (use to verify the finished work)

Backend
- [ ] R1 Local FastAPI + MySQL; tables `sensores` and `datos_sensores`; `sensor_id` unique in `sensores`, FK in `datos_sensores`
- [ ] R2 Authentication by devices (not users); token needs `sensor_id` **and** key
- [ ] R3 `POST /api/auth/token`: exists + active + key correct
- [ ] R4 JWT has `sub` = device id, expiry, permissions; signed
- [ ] R5 Permissions come from the DB record only; client can't grant itself any
- [ ] R6 Response returns token + validity period
- [ ] R7 Every protected request validates signature, expiry, device status, required permission
- [ ] R8 Permissions `lecturas:crear`, `lecturas:leer`, `lecturas:actualizar`; token sent as `Authorization: Bearer`
- [ ] R9 Signing/verification/hashing adapted from the FastAPI JWT docs
- [ ] R10 The 6 routes in the table with their permissions
- [ ] R11 Identity from the JWT only; never from a `sensor_id` in the body
- [ ] R12 Pydantic validation; ORM or parameterized queries
- [ ] R13 Each new measurement = new row; PATCH corrects a reading and records its modification date
- [ ] R14 Status codes 201 / 200 / 401 / 403 / 404 (missing **or** another device's) / 422

Postman
- [ ] P1 valid JWT  · P2 wrong credentials + inactive device  · P3 create/query/update
- [ ] P4 latest + daily averages  · P5 no token / tampered / expired  · P6 missing permission
- [ ] P7 other device's readings (query + modify)  · P8 incomplete fields / wrong types / out of range
- [ ] P9 requests, JSON responses and status codes documented

Wokwi (+ physical ESP32, per the user's decision)
- [ ] W1 ESP32 + temp/humidity sensor  · W2 Wi-Fi  · W3 id + key → JWT  · W4 periodic POSTs
- [ ] W5 results printed on serial monitor  · W6 renews token on expiry
- [ ] W7 queries latest reading + controlled update of one of its own records
- [ ] W8 ≥10 measurements matching across serial monitor, API responses and `datos_sensores` table
