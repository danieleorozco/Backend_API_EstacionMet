# 02. The instructor's repo

- URL: https://github.com/czambranouteq2026/Backend_API_EstacionMet (public; single branch `main`)
- Snapshot: `reference/instructor_repo_0ff72b8/` = every file at commit `0ff72b8` ("Adding some changes",
  2026-12-12). 6 commits, all by Cristian Zambrano on 2026-12-12; a merge commit mentions an older repo
  `czambranouteq2026/Beanstalk-BIU`.
- Files: `main.py` (162 lines), `modelo.py`, `permisos.sql`, `requirements.txt`, `Procfile`, `.env.example`,
  `.gitignore`, `README.md` (Spanish, ~260 lines).
- **The user does not want this repo changed.** Work happens in a fork on `danieleorozco` (decision R2-1).

## What it is

A **Supabase** version of the weather-station API (title "BIU | Estación Meteorológica", Universidad de Ibagué):
- `POST /api/login`: email + password are relayed to **Supabase Auth** (`/auth/v1/token?grant_type=password`)
  and Supabase's `{access_token, token_type: "bearer", expires_in}` comes back. The handler accepts **both
  JSON and `application/x-www-form-urlencoded`** (the form is what Swagger's Authorize button sends). It parses
  the form manually with `parse_qs` (no `python-multipart`), returns 415 for other content types and 422 for
  bad input, and sets `Cache-Control: no-store` + `Pragma: no-cache`.
- `OAuth2PasswordBearer(tokenUrl="api/login", auto_error=False)`; the `token()` dependency raises 401 if missing.
- A generic `crud_router(modelo)` builds `/api/datos_sensor`:
  - `GET ""` with `id_sensor`, `limit` (1–200, default 20), `offset` (≥0); order `created_at.desc,id.desc`
  - `GET /{id}`
  - `POST ""` (201)
  - `PUT /{id}`
  - `PATCH /{id}` (422 "Indique al menos un campo" if the body is empty)
  - `DELETE /{id}` (204)
  
  Every write forwards the user's JWT to Supabase's REST API, and RLS policies do the authorisation. A missing
  row gives one 404, "Registro inexistente o sin autorización".
- `modelo.py`: `DatosSensor(BaseModel)` with `model_config = ConfigDict(extra="forbid", allow_inf_nan=False)`;
  fields `temp`, `presion`, `humedad` (all `float | None`), `id_sensor: int | None` (smallint range).
- Table (Postgres): `datos_sensor(id bigint identity PK, created_at timestamptz default now(), temp, presion,
  humedad double precision, id_sensor smallint)`.
- `permisos.sql`: Supabase RLS / GRANT policies letting a single user UUID write (least-privilege pattern).
- Startup check: refuses to start (`RuntimeError`) unless `SUPABASE_URL` is https with no path and
  `SUPABASE_KEY` starts with `sb_publishable_` and isn't the `REEMPLAZAR` placeholder.
- `requirements.txt` (exact pins): `fastapi==0.168.0`, `httpx==0.29.0`, `pydantic==2.14.4`, `uvicorn==0.56.0`,
  `python-dotenv==1.2.4`.
- `Procfile`: `web: uvicorn main:app --host 0.0.0.0 --port 8000 --proxy-headers` (AWS Elastic Beanstalk).
- README (Spanish) covers Supabase setup, venv on Windows **and** Linux/macOS, `.env`, running with
  `python -m uvicorn main:app --reload`, Swagger Authorize steps, security notes and Elastic Beanstalk deployment.

## What carries over (conventions to keep, per decisions + "follow repo conventions")

- FastAPI + Pydantic v2; models with `extra="forbid"` and `allow_inf_nan=False`
- `/api/` route prefix; `GET /` health response `{"estado": "API iniciada", "docs": "/docs"}`
- Pagination `limit` (1–200, default 20) + `offset` (≥0); newest first (`created_at desc, id desc`); plain list response
- One 404 for "doesn't exist" and "not yours"
- 422 "Indique al menos un campo" for an empty PATCH
- The token endpoint accepts JSON **and** the Swagger form (decision R4-2), parsed like the repo does; token
  response shape `{access_token, token_type: "bearer", expires_in}`; `no-store` headers
- Refuse to start on placeholder/invalid config (like the `REEMPLAZAR` check)
- Exact-pinned `requirements.txt`, `.env.example`, `.gitignore` (.env, .venv/, __pycache__/)
- Spanish naming and Spanish README with Windows + macOS/Linux steps
- Column names the assignment doesn't fix keep the repo's: `temp`, `humedad`, `created_at` (+ new `updated_at`)
- A least-privilege SQL file, as an analogue of `permisos.sql` (see open item O3)
- `uvicorn main:app` entry point, so the partner's habit and the Procfile keep working (see open item O2)

## What gets replaced

| Instructor repo | New version |
|---|---|
| Supabase Data API over httpx | Local MySQL 8.4 via SQLAlchemy |
| Supabase Auth users (email/password) | Devices in `sensores` |
| `/api/login` | `/api/auth/token` |
| `/api/datos_sensor` CRUD, including PUT / DELETE / GET by id | The 5 `/api/lecturas` routes |
| `datos_sensor` table | `datos_sensores` |
| `id_sensor` smallint | `sensor_id` text |
| `presion` | Dropped (DHT22 has no pressure) |
| `permisos.sql` RLS | MySQL user grants |
| Elastic Beanstalk README section | Removed (the assignment is local; see open item O4 for the Procfile) |
