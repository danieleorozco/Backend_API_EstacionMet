# 06. Build plan

**Live status of every step is in `10_progress_log.md`.** This file is the plan; that file is what happened.

## §0. Approval: given on 2026-12-17

The user approved the fork, clone and branch (decision R5-1) and asked for progress to be pushed to GitHub as
the work goes. The clone is at `C:\Users\Daniel.Orozco\Documents\GitHub\vibecode_proj\Backend_API_EstacionMet`
on the laptop SP-HP-LT92 (decision R5-2), branch `sem5-mysql-jwt`.

## §1. Who does what (changed for the laptop by decision R5-3)

| What | Who | Notes |
|---|---|---|
| GitHub CLI, Node.js LTS, MySQL 8.4, MySQL Workbench, Arduino CLI, cloudflared | **Claude**, with winget | Approved "all of it, as needed". Each install is named when it happens |
| MySQL root password | **Claude generates it** (R8-4) | Shown to the user once; kept only in a local file outside the repo |
| Postman desktop | User, if wanted | Only needed to browse the collection by hand. Newman (`npx newman`) runs it without Postman |
| Arduino IDE 2 + Espressif ESP32 board package | User | For uploading to the physical board. The compile check uses arduino-cli |
| Windows firewall rule for TCP 8000 (admin) | Ask first | For the physical board only. The laptop's Wi-Fi is categorised **Public** (see `03`) |
| Wokwi run in the browser | User | Claude prepares the files and the steps |
| Wiring and flashing the real board (ESP32 + BME280) | **Partner, on her MacBook** (round 10) | She runs the API there too. Claude gave the user the steps in chat |
| Partner: MySQL, Arduino IDE 2 and the project on her Mac | Partner | Needed, because she runs the API and the board |

## §2. Steps (after approval)

Run each verification **once, on final code** (user rule). Stop and ask whenever a choice comes up that
`04`/`07` don't cover.

1. **Fork, clone, branch** (done 2026-12-17)
   - `gh repo fork czambranouteq2026/Backend_API_EstacionMet --clone=false`, then a plain `git clone` of the fork.
   - `origin` = `https://github.com/danieleorozco/Backend_API_EstacionMet.git`; `upstream` = the instructor
     (fetch only: its push URL is set to `DISABLED_no_push_to_instructor`).
   - `git checkout -b sem5-mysql-jwt`.
   - Check: `git remote -v`. Nothing is ever pushed to `upstream`.
2. **Requirements**
   - Pick the exact latest versions (§11 of `05`).
   - Create `.venv` with `py -m venv .venv` (Python 3.14 on the laptop); install.
   - Check that wheels also exist for 3.12/Windows and 3.15/macOS arm64 with `pip download`.
3. **Config and DB layer**: `app/config.py`, `app/db.py`, `app/modelos.py`, `sql/esquema.sql`, `sql/permisos.sql`.
4. **Schemas, security, routes**: `app/esquemas.py`, `app/seguridad.py`, `app/rutas/auth.py`,
   `app/rutas/lecturas.py`, `main.py`. Remove the Supabase code, `modelo.py`, and the old `permisos.sql` content.
5. **Scripts**: `scripts/registrar_sensor.py`, `scripts/token_expirado.py`.
6. **Docs**: README (Spanish, outline in `05` §10), `.env.example`, `.gitignore`.
7. **Bring up and smoke test** (needs MySQL installed):
   - Run `esquema.sql` and `permisos.sql`.
   - Register ESP32-01…04 and record their keys for Postman.
   - `python -m uvicorn main:app --reload`.
   - Open `/docs`, Authorize with ESP32-01, create one reading.
8. **Postman**: build the collection + environment (`05` §8); run once with
   `npx newman run ...`; fix failures; save example responses.
9. **Firmware**: write `firmware/wokwi/` (sketch, `diagram.json`, `libraries.txt`) and `firmware/esp32_real/`
   (sketch, `secrets.example.h`). The Wokwi sketch embeds the root certificate of the tunnel (R8-2). Compile
   both with arduino-cli (R8-3), building outside the repo.
10. **Wokwi demo**, with the user at the browser:
    - `TOKEN_EXPIRA_MINUTOS=2`; start the API and `cloudflared tunnel --url http://localhost:8000`.
    - Paste the tunnel URL and key into the Wokwi editor; run ≥12 readings.
    - Collect evidence: serial monitor, API response, Workbench query (`05` §3, §9).
11. **Real board**, done by the partner on her MacBook (round 10): MySQL and the project on her Mac, register
    `ESP32-05`, `secrets.h`, `--host 0.0.0.0`, accept macOS's incoming-connections prompt, upload with
    Arduino IDE 2. The sensor is a BME280 on I2C.
12. **Deliver**: the branch is already pushed after every step (user instruction, 2026-12-17). Still to ask:
    O13 (partner access) and O14 (PR or merge; what gets handed in).

## §3. Git details

- On the laptop, `gh` is signed in as `danieleorozco` over **https** (no ssh keys there). Commits use the
  repo-local identity `Daniel Orozco <…+danieleorozco@users.noreply.github.com>`.
- git is not on PATH on the laptop; use the copy inside GitHub Desktop (path in `03`).
- **Push after each build step** to `origin sem5-mysql-jwt`, and mirror `handoff/` to the Downloads folder.
- End every commit message with the model doing the work, for this session:
  `Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>`
- End PR descriptions with:
  `🤖 Generated with [Claude Code](https://claude.com/claude-code)`
- Never push to or open anything against `czambranouteq2026/Backend_API_EstacionMet`. `gh repo fork` may set the
  instructor's repo as the default for `gh pr create`; always pass `--repo danieleorozco/Backend_API_EstacionMet`.
- Never commit `.env`, `firmware/esp32_real/secrets.h`, or the `postman/*.local.*` environment with real keys.
- The fork is **public** and so is this `handoff/` folder. Never write a password, device key or token into it.

## §4. Old session leftovers (ignore)

The discovery session's throwaway clone was at
`C:\Users\daniel.orozco\AppData\Local\Temp\claude\s\510539129594\scratchpad\repo-clone\Backend_API_EstacionMet`.
Don't rely on it. Use the fork, or `reference/instructor_repo_0ff72b8/` here.
