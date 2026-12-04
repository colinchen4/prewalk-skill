# Prewalk Builder progress viewer

A local HTML page that answers "is the Builder stuck, or just thinking?"
Same pattern as the savings dashboard: a stdlib-only Python script reads
files the supervisor already writes and renders a self-contained page.
No model tokens are spent, and the script never writes into the run
directory.

## Files

- `prewalk_progress.py` — the viewer (stdlib only, Python 3.11+).
- `sample-run/` — a synthetic mid-run directory (state working, phase
  EXECUTE, 3 executions, 5 turns, one passed validation, no review yet).
- `sample-progress.html` — the demo page rendered from it with `--sample`.

## What the page shows

- Status badge: **WORKING** / **IDLE — waiting for Navigator** /
  **TERMINAL**, plus phase, backend / model / effort, and the idle rule
  (waiting or terminal, and handled commands ≥ queued commands).
- Last state update (`state.json` `updated_at`) with its age.
- Execution count, turn count, cold starts, handled vs queued command seq.
- Model status / warning, route recommendation, error, Builder note.
- Review (from `builder-review.json`): changed files, first 10 paths,
  diff / validation flags — or "Review not yet".
- Validation records with exit codes and durations.
- Last 20 events from `progress.jsonl`.
- A savings line if `savings.json` exists (detail lives in the savings
  dashboard).

Missing files show as "not yet", never as zeros that imply data.

## How to run it during a real run

```sh
# one-shot: render once
python3 prewalk_progress.py /tmp/prewalk-run --out progress.html

# live: regenerate every 5 s until the run reaches a terminal status.
# Open progress.html in a browser — it auto-reloads while watching.
python3 prewalk_progress.py /tmp/prewalk-run --watch --out progress.html

# slower refresh, and a longer stuck threshold
python3 prewalk_progress.py /tmp/prewalk-run --watch 10 --stuck-after-minutes 20

# demo (no real run needed)
python3 prewalk_progress.py --sample
```

`--out` defaults to `progress.html` next to the script
(`sample-progress.html` for `--sample`).

## What "possibly stuck" means — and what it cannot prove

Two signals, both labelled as warnings, never as fact:

1. **Possibly stuck** — the run is not terminal, not idle, and
   `state.json` has not been updated for longer than
   `--stuck-after-minutes` (default 10). The supervisor has no heartbeat,
   so this signal is only "no state update while still working".
2. **Supervisor not running** — `supervisor_pid` from `state.json`
   does not exist (checked with `os.kill(pid, 0)`), while the run is not
   terminal. A dead supervisor with a non-terminal status means the run
   may have died without recording it.

Limits, honestly:

- A long model call looks exactly the same as a wedged Builder: no state
  update, process alive, nothing in the event tail. The banner says
  "possibly stuck" for this reason — check the event tail and the Builder
  session before killing anything.
- If the supervisor itself is wedged but alive, the pid check passes and
  only the age signal fires.
- `updated_at` is only as fresh as the supervisor's last state write; a
  run that updates state rarely will trip the banner even when healthy.
  Raise `--stuck-after-minutes` for long-running Builders.
- The sample run's `updated_at` is shifted to 12 minutes ago at render
  time (in memory only; the file is untouched) so the demo always shows
  the banner.
