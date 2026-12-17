# 03. Environment and research findings (all checked 2026-12-16)

## The build laptop, SP-HP-LT92 (checked 2026-12-17; **the build happens here**)

| Item | State on 2026-12-17 |
|---|---|
| Python | **3.14.3** (`py -0p` shows only 3.14). `uv` 0.10.7 is also installed |
| git | Not on PATH. The copy inside GitHub Desktop works: `%LOCALAPPDATA%\GitHubDesktop\app-3.5.7\resources\app\git\cmd\git.exe` (2.53) |
| GitHub CLI | **Installed 2026-12-17** (winget, 2.108.0) at `C:\Program Files\GitHub CLI\gh.exe`. Signed in as **danieleorozco** by device code; git protocol **https**; scopes `repo`, `read:org`, `gist` |
| git identity | Global identity is `danieleorozco98` (left untouched). The clone has a **repo-local** identity: `Daniel Orozco` + the danieleorozco noreply address |
| Push credentials | Repo-local only: `.git/config` has a `credential "https://github.com"` helper that calls `gh auth git-credential`. Nothing global was changed |
| ssh keys | None, so remotes use https |
| Node.js, MySQL 8.4, Workbench, Arduino CLI, cloudflared | Were missing; installed with winget on 2026-12-17 (see `10_progress_log.md` for the result of each) |
| Postman desktop | Not installed (only Newman is needed for the build) |
| Admin rights | The Claude Code session runs elevated |
| Wi-Fi | Network category is **Public**, so a firewall rule for the physical board must cover the Public profile (or the network must be switched to Private) |
| Shell | Windows PowerShell 5.1 only (no Git Bash on PATH) |

Clone: `C:\Users\Daniel.Orozco\Documents\GitHub\vibecode_proj\Backend_API_EstacionMet` (decision R5-2).
The handoff notes live in the clone's `handoff/` folder and are mirrored to
`C:\Users\Daniel.Orozco\Downloads\SEM5_EstacionMet_handoff\SEM5_EstacionMet_handoff`.

New PowerShell windows opened after the installs have the new tools on PATH. A session that was already open
needs full paths.

## The first PC (Windows 11, user `daniel.orozco`; discovery session only)

| Item | State |
|---|---|
| Python | **3.12.8** at `C:\Users\daniel.orozco\AppData\Local\Programs\Python\Python312` (`py -0p` shows only 3.12) |
| MySQL | **Not installed** (`mysql`/`mysqld` not on PATH, no `C:\Program Files\MySQL`) |
| Docker | Not installed |
| XAMPP | Not installed |
| Postman | Not installed (no `%LOCALAPPDATA%\Postman`) |
| Newman | Not installed; **Node + npm are installed**, so `npx newman` works without a global install |
| winget | Available |
| cloudflared | Not installed |
| Arduino IDE / PlatformIO | Not checked; assume not installed |
| `gh` | Signed in as **danieleorozco** (keyring); git protocol **ssh**; scopes include `repo`, `workflow` |
| git identity | `user.name` = "Daniel Orozco", `user.email` = a `@users.noreply.github.com` address |
| Shells | Claude Code here has Bash (Git Bash) and PowerShell 5.1 |

Project folder chosen by the user: `C:\Users\daniel.orozco\Documents\Vibecode_projects` (existed, was empty).
The clone goes to `...\Vibecode_projects\Backend_API_EstacionMet`. This handoff sits beside it.

**Partner's machine:** MacBook Air, Python **3.15**. The instructor's pinned requirements installed cleanly
there, including the `pydantic-core` cp315 macOS arm64 wheel. The new requirements must install on **3.14
(the build laptop), 3.12 (the first PC) and 3.15 (macOS)**.

## FastAPI security docs (read 2026-12-16)

Page: https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/
- JWT library: **PyJWT** (`import jwt`, `from jwt.exceptions import InvalidTokenError`), install `pyjwt`.
- Hashing: **pwdlib with Argon2**, install `"pwdlib[argon2]"`; `password_hash = PasswordHash.recommended()`;
  hashes start with `$argon2id$`.
- `SECRET_KEY` generated with `openssl rand -hex 32`; `ALGORITHM = "HS256"`; `ACCESS_TOKEN_EXPIRE_MINUTES = 30`.
- **Timing-attack guard:** `DUMMY_HASH = password_hash.hash("dummypassword")`. When the user isn't found it
  still calls `verify_password(password, DUMMY_HASH)`, then fails. **Copy this for unknown `sensor_id`s.**
- Decoding: `jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])`, catching `InvalidTokenError`
  (`ExpiredSignatureError` is a subclass, so catch it first for a distinct message).
- The docs' token endpoint takes `OAuth2PasswordRequestForm` (form `username`/`password`) and returns
  `{access_token, token_type}`.

Page: https://fastapi.tiangolo.com/advanced/security/oauth2-scopes/
- Scopes go in a JWT claim **`scope`**, one space-separated string:
  `data={"sub": ..., "scope": " ".join(scopes)}`; decoded with `payload.get("scope", "").split(" ")`.
- Per-route requirement: `Security(get_current_user, scopes=["items"])`; the dependency receives
  `security_scopes: SecurityScopes`; `OAuth2PasswordBearer(tokenUrl=..., scopes={...})` documents them.
- The docs raise **401** "Not enough permissions" with `WWW-Authenticate: Bearer scope="..."` when a scope is
  missing. **The assignment wants 403. Deliberate deviation.**
- The docs' example grants whatever scopes the client requests in the form. **The assignment forbids that:
  scopes come only from the DB. Deliberate deviation.**

PyJWT gotcha: since PyJWT 2.10, `sub` **must be a string** (otherwise `InvalidSubjectError`). That's why
`sensor_id` is text (e.g. `ESP32-01`), not the repo's smallint.

## Wokwi findings (docs.wokwi.com + wokwi.com/pricing, docs build dated 2026-12-08)

- **The browser simulator can't reach the user's PC for free.** The Public Gateway (free) "enables access to
  the internet, but not to your local network". The **Private Gateway** (`wokwigw`, from GitHub releases;
  F1 → "Enable Private Wokwi IoT Gateway"; not in Safari) is "only available for paying users". Pricing lists
  it from **Hobby (~€7/mo annual)**.
- With the Private Gateway the ESP32 reaches the host at `http://host.wokwi.internal:<port>/`.
- **Wokwi for VS Code** bundles the private gateway, but its license is listed under Hobby+ (€12/mo) / Pro.
  `/license` offers a "personal 30-day license" and says it's free for open source; free status for students is
  not stated. Firmware must be **built locally** (PlatformIO / Arduino CLI) and pointed to in `wokwi.toml`.
- Simulated Wi-Fi: SSID **`Wokwi-GUEST`**, no password, channel 6 (`WiFi.begin("Wokwi-GUEST", "", 6)`). The
  ESP32 gets 10.10.0.2 on the public gateway.
- **DHT22** part `wokwi-dht22`: defaults temperature 24 °C, humidity 40 %, changed with sliders by clicking the
  part. Wokwi warns: on ESP32 use **"DHT sensor library for ESPx"**; other DHT libraries "may not work reliably".
- Wokwi CLI exists (`wokwi-cli <dir>`, needs a `WOKWI_CLI_TOKEN` from wokwi.com/dashboard/ci). Not needed.
- MicroPython is supported, but the user chose **Arduino C++**.
- Not verified: whether free wokwi.com projects can be private. Assume a saved project is **public**, so don't
  save a real device key in it (see open item O9).

**Chosen route (decision R3-1):** free **Cloudflare quick tunnel** for the Wokwi run only.
`cloudflared tunnel --url http://localhost:8000` prints a temporary `https://<random>.trycloudflare.com`
address that changes every run. Install with `winget install Cloudflare.cloudflared`. The ESP32 then needs
HTTPS (`WiFiClientSecure`; see open item O8).

## Physical ESP32 networking facts (for the real-board sketch)

- ESP32 Wi-Fi is **2.4 GHz only**.
- The API must listen on all interfaces: `python -m uvicorn main:app --host 0.0.0.0 --port 8000`. The default
  `127.0.0.1` is reachable only from the same computer. The partner's run showed `127.0.0.1`.
- Windows needs an inbound firewall rule for TCP 8000 (admin), e.g.
  `New-NetFirewallRule -DisplayName "EstacionMet API 8000" -Direction Inbound -Protocol TCP -LocalPort 8000 -Action Allow -Profile Private`.
  macOS shows an "accept incoming connections" prompt for Python.
- The board calls `http://<computer's LAN IPv4>:8000` (from `ipconfig` / macOS network settings).
- Corporate or guest Wi-Fi often has **client isolation** (devices can't reach each other). Use a home network or
  a phone hotspot if the board can't reach the PC.
