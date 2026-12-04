# Stage 1 — Plan

You are in plan. Read nothing new except the orient output. Do not dispatch
a Builder yet.

## Do

- Pass the confidence gate first. Do not edit until all are known: the
  behavior or invariant that must change; the responsible symbol,
  configuration, or boundary; why the intended edit addresses the cause; a
  focused validation command; and compatibility risks. If blocked, return
  the missing evidence or authority and stop — do not dispatch.
- Create a TODO list with 3–8 items, exactly one in progress, validation on
  every implementation item, and the smallest coherent first slice.
- Classify the work: `brief_only` (mechanical, verifiable; no Navigator
  edit), `sample_guided` (one Navigator L1 sample), or `navigator_only`
  (judgment dominates; finish directly).
- Write `plan.json` with `prewalk_plan.py create`. Pass `--explore` only
  when the Builder should run a scoped exploration turn first.

## Exit

- Load `stages/02-dispatch.md`.
