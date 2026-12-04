# Adapter — Kimi Code

- Host id: `kimi`
- Validation status: live-validated in prior local Kimi Code runs.
- Persistent path: `kimi-sub` ACP over stdio. Dispatch with
  `prewalk_builder.py launch --backend kimi-sub` (see Stage 2).
- Launch, resume, permission, setup, and artifact detail: the installed
  prewalk skill's `adapters/kimi.md`. Do not invent commands or flags.
- Builder runs on a weak model; never a Navigator-class model as Builder.
