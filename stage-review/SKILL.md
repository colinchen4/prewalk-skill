---
name: stage-review
description: "Run a multi-stage workflow by progressive disclosure （渐进披露）: load only the stage file for the stage you are in, never all the reference docs upfront. Use for prewalk runs (orient, plan, dispatch, review, approve) or any staged workflow where upfront reading wastes strong-model input tokens."
---

# Stage Review — progressive disclosure

Go through the workflow in stages. Each stage has its own small file under
`stages/`. **Load only the file for the stage you are in.** Never read another
stage's file early, never read the whole protocol, never read `references/`
to do a stage. If a stage's file is missing, stop and say so — do not fall
back to reading everything.

## Level 1 — Host check (do this first)

Before any stage, find out which coding agent you are running in, and read
only that host's adapter. Never read another host's adapter file.

- Kimi Code → `adapters/kimi.md`
- Devin (CLI / Desktop) → `adapters/devin.md`
- Claude Code → `adapters/claude-code.md`
- Codex → `adapters/codex.md`
- DSH → `adapters/dsh.md`
- Antigravity → `adapters/antigravity.md` (Navigator only — cannot be a Builder; unverified — see the file)
- Any other ACP agent → `adapters/README.md` (generic shim only)

Detect the host from the session you are in (the tool running this
conversation). If you cannot tell, ask the user once which agent this is —
do not read all the adapter files to guess. Once the host is fixed, it stays
fixed for the whole run.

Each adapter is a thin pointer: it states the host's validation status and
launch path, and defers launch/resume/permission/setup detail to the
installed prewalk skill's `adapters/<host>.md`. Never invent a host command,
flag, session id, usage figure, or cost.

## Model pairing (confirm before Orient)

Navigator is the strong model, Builder the weak one; never use a
Navigator-class model as Builder. Confirm the pairing once, before Stage 0,
per `references/models.md`: offer the last pairing first, then defaults,
then ask only for what is still missing. Never ask again mid-run. If the
Navigator host is Antigravity, the Builder backend must be `kimi-sub` or
`devin-sub` — Antigravity cannot be a Builder.

## Skill memory (local only, never committed)

This skill's public rules live in `SKILL.md` and its stage/adapter files.
Anything local — install path, host routing as used on this machine, last
pairing, personal prefs, per-host notes — lives in `skill-memory.md` next to
`SKILL.md`. It is gitignored (see `.gitignore`) and must never be committed
or pushed. If it exists, read it when the skill loads; when you learn
something local, update it. Template: `skill-memory-template.md`.

## The stages

0. **Orient** — `stages/00-orient.md`
   Read only the task and the navigation digest. Record what must change and
   why.
1. **Plan** — `stages/01-plan.md`
   Pass the confidence gate, classify, write `plan.json`.
2. **Dispatch** — `stages/02-dispatch.md`
   Launch the Builder on the plan; send deltas, never a new session.
3. **Review** — `stages/03-review.md`
   Read only the returned diff and validation logs. Require a real diff,
   matching session, and passing independent validation.
4. **Approve** — `stages/04-approve.md`
   Conflict check, approve, report the script-printed savings receipt.

## Rules that apply at every stage

- A stage ends only on its own exit line, which names the next stage file or
  a stop. Do not skip ahead.
- A stage that needs a reference doc names one file, never a whole directory.
- Do not trust the Builder's prose summary. Evidence is the diff and the
  validation logs only.
- Do not invent commands, flags, session ids, usage, or costs. An unavailable
  capability stays unavailable.
- Do not claim completion before the diff has been inspected and approved.
- Navigator's first input is the host adapter plus the review summary only.
  Target: same strong-model performance, at least 50% fewer strong-model
  tokens.
