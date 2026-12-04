# Stage 0 — Orient

You are in orient. Read **only** the user's task text, plus `nav-digest.json`
if a previous run left one. Do not open the plan, dispatch, review, or
approve files yet.

## Do

- Host is already fixed by the router (Level 1). Read no other host's adapter.
- Pairing: if no Navigator/Builder pairing is supplied, load
  `references/models.md` and confirm it now — reuse last first, then
  defaults, then ask only for what is still missing. Do not start tracing
  until the pairing is fixed.
- Keep Navigator's first input minimal: this file, the host adapter, and
  the task text — nothing else.
- Restate the requested outcome and constraints briefly.
- Trace the behavior from its entry point through state, dependencies, and
  validation surfaces. Prefer reproduction or failing-test evidence, then
  call sites and tests, then runtime implementations, then local docs and
  history.
- For a larger scope, run `prewalk_explore.py` to build one deterministic
  `exploration-index.json` plus a small `nav-digest.json`, and read **only
  the digest** for classification. Query the index later with
  `prewalk_explore.py query --symbol <name>` when a symbol is needed.
- Record the leading explanation and the eliminated hypotheses.

## Exit

- Load `stages/01-plan.md`.
