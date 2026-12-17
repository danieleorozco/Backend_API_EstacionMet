# 08. Partner's terminal output (pasted by the user 2026-12-16), with interpretation

The partner (Valentina, MacBook Air, zsh) ran the **instructor's Supabase version** on 2026-12-15. Key lines and
what they mean:

| Line(s) | Meaning |
|---|---|
| `git clone https://github.com/czambranouteq2026/Backend_API_EstacionMet.git` (25 objects) | A plain clone of the instructor's repo on her Desktop, **not a fork**. She has no write access, so she can't change it. Once the user's fork exists she should re-clone it or run `git remote set-url origin <fork URL>`. |
| `.venv/lib/python3.15/site-packages` | She's on **Python 3.15**; this PC has 3.12. New requirements must work on both. |
| `pip install -r requirements.txt` → `Successfully installed ... fastapi-0.168.0 ... pydantic-core-2.50.5 (cp315 macosx arm64) ...` | All 5 pinned packages and their dependencies installed with **no errors**. FastAPI 0.168 pulls in `starlette 1.10.0` and `opentelemetry-api`. |
| `cp .env.example .env` / `open -e .env` **run twice** | The second `cp` **overwrites** `.env`, so anything typed after the first run is lost. She apparently filled it in after the second run. |
| `Uvicorn running on http://127.0.0.1:8000` … `Application startup complete.` | The repo's `main.py` refuses to start unless `.env` has an https Supabase URL and a `sb_publishable_` key that isn't the `REEMPLAZAR` placeholder. So her `.env` **passed that format check**. That does **not** prove the Supabase values are real: Supabase is only contacted on `/api/...` requests. |
| `GET /docs 200`, `GET /openapi.json 200` | The Swagger page loaded in her browser. |
| `GET /apple-touch-icon-precomposed.png 404`, `/apple-touch-icon.png 404`, `/favicon.ico 404` | **Harmless.** The browser (probably Safari) automatically asks for site icons, and the API has none. |
| No `/api/...` lines | She hasn't tried login, reading or writing, so the Supabase connection is **untested**. |

Implications for the project:
- Her venv and `.env` habits carry over. The Supabase settings don't (the assignment replaces Supabase with local MySQL + device keys).
- `127.0.0.1` means only her own Mac can reach the server. A **physical ESP32 needs `--host 0.0.0.0`** plus a
  firewall allowance; on macOS, accept the "incoming connections" prompt for Python.
- The README must keep macOS steps (venv, `cp`, MySQL install) alongside Windows ones.
- She'll need collaborator access to the fork to push (open item O13).
