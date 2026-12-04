# Stage 4 — Approve

You are in approval. Read nothing new. Run the conflict check, then approve.

## Savings panel gate (off by default)

The savings receipt and panel are **off by default** and stay off unless
this run opted in — `prewalk_plan.py create --savings`,
`PREWALK_SAVINGS=1`, `prewalk.py setup --savings`, or an explicit
`prewalk_builder.py report --run-dir <run-dir>`. The switch-off is
`PREWALK_SAVINGS=0` (or plan `savings: false`, or simply never opting in).
If the run did not opt in, report nothing about savings and never generate
the panel. The panel exists for new users setting up Navigator/Builder runs
who want a direct view — it must never appear on every run.

## Do

1. Run `git apply --check` on the reviewed patch. On conflict or failure,
   stop and preserve the worktree — never apply by force.
2. Approve with the supervisor, which prints the savings receipt itself:

```sh
python "<installed-prewalk>/scripts/prewalk_builder.py" approve --run-dir "<run-dir>" --wait
```

3. Report the receipt exactly as the script printed it (savings %, $ saved
   of $ baseline), then add the token lines from `savings.json` — read them,
   never compose them. The script's one-line receipt prints only % and $, so
   the token counts come from the report file:
   - Strong model tokens saved: the Builder token total (input + cache_read
     + cache_write + output) — that is the work the strong model did not
     have to do. Baseline = Navigator tokens + Builder tokens repriced at
     Navigator rates, so every Builder token is a token saved from the
     strong model.
   - Weak model tokens consumed: the same Builder token total. One token
     offloaded is one token the weak model consumed — report it as one
     offloaded count with both framings, not two different numbers.
   - Strong model tokens actually used: the Navigator token total, so the
     user sees strong-model use next to what was offloaded.

## Exit

- Approval applied: stop, report "approved and applied" plus the receipt.
- Conflict check failed: stop, report the conflict and keep the worktree for
  inspection.
