# 04. Decisions log (this is the spec)

All asked 2026-12-16 with AskUserQuestion. "(Recommended)" marks the option Claude recommended. Answers are
**verbatim**. Typed answers are quoted exactly.

## Round 1: architecture and environment

**R1-1 Repo.** *The instructor's repo is a Supabase version with email/password users and full CRUD on
datos_sensor. How should the new MySQL + device-JWT backend relate to it?*
Options: Rework the repo (Recommended) / New separate project / Let me type my own answer.
**Answer (typed):** "I will need to create a fork (or a clone depending on which is correct, I do not want to
make changes to that repo I only want to base stuff off of it and create my own but on my own GH account) of
that repository to make any changes."
→ Own copy on the user's GitHub; never touch the instructor's repo. Settled as a **fork** in R2-1.

**R1-2 MySQL.** *This PC has no MySQL and no Docker. How should the local MySQL database run?*
Options: MySQL 8.4 installer (Recommended) / Docker Desktop / A MySQL I already have / Let me type my own answer.
**Answer:** "MySQL 8.4 installer (Recommended)". Native Windows service + MySQL Workbench; the user installs it
(admin rights).

**R1-3 Wokwi reaching the API.** *A Wokwi-simulated ESP32 can't reach an API on your PC for free... Which route?*
Options: Free tunnel + wokwi.com (Recommended) / Paid Wokwi / course license / Wokwi for VS Code / Let me type my own answer.
**Answer (typed):** "There will be a real ESP32 that connects to all of this. Assume that the Wokwi is just a
simulator but the real project will need to be done with a physical ESP32"
→ A **physical ESP32 is the real target**; Wokwi only simulates it. The route was re-asked in R3-1.

**R1-4 Firmware language.** Options: MicroPython (Recommended) / Arduino C++ / Let me type my own answer.
**Answer:** "Arduino C++". (The user overrode the recommendation.)

## Round 2: setup

**R2-1 Copy type.** Options: Fork (Recommended) / New repo from a clone / Let me type my own answer.
**Answer:** "Fork (Recommended)". The fork stays public (GitHub doesn't allow private forks of public repos)
and is labelled "forked from czambranouteq2026/Backend_API_EstacionMet".

**R2-2 Account.** *This PC's GitHub CLI is signed in as danieleorozco. Which account should own the copy?*
Options: danieleorozco (Recommended) / danieleorozco98 / Let me type my own answer.
**Answer:** "danieleorozco (Recommended)".

**R2-3 Folder.** Options: C:\Users\daniel.orozco\Projects (Recommended) / Next to your work repos (OneDrive) /
Let me type my own answer.
**Answer (typed):** "C:\Users\daniel.orozco\Documents\Vibecode_projects"
→ clone to `C:\Users\daniel.orozco\Documents\Vibecode_projects\Backend_API_EstacionMet`.

**R2-4 Sensor.** Options: DHT22 / AM2302 (Recommended) / DHT11 / Not decided yet / Let me type my own answer.
**Answer:** "DHT22 / AM2302 (Recommended)". Same part as Wokwi. Validation limits **−40…80 °C, 0…100 %** humidity.

## Round 3: connectivity and conventions

**R3-1 Wokwi route.** *The physical ESP32 can reach the API directly over the same Wi-Fi, but the assignment
also needs the Wokwi ESP32 to send ≥10 readings... How should the Wokwi run reach the API?*
Options: Free tunnel, Wokwi only (Recommended) / Paid Wokwi / course license / Let me type my own answer.
**Answer (typed):** "Exactly as it states in the first answer choice. But I want to clarify that there will be
2 separate sets of scripts, one for the real ESP32 hookup and one for the wokwi simulation."
→ Cloudflare quick tunnel for the Wokwi run only. **Two separate, self-contained sketches:**
`firmware/esp32_real/` (LAN http) and `firmware/wokwi/` (tunnel https, `Wokwi-GUEST`, `diagram.json`).
Don't merge them into one shared sketch.

**R3-2 Language.** Options: Spanish, like the repo (Recommended) / Spanish code, English docs / English
throughout / Let me type my own answer.
**Answer:** "Spanish, like the repo (Recommended)". Code names, API messages, README, Postman descriptions and
serial-monitor text are all in Spanish.

**R3-3 sensor_id in a reading body.** Options: Reject it with 422 (Recommended) / Ignore it, save as token's
device / Let me type my own answer.
**Answer:** "Reject it with 422 (Recommended)". Pydantic `extra="forbid"`; the body may only hold measurements.

**R3-4 Day clock for averages.** Options: This PC's local time (Recommended) / UTC / Let me type my own answer.
**Answer:** "UTC". (Overrode the recommendation.) → Daily averages group by **UTC** date, and **all timestamps
are stored and returned in UTC**.

## Round 4: API behaviour and testing

**R4-1 Corrections.** Options: Only the change date (Recommended) / Date plus previous values / Let me type my own answer.
**Answer:** "Only the change date (Recommended)". `updated_at` stays NULL until the first PATCH; old values are
overwritten; no history table.

**R4-2 Swagger sign-in.** Options: sensor_id + key in Authorize (Recommended) / Paste a token / Let me type my own answer.
**Answer:** "sensor_id + key in Authorize (Recommended)". `POST /api/auth/token` accepts **JSON** (ESP32/Postman)
**and** Swagger's form (`username` = sensor_id, `password` = key), like the repo's `/api/login`.

**R4-3 Tests.** Options: Postman via Newman only (Recommended) / Also pytest tests / Let me type my own answer.
**Answer:** "Postman via Newman only (Recommended)". No pytest suite.

**R4-4 Token life.** Options: 30 min; 2 min for demos (Recommended) / 60 minutes / Let me type my own answer.
**Answer:** "30 min; 2 min for demos (Recommended)". `.env` `TOKEN_EXPIRA_MINUTOS=30`; set 2 for demos so a
renewal happens during the 10 readings.

## Defaults stated in the design summary (shown to the user, not objected to)

Treat these as agreed, but **mention them when building** so nothing feels like a rogue decision.
- Stack: FastAPI, SQLAlchemy 2.0 + PyMySQL, MySQL 8.4 LTS, PyJWT HS256, pwdlib Argon2, settings from `.env`
- `sensores`: `id`, `sensor_id` (text, unique), `clave_hash`, `activo`, `permisos` (MySQL SET of the 3), `created_at`
- `datos_sensores`: `id`, `sensor_id` FK, `temp`, `humedad`, `created_at` (server clock), `updated_at`;
  index (`sensor_id`, `created_at`)
- Only Argon2 hashes stored; a script registers a device, generates a random key, shows it once
- Token flow: exists → key → active; claims `{sub, scope, iat, exp}`; response `{access_token, token_type, expires_in}`
- Every protected call: signature + expiry → device still exists and active → permission in the token **and**
  still granted in the DB (deactivation/revocation takes effect immediately). Bad/missing token **401**,
  missing permission **403**
- Every query filtered by the token's `sensor_id`; another device's reading = **404**
- Validation: DHT22 limits; a PATCH needs ≥1 field
- `/promedios`: per day average temp, average humidity, **number of readings**; optional `desde`/`hasta`
- Demo devices: `ESP32-01` all permissions (the boards); `ESP32-02` all (isolation test); `ESP32-03` no
  `actualizar` (403 test); `ESP32-04` inactive (401 test)
- `token_expirado.py` signs an already-expired token for the Postman test
- Postman: collection + environment, saved example responses, status-code tests; run once with Newman before handover
- Firmware: POST every ~15 s, print status + JSON, renew before expiry **and** on any 401; after reading 10
  GET `/ultima` and PATCH it
- Partner needs collaborator access to the fork to push (Claude adds her only if given her username and asked)

---

# Session 2 (2026-12-17, laptop SP-HP-LT92)

Asked with AskUserQuestion, same format as above. These close open items O1–O12 from `07_open_items.md`.

## Round 5: setup on the laptop

**R5-1 Fork account (O1).** *You earlier chose your danieleorozco GitHub account for the fork, but this laptop
is only signed in as danieleorozco98. Which account should own the fork (work goes on a new branch named
sem5-mysql-jwt)?*
Options: danieleorozco (Recommended) / danieleorozco98 / Let me type my own answer.
**Answer:** "danieleorozco (Recommended)". This is also the go-ahead to fork, clone and branch (O1). Commits in
this repo are authored with the danieleorozco noreply identity (repo-local setting; the laptop's global git
identity is untouched).

**R5-2 Clone folder.** *The folder you chose earlier, Documents\Vibecode_projects, does not exist on this
laptop. Where should the project clone go?*
Options: Documents\Vibecode_projects (Recommended) / Documents\GitHub / Let me type my own answer.
**Answer (typed):** "C:\Users\Daniel.Orozco\Documents\GitHub\vibecode_proj"
→ treated as the parent folder: the clone is `C:\Users\Daniel.Orozco\Documents\GitHub\vibecode_proj\Backend_API_EstacionMet`.
(On the first PC the decided path was `Documents\Vibecode_projects`; R2-3 still describes that machine.)

**R5-3 Installs.** *This laptop has Python 3.14 and git, but no GitHub CLI, Node.js, MySQL 8.4, MySQL Workbench
or cloudflared. This session has admin rights. What may I install with winget?*
Options: All of it, as needed (Recommended) / GitHub CLI and Node.js only / Nothing; I install it myself /
Let me type my own answer.
**Answer:** "All of it, as needed (Recommended)". Claude installs with winget and names each install. This
replaces the R1-2 detail "the user installs MySQL" **on this laptop**.

**R5-4 Where the handoff notes are saved off the laptop.** *The fork is public, so anything in it is visible to
your instructor.*
Options: Private GitHub repo (Recommended) / Inside the public fork / OneDrive copy / Let me type my own answer.
**Answer:** "Inside the public fork". (Overrode the recommendation.) → this folder lives at `handoff/` in the
fork, on the working branch, and is mirrored to the folder the user named
(`C:\Users\Daniel.Orozco\Downloads\SEM5_EstacionMet_handoff\SEM5_EstacionMet_handoff`) after every update.

**Standing instruction from the session's opening message (verbatim):** "As you work, make sure that the
progress is saved in GitHub or some other place that is not locally. Also update the folder that I have
mentioned with the progress you have done once you begin."
→ push the branch to the fork after each build step (this replaces "ask before pushing" in the old step 12),
and keep the handoff folder current.

## Round 6: code shape

**R6-1 Start command (O2).** Options: Keep main:app (Recommended) / Change to app.main:app / Let me type my own answer.
**Answer:** "Keep main:app (Recommended)". Small root `main.py`; the rest in `app/`.

**R6-2 MySQL login (O3).** Options: Limited user estacion_api (Recommended) / root / Let me type my own answer.
**Answer:** "Limited user estacion_api (Recommended)". Created by `sql/permisos.sql`; SELECT/INSERT/UPDATE on
`estacion_met` only. Database name `estacion_met` accepted.

**R6-3 Elastic Beanstalk leftovers (O4).** Options: Remove section, keep Procfile (Recommended) / Remove both /
Keep both / Let me type my own answer.
**Answer:** "Keep both". (Overrode the recommendation.) → the Procfile stays as the instructor wrote it, and the
README's Beanstalk section is **rewritten for MySQL** instead of deleted.

**R6-4 Wrong types (O5).** Options: Reject with 422 (Recommended) / Accept and convert / Let me type my own answer.
**Answer:** "Reject with 422 (Recommended)". Strict numbers: `"24.5"` and `true` are rejected; JSON integers
such as `24` are still valid numbers.

## Round 7: API details and device identity

**R7-1 GitHub sign-in.** Device-code sign-in of the GitHub CLI in the browser.
**Answer:** "Done, approved as danieleorozco". Verified with `gh api user` → `danieleorozco`.

**R7-2 Swagger permission boxes (O6).** Options: Hide the boxes (Recommended) / Show the boxes / Let me type my own answer.
**Answer:** "Hide the boxes (Recommended)".

**R7-3 List shape (O7).** Options: Plain list (Recommended) / List plus total count / Let me type my own answer.
**Answer:** "Plain list (Recommended)".

**R7-4 Physical board identity (O11).** Options: Own device ESP32-05 (Recommended) / Share ESP32-01 / Let me type my own answer.
**Answer:** "Own device ESP32-05 (Recommended)".

## Round 8: firmware and MySQL root

**R8-1 Controlled correction (O10).** Options: Temp minus 0.5 °C (Recommended) / Fixed value, temp = 25.0 /
Let me type my own answer.
**Answer:** "Temp minus 0.5 °C (Recommended)".

**R8-2 Wokwi HTTPS (O8).** Options: Skip the certificate check (Recommended) / Embed a root certificate /
Let me type my own answer.
**Answer:** "Embed a root certificate". (Overrode the recommendation.) → the Wokwi sketch verifies the tunnel's
certificate with `WiFiClientSecure.setCACert(...)`; no `setInsecure()`.

**R8-3 Compile check (O12).** Options: Yes, compile both here (Recommended) / No extra install / Let me type my own answer.
**Answer:** "Yes, compile both here (Recommended)". arduino-cli + the ESP32 core on the laptop.

**R8-4 MySQL root password.** Options: I generate it (Recommended) / You set it yourself / Let me type my own answer.
**Answer:** "I generate it (Recommended)". Claude generates a random root password, shows it to the user once,
and keeps it only in a local file outside the repo. It never goes to GitHub or into this folder.

## Settled without a question

- **O9 Wokwi key exposure.** Not asked: the existing rule "never commit a real key" already decides it, and the
  fork is public. The committed Wokwi sketch carries a placeholder key; the real key is pasted only in the
  Wokwi editor, and the README tells the user to re-register the device (new key) after the demo.
- **Python on the laptop is 3.14.3** (the first PC had 3.12.8, the partner has 3.15). The requirements must
  install on all three. Stated to the user as a default.
- **Commit trailer** names the model actually doing the work in this session:
  `Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>`.

## Round 9: after the build (same day)

**R9-1 Wokwi run now?** *The next step is the Wokwi run, which needs you at wokwi.com in a browser. Starting it
opens a temporary public Cloudflare address to the API on this laptop.*
Options: Yes, set it up now / Later / Let me type my own answer.
**Answer:** "Later". The API Claude had started was stopped. Nothing is exposed; no tunnel has been opened.

**R9-2 Test rows.** *The readings table holds 5 test rows from my smoke test and the Postman runs. Should I
delete them before the Wokwi run?*
Options: Delete them (Recommended) / Keep them / Let me type my own answer.
**Answer:** "Delete them (Recommended)". Done as root with `DELETE FROM estacion_met.datos_sensores;`. The
table is empty, the next `id` is 6, and the devices and keys are untouched. (Running the Postman collection
again will add two new rows.)

**R9-3 Partner access (O13).** Options: Not now (Recommended) / Yes, add her / Let me type my own answer.
**Answer (typed):** yes, add her, followed by her GitHub username. The username is left out of this file
because the folder is public; it can be read with `gh api repos/danieleorozco/Backend_API_EstacionMet/invitations`
or `.../collaborators`. Invited as a collaborator with write access; the invitation is pending until she
accepts it.

**R9-4 Delivery (O14).** Options: Pull request in your fork (Recommended) / Merge into main now / Leave it on
the branch / Let me type my own answer.
**Answer:** "Pull request in your fork (Recommended)". Pull request 1 is open inside the fork, from
`sem5-mysql-jwt` into `main`. **The user reviews and merges it himself; Claude does not merge it.**

## Round 10: the real board changes (same day)

**User instruction** (verbatim, except that the Wi-Fi name and password he gave are left out because this
folder is public): "My partner will be the one running all of the code using the real ESP32 which she has
connected and plugged into her macbook. Consider that her wifi network name is [given in chat] and the password
is [given in chat]. Also, the sensor that she will be using is actually a BME280 sensor, so the code will need
to be adapted to these specs. Lastly, give me the steps for how she should run this whole process with the real
ESP32 on her macbook in this chat at the end."

This **replaces R2-4 (DHT22) for the physical board**. What follows from it:
- `firmware/esp32_real/` reads a **BME280 over I2C**. Step 11 (the real board) is now done **by the partner on
  her MacBook**, with her own MySQL, `.env` and registered devices.
- Her Wi-Fi name and password go **only** into her local, git-ignored `secrets.h`. They are not in the repo or
  in these notes.
- Defaults Claude stated to the user without asking: wiring on the ESP32's standard I2C pins (SDA GPIO 21,
  SCL GPIO 22); the sketch tries both BME280 addresses (0x76, 0x77); **the Wokwi sketch stays on the DHT22**.

**R10-1 Pressure.** *The BME280 also measures air pressure, which the current design leaves out. Should the
system store pressure too?*
Options: No, temp and humidity only (Recommended) / Yes, add pressure / Let me type my own answer.
**Answer:** "No, temp and humidity only (Recommended)". No change to the database, the API or the collection.

**R10-2 Temperature limits.** *The API rejects temperatures above 80 °C because that was the DHT22's limit. The
BME280 measures up to 85 °C. Which temperature limits should the API accept?*
Options: -40 to 85 °C (Recommended) / Keep -40 to 80 °C / Let me type my own answer.
**Answer:** "-40 to 85 °C (Recommended)". This replaces the −40…80 °C limit of R2-4. Humidity stays 0…100 %.

## After round 10 (2026-12-18 UTC, same working session)

- **The user merged pull request 1 himself** (2026-12-17 23:25 UTC), before the BME280 commit was pushed. So
  `main` had the whole project but still the DHT22 version of the real-board sketch and the 80 °C limit.
- **User instruction** (verbatim): "ensure that the changes are in the GH repo and make the steps written out
  with more explanation and less technical language."
- What Claude did: confirmed the branch on GitHub equals the local clone; found that `main` was missing exactly
  one commit (the BME280 change); **opened pull request 2** inside the fork (`sem5-mysql-jwt` into `main`) for
  it; asked the user whether Claude should merge it or he will. **The user merged pull request 2 himself**
  (2026-12-18 00:59 UTC), so `main` now has the BME280 version and a plain `git clone` gets it. The pattern so
  far: Claude opens pull requests inside the fork, the user merges them.
- **User instruction** (verbatim): "produce one more file (in my Downloads is fine) that will help orient her
  Claude Desktop agent (she does not have Claude Code) on how she should setup everything on her end, as this is
  in relation to: the repository you have created (since her Claude Desktop will not have access to view this),
  all of the hardware and software that she must setup (given she is also on MacOS), and the overall objective
  of the homework assignment as we understand it and as we have developed it thus far. (also keep in mind her
  native language is Spanish). This file she should be able to drop it into her Claude session to help her
  reach the objective with respect to all that I have previously mentioned." Done: see "Context file for the
  partner's Claude Desktop" in `10_progress_log.md`. Claude's choices, told to the user: the file is in
  Spanish, and her Wi-Fi password is left as a placeholder in it.
- The steps for the partner were rewritten in plain language and given to the user in chat (they contain her
  Wi-Fi details, so they are not in this public folder). The README's "ESP32 físico" section has the same
  procedure.
- **For the record:** a pull request against the *instructor's* repository was opened from the user's GitHub
  account on the GitHub website at 2026-12-18 00:49 UTC and closed by the same account three minutes later,
  unmerged. Claude did not open it and has not touched it. GitHub's "Compare & pull request" button on a fork
  targets the original repository by default; the base repository must be changed to the fork by hand. The rule
  stands: nothing is pushed to or opened against the instructor's repository.

## Still open

- **What gets handed in** (the second half of O14): repo link, Postman export, screenshots of the serial
  monitor / Postman / Workbench? Not answered yet.
