# 09. How this user wants to be worked with (read before doing anything)

These come from the user's standing instructions across many sessions. They apply here.

## Control and questions
- **The user directs; Claude waits.** Don't start a step (fork, install, code, push) until they say go. If
  they interject, stop and follow the new instruction.
- **Ask development ambiguities; don't assume.** Anything that shapes the build (scope, placement, wording,
  what happens to existing behaviour) gets asked.
- **Format that works:**
  - Finish read-only investigation first.
  - Then ask in rounds of **up to 4** concrete questions with AskUserQuestion.
  - Each question stands on its own (the dialog may hide earlier text).
  - Recommended option first, marked "(Recommended)".
  - The **last option is always an explicit "Let me type my own answer"**.
- **Ask in business terms, not edge-case mechanics.** Keep option text short. If a typed answer is unclear, ask one
  plain question about what they *mean*; don't offer competing formulas.
- **Don't decide on your own mid-build.** If a choice comes up that the answers didn't cover, stop and ask then,
  even if it's small. Wording or layout the user approved is a spec: don't "improve" it unasked.

## Scope and effort
- **No unasked extras.** No features, files, tests or optimisations beyond what was decided.
- **No redundant work.** Run each verification **once, on final code**. Don't re-run whole test suites after every fix.
- **Be careful with large agent fan-outs**: a 20-agent job once used up the user's 5-hour usage limit. Size
  multi-agent work, say the cost first, and do the core deliverable first.

## Conventions
- **Follow the existing repo's conventions over literal input.** The user's typed casing or wording isn't a spec.
  A spec they hand over is a design reference; the repo's habits win (see `02_instructor_repo.md`).
- **Name files descriptively when talking about them**: "the security module (`app/seguridad.py`)", not bare names
  or numbers.
- Plain language in explanations; full sentences; short paragraphs.

## Honesty and safety
- Report outcomes faithfully: if something failed or was skipped, say so with the output.
- Outward-facing actions (creating the fork, pushing, adding collaborators, publishing) need the user's
  confirmation first. When asking for approval, put the question in its own final paragraph, naming the action
  and target in plain words.
- Keep the user's and partner's personal details out of anything sent to external services.
- On Windows, `cd` into project dirs and prefer absolute paths; the Bash tool is Git Bash and PowerShell is 5.1.
