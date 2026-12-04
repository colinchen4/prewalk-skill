# Adapter — Antigravity

- Host id: `antigravity`
- Role: **Navigator only.** Antigravity can host the Navigator (the parent
  agent session). It cannot be used as a Builder: there is no Builder driver
  for it, persistent or one-shot, and no shim makes it one.
- Validation status: **UNVERIFIED as a Navigator host.** There is no
  built-in prewalk adapter for Antigravity; this file exists so the router
  has somewhere to send Antigravity runs — it does not certify support.
- Builder pairing: when the Navigator runs in Antigravity, the Builder must
  be dispatched on another host — `kimi-sub` or `devin-sub` (see Stage 2).
  Navigator and Builder may use different harnesses; the shared contract is
  the handoff package, not one vendor.
- Never fabricate a Builder path, usage figure, or cost for Antigravity.
  An unverified capability stays unverified until a run proves it — record
  the outcome in `skill-memory.md` when one does.
