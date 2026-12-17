# SEM5 EstacionMet: session handoff (START HERE)

First written 2026-12-16 at the end of the discovery session. **Updated 2026-12-17 by the build session.** It
lets a new Claude Code session with **zero context** pick up as if it were the same session. Everything
learned is in this folder; nothing depends on a session's temporary files.

## Status in one paragraph

Discovery is complete and **the build has started** (2026-12-17, on the laptop SP-HP-LT92). The user approved
the fork and answered the open items O1–O12 (rounds 5–8 in the decisions log); only O13 and O14 remain, and
they belong to the end of the project. The fork `danieleorozco/Backend_API_EstacionMet` exists, is cloned to
`C:\Users\Daniel.Orozco\Documents\GitHub\vibecode_proj\Backend_API_EstacionMet`, and the work is on branch
`sem5-mysql-jwt`, pushed to GitHub after every step.

**For exactly what is done and what comes next, read the progress log
([`10_progress_log.md`](10_progress_log.md)) first.**

## Where this folder lives

- **In the fork** (decision R5-4): `handoff/` on branch `sem5-mysql-jwt` of
  https://github.com/danieleorozco/Backend_API_EstacionMet. This is the copy that is edited.
- **Mirror on the laptop:** `C:\Users\Daniel.Orozco\Downloads\SEM5_EstacionMet_handoff\SEM5_EstacionMet_handoff`,
  refreshed after every update.

The fork is public, so **no password, device key or token is ever written here.**

## Read in this order

| File | What it holds |
|---|---|
| [`10_progress_log.md`](10_progress_log.md) | **Current state.** What has been built, verified and pushed, and the next step |
| [`09_working_rules.md`](09_working_rules.md) | How this user wants to be worked with: ask, don't assume; question format; no unasked extras |
| [`01_assignment.md`](01_assignment.md) | Full transcription of the assignment + requirement checklist (the PDF is in `reference/`) |
| [`02_instructor_repo.md`](02_instructor_repo.md) | What the instructor's repo is, what carries over, what gets replaced (snapshot in `reference/instructor_repo_0ff72b8/`) |
| [`03_environment_and_research.md`](03_environment_and_research.md) | The build laptop's tools, the first PC, the FastAPI security docs findings, the Wokwi findings, library gotchas |
| [`04_decisions_log.md`](04_decisions_log.md) | Every question asked, the options, and the user's **verbatim** answers (8 rounds). This is the spec |
| [`05_design.md`](05_design.md) | The full technical design: layout, schema, API contract, security flow, Postman plan, both firmware sketches |
| [`06_build_plan.md`](06_build_plan.md) | Ordered build steps with verification, who does what, git details |
| [`07_open_items.md`](07_open_items.md) | The open items; O1–O12 answered, O13/O14 still to ask at the end |
| [`08_partner_terminal_output.md`](08_partner_terminal_output.md) | The partner's Mac terminal run of the instructor's repo, and what it means |
| [`RESUME_PROMPT.md`](RESUME_PROMPT.md) | Paste-ready prompt to start the next session |
| `reference/SEM5 Assignment.pdf` | The original assignment |
| `reference/instructor_repo_0ff72b8/` | Byte copy of the instructor's repo at commit `0ff72b8` (2026-12-12) |

## People

- **User**: Daniel Orozco. Owns the decisions. GitHub `danieleorozco` (owns the fork; the GitHub CLI on the
  laptop is signed in as this account).
- **Partner**: Valentina, working on the same assignment on a MacBook Air with **Python 3.15**.
- **Instructor**: Cristian Zambrano, owner of `czambranouteq2026/Backend_API_EstacionMet` (read-only base,
  never change it; the clone's `upstream` push URL is disabled on purpose).

## What a new session should do first

1. Read the progress log (`10_progress_log.md`), then the working rules (`09_working_rules.md`), then the rest.
2. Run `git status` and `git log --oneline -n 10` in the clone and compare with the progress log.
3. Continue from the "Next step" at the top of the progress log, following `06_build_plan.md`.
4. Keep this folder current: append to the progress log after each step, add any new decision to
   `04_decisions_log.md`, commit, push, and mirror `handoff/` to the Downloads folder.
