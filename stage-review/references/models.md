# Model pairing — Navigator / Builder

Read this file only when confirming the pairing, once, before Stage 0.
Never ask about models again mid-run.

## Roles

- **Navigator** is the strong model. It plans, judges, and reviews.
- **Builder** is the weak model. It implements, debugs, and validates.
- Never use a Navigator-class model as Builder.

## Antigravity constraint

Antigravity can only be the Navigator host — it cannot be a Builder.
When the Navigator runs in Antigravity, the Builder backend is `kimi-sub`
or `devin-sub`, never Antigravity. Navigator and Builder may use different
harnesses; the pairing question is about models, not about forcing both
roles onto one host.

## Discover what is available

```sh
python3 <skill-dir>/scripts/prewalk.py models --navigator-host <host>
```

Read-only. The registry lives in the installed prewalk skill's
`scripts/builder_backends/`; see its `references/backends.md`. Do not
hardcode model names — list what the command reports.

The registry holds more than the two persistent backends, but only
`kimi-sub` and `devin-sub` are persistent ACP sessions, live-verified.
`claude-code-sub` and `codex-sub` exist as fixture-tested one-shot
backends (no resumable session); `acp-generic` is explicit-only for
ACP-compatible CLIs; `opencode-api` and `pi-api` are stubs. `prewalk.py
models` reports only implemented, installed, ready backends.

## Confirm the pairing, in this order

1. **Reuse last first.** Load the last pairing with
   `python3 <skill-dir>/scripts/prewalk_prefs.py show --json`
   (`~/.prewalk/last-pairing.json`). Offer
   "reuse last: <navigator model/effort → builder model/effort>" first.
2. **Defaults.** If the user accepts reuse or "use defaults", ask nothing
   further. Navigator uses the current parent-session model and its current
   effective effort; Builder uses an available weak model with effort
   `medium`.
3. **Ask only for what is still missing**, at most these four questions:
   1. Navigator model? Default: the current parent-session model.
   2. Navigator thinking effort? Default: the current parent session's
      effective effort.
   3. Builder model? Default: an available weak model from `prewalk.py models`.
   4. Builder thinking effort? Recommended: `medium` (not `max`) when the
      model supports it; if `prewalk.py models` reports no effort control,
      record `null` and do not claim `medium` was applied.

## Effort guidance

- `medium` for Builder is the default. Do not default Builder to `max`:
  max mostly re-plans work that is already decided and burns tokens.
- Pure pattern expansion may use `low`; repeated failures may raise
  Builder to `high`; escalate back to Navigator instead of `max`.

## Persist and carry

- Persist a confirmed pairing with `prewalk_prefs.py save ...` (models and
  efforts only).
- A selection is not proof it took effect: each effort must be supported by
  its model. If the requested Builder pairing is unavailable through the
  managed surface, pause before dispatch rather than substituting silently.
- Carry the effective values unchanged through execution, return, and
  review.

## Token target

Navigator's first input is the host adapter plus the review summary only —
everything else stays lazy until its stage needs it. Target: same
strong-model performance, at least 50% fewer strong-model tokens.
