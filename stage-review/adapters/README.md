# Generic adapter (any other ACP host)

Use this file when the host has no dedicated adapter in `adapters/` —
including Antigravity until a dedicated, validated adapter exists for it.

## Rule

Keep the host's native launch, resume, permission, and setup behavior in
its own adapter document. Core does not execute an unverified command
template.

## Normalized event shim

Keep native output unchanged and add a thin shim that emits a separate
normalized JSONL turn artifact. Pass that artifact to
`prewalk_runtime.py inspect --host generic`. The full envelope contract
(session / usage / final lines, token families, cost_status, cost_scope) is
in the installed prewalk skill's `adapters/README.md` — read it there, do
not copy or re-derive it here.

## Limits

- Exactly one logical session ID per turn artifact; a resumed turn must
  match `--expected-session`.
- If the harness cannot provide session continuity, final state, or usage,
  report that capability as `unavailable` and stop at that boundary.
- Never fabricate a normalized record, usage figure, or cost to make an
  unsupported host appear compatible. A shim that cannot observe usage
  emits no usage events.
