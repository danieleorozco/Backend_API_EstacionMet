# 07. Open items

These were the small choices the discovery rounds didn't cover. **O1–O14 were answered on 2026-12-17**
(session 2); the verbatim answers are in `04_decisions_log.md`, rounds 5–9. Only one part of O14 is still
open: what gets handed in.

Per the user's rules, **ask; don't decide silently**. Use AskUserQuestion rounds of ≤4, recommended option
first, last option "Let me type my own answer". Tick each item and copy the answer into `04_decisions_log.md`.

## Before step 1
- [x] **O1 Approval** to fork, clone and branch. **Approved (R5-1).** Fork on `danieleorozco`, branch
  `sem5-mysql-jwt`.
- [x] **O2 Entry point.** **Keep `main:app` (R6-1):** a small root `main.py`, other modules in `app/`.

## Before the database work
- [x] **O3 MySQL login for the API.** **Limited user `estacion_api` (R6-2)**, created by `sql/permisos.sql`;
  database `estacion_met`.
- [x] **O4 Elastic Beanstalk leftovers.** **Keep both (R6-3):** the Procfile stays untouched and the README's
  Beanstalk section is rewritten for MySQL.

## During the API build
- [x] **O5 Strict number types.** **Reject with 422 (R6-4).**
- [x] **O6 Swagger scope boxes.** **Hidden (R7-2).**
- [x] **O7 List response shape.** **Plain list (R7-3).**

## During the firmware
- [x] **O8 Wokwi HTTPS.** **Embed a root certificate (R8-2).** The user overrode the recommended
  `setInsecure()`.
- [x] **O9 Wokwi key exposure.** Settled without a question by the existing no-secrets rule: placeholder key in
  the committed sketch, real key only in the Wokwi editor, re-register after the demo.
- [x] **O10 The controlled correction.** **Temp minus 0.5 °C (R8-1).**
- [x] **O11 Device ids.** **The physical board is its own device, `ESP32-05` (R7-4).**
- [x] **O12 Compile check.** **Yes (R8-3):** arduino-cli + the ESP32 core on the laptop, both sketches compiled.

## At the end
- [x] **O13 Partner access.** **Yes (R9-3).** The partner's GitHub account was invited as a collaborator with
  write access on 2026-12-17; the invitation is pending until she accepts.
- [x] **O14 Delivery, first half.** **Pull request inside the fork (R9-4):** pull request 1, `sem5-mysql-jwt`
  into `main`, **merged by the user on 2026-12-17**. Pull request 2 (the BME280 change, pushed after that merge)
  was **merged by the user on 2026-12-18 (UTC)**. Later commits on the branch need a new pull request each time.
- [ ] **O14 Delivery, second half (still open).** What gets handed in: repo link, Postman export, screenshots
  of the serial monitor / Postman / Workbench?
