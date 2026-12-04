# Stage 3 — Review

You are in review. Read **only** `builder-review.json`,
`builder-review.patch`, and the `validation/` records in the run directory.
Do not read the changed source files beyond what the patch shows, and do not
read any reference doc.

## Do

- Require a real diff (added/removed lines, not prose), a PID/session that
  matches the live session, and passing independent validation. A claimed
  pass without a log is a fail.
- Check requirement coverage and behavioral correctness; root-cause
  alignment; error paths, concurrency, security, compatibility; test quality
  and gaps between claimed and observed validation; and unrelated changes.
- Report findings by severity with file paths and line numbers. If there are
  none, say so and list the residual risks.
- An `escalated`/`blocked` return is reviewed the same way: decide explicitly
  whether it is genuinely a Navigator decision before resuming the session.

## Exit

- Clean, or only residual risks: load `stages/04-approve.md`.
- Findings that need fixing: stop, send the Builder one correction delta
  listing them. Do not load Stage 4.
