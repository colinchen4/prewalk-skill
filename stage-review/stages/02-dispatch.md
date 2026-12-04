# Stage 2 — Dispatch

You are in dispatch. The plan is written. Launch one persistent Builder on
it and drive it with deltas.

## Do

- Builder backend is independent of the Navigator host: an Antigravity
  Navigator still dispatches its Builder on `kimi-sub` or `devin-sub`.
- Persistent Builder sessions exist only on `kimi-sub` and `devin-sub`
  (live-verified ACP). The registry has more backends, but they are not the
  persistent path: `claude-code-sub` and `codex-sub` are fixture-tested
  one-shot backends (no resumable session); `acp-generic` is explicit-only
  for ACP-compatible CLIs; `opencode-api` and `pi-api` are stubs. Never
  claim session continuity for one of those.
- Allocate the run directory outside the source worktree. Launch with
  `prewalk_builder.py launch --run-dir "<run-dir>" --plan "<run-dir>/plan.json"
  --backend <kimi-sub|devin-sub>`.
- With `explore` off (the default), launch goes straight to
  `AWAITING_NAVIGATOR`; the first `execute` prompt carries the full plan and
  later prompts are deltas only.
- Inspect with `status`: status, `idle`, `execution_count`, validation
  records, `has_diff`, `changed_files` (count), `changed_paths` (first 10).
  Do not read the Builder's prose summary or treat it as evidence.
- For corrections, send another short `execute --wait` delta to the same live
  Builder. A supplement, escalation decision, or rework continues the same
  live session — never a new session. Do not self-redispatch after an
  escalation return; the Navigator decides first.

## Exit

- When the run reaches `READY_FOR_REVIEW`, load `stages/03-review.md`.
