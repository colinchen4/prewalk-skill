# Prewalk savings dashboard

The panel Colin asked for: a visible receipt for what Prewalk saves, built
from the numbers Prewalk already records. No model tokens are spent
generating it — the script renders plain HTML from `savings.json` files.

## Files

- `prewalk_dashboard.py` — the generator (stdlib only, Python 3.11+).
- `sample-dashboard.html` — a demo rendered with `--sample`. Clearly labelled
  SAMPLE DATA; its first run reuses the exact numbers from the repo's own
  savings test (`actual $0.0232, baseline $0.0835, saved $0.0603, 72.2%`),
  so the maths can be checked against `tests/test_prewalk_savings.py`.

## Use with real runs

```sh
# one run (needs savings.json in the run dir — run
# `python3 prewalk/scripts/prewalk_builder.py report --run-dir <dir>` first)
python3 prewalk_dashboard.py /tmp/prewalk-run --out dashboard.html

# several runs, or the whole history file
python3 prewalk_dashboard.py run-1 run-2 --history ~/.prewalk/savings-history.jsonl --out dashboard.html
```

## Switching it off

The panel never auto-generates. The script only runs when someone runs it by
hand on a run dir, and the underlying savings report is **off by default** in
the repo (`prewalk_savings.is_enabled`: plan `savings` flag, else
`PREWALK_SAVINGS` env, else the setup default). Opt in per run with
`prewalk_plan.py create --savings`, `PREWALK_SAVINGS=1`, or
`prewalk.py setup --savings`; switch it off with `PREWALK_SAVINGS=0`, plan
`savings: false`, or simply never opting in. The panel is for new users
setting up Navigator/Builder runs who want a direct view — it must never
appear on every run.

Notes:

- Baseline = Navigator cost + Builder tokens repriced at Navigator rates.
  Prices come from `~/.prewalk/prices.json`; it is an estimate, not an invoice.
- The skill-load line (~4,000 input tokens for the 16 KB `SKILL.md`) is shown
  for transparency. It is already inside the recorded Navigator total, so it
  is never deducted twice.
- Token visibility: two cards show the token trade directly — tokens
  offloaded from the strong model (the Builder token total: every Builder
  token is a token the strong model did not have to process, so strong-model
  tokens saved and weak-model tokens consumed are one count, shown with both
  framings) next to strong-model tokens actually used (the Navigator total).
- Runs without prices show tokens only (`unpriced` mode).
- To wire it into the repo: drop the script into `prewalk/scripts/` and call
  it from `prewalk_builder.py report` after `write_report`, or run it by hand
  after each run. Turning the savings receipt on by default is a separate
  one-line change (the report is currently opt-in via `--savings` /
  `PREWALK_SAVINGS=1`).
