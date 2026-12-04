# Adapter — Devin

- Host id: `devin`
- Validation status: persistent `devin-sub` ACP path (SWE-2 / SWE-2 Flash)
  fixture-tested and live-verified.
- Persistent path: `devin-sub` ACP over stdio. Dispatch with
  `prewalk_builder.py launch --backend devin-sub` (see Stage 2).
- Launch, resume, permission, setup, and artifact detail: the installed
  prewalk skill's `adapters/devin.md`. Do not invent commands or flags.
- Devin's own UI (Fusion) can pick Navigator / Builder / thinking level
  directly — the skill's question flow in `references/models.md` is the
  fallback when the UI is not used.
- Builder runs on a weak model; never a Navigator-class model as Builder.
