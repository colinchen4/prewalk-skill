# Prewalk

[简体中文](README.md) | **English** | [Changelog](CHANGELOG.md) | [License](LICENSE)

> **Let a strong model plan and review real diffs, while a fast, low-cost persistent model writes the code and runs the tests — saving quota without risking your working tree.**

**Current Release: `v1.1.0`** · [Download Release Package](https://github.com/colinchen4/prewalk-skill/releases/latest)

---

## Prewalk in One Minute

When coding with AI, you usually face an awkward trade-off:

- **Using a frontier model for everything** gives great architecture and accuracy, but burns quota/money quickly on repetitive edits and test writing.
- **Using a cheap model directly** saves quota, but risks wrong direction, messy edits, or confident summaries claiming "all tests pass" when they didn't.

**Prewalk splits the job into two clear roles:**

1. **Navigator (your strong parent-session model)** inspects the codebase, creates the plan, and (when helpful) lands one clean sample edit.
2. **Builder (one persistent lightweight model)** implements the plan and runs checks inside a **separate, isolated Git worktree** — never touching your live files or uncommitted work.
3. **Evidence-Only Review**: Navigator ignores Builder's prose summary and inspects only the **actual Git diff** and **independent validation logs**. Only after everything passes and a conflict check succeeds does Prewalk apply the patch back to your repository.

---

## 3-Minute Quick Start

You **do not** need to memorize CLI commands. Once installed, just talk to your AI coding assistant naturally.

### Step 1: Install the Skill

Recommended: install with the skills CLI:

```sh
npx skills add colinchen4/prewalk-skill
```

Alternatively, download the `v1.1.0` archive from [Releases](https://github.com/colinchen4/prewalk-skill/releases/latest) (`Source code (zip)` or standalone release archive), extract it, and copy the `prewalk/` folder into your AI tool's skills directory:

| Tool | Global Install (all projects) | Project-Only Install |
| --- | --- | --- |
| **Kimi Code** (Recommended) | `~/.agents/skills/prewalk/` | `<project>/.agents/skills/prewalk/` |
| **Devin CLI / Desktop** (Recommended) | macOS / Linux: `~/.config/devin/skills/prewalk/`<br>Windows: `%APPDATA%\devin\skills\prewalk\` | `<project>/.devin/skills/prewalk/` |
| **Claude Code** | `~/.claude/skills/prewalk/` | `<project>/.claude/skills/prewalk/` |
| **Codex** | `~/.codex/skills/prewalk/` | Project skills directory |
| **DSH / Others** | Load via native profile/plugin or shim | See [`prewalk/adapters/README.md`](prewalk/adapters/README.md) |

> **Tip:** Make sure `SKILL.md` ends up at `.../skills/prewalk/SKILL.md` (without an extra nested folder). You can also run `git clone --branch v1.1.0` and copy `prewalk/`.

### Step 2: Check Prerequisites

- **Python 3.11+** and **Git** (on Windows, use `python` or `py` if `python3` is not available).
- Your official CLI is already logged in (e.g., Kimi Desktop OAuth or `devin auth login`).
  - **No API keys required** and **no mandatory setup wizard**.

Optional read-only check to verify your version and available Builder models:

```sh
python3 prewalk/scripts/prewalk.py --version
python3 prewalk/scripts/prewalk.py models
```

### Step 3: Talk to Your AI Assistant

Simply mention **Prewalk** in your prompt:

- > `Use prewalk to extend the validation pattern from user_handler.py to the remaining files in src/handlers/ and run the unit tests.`
- > `Use prewalk to add edge-case unit tests for services/ and make sure pytest passes.`

#### What Happens Next

1. **One quick model check**: Your AI asks once to confirm the Navigator/Builder pairing. Reply **`use defaults`** on your first run, or **`reuse last`** on future runs.
2. **Plan before dispatch**: Navigator investigates and builds a plan (if the task is tiny or judgment-heavy, Navigator finishes it directly without spinning up a Builder).
3. **Isolated execution**: Builder implements and validates inside an isolated Git worktree while your live working tree stays untouched.
4. **Diff review & merge**: Navigator checks the real patch and test results, then applies the changes cleanly to your repo.

---

## Core Guarantees

- **No Builder before a plan.** Navigator finishes classification and planning before any Builder process starts.
- **One persistent Builder, isolated in Git.** Exploration, coding, and corrections share one persistent session on a separate Git worktree. Your uncommitted changes stay safe.
- **No approval from prose.** Builder summaries and self-claims are never acceptance evidence. Only actual diffs and independent validation results count.
- **Conflict-checked merge, never silent loss.** Patches apply only after explicit Navigator approval and `git apply --check`. Failed worktrees are preserved for inspection or takeover.
- **No secrets stored or forwarded.** Track A backends reuse your native OAuth login and strip foreign API keys from Builder child environments.
- **Quota-safe defaults.** Navigator-class models are blocked as Builders, and Builder effort defaults to `medium` (or `low` on Kimi) rather than `max` so it doesn't waste tokens re-planning.

---

## Supported Tools & Models

| Backend | Mode | Default & Alternate Models | Effort | Validation Status |
| --- | --- | --- | --- | --- |
| `kimi-sub` | Persistent ACP | `kimi-code/kimi-for-coding`, `kimi-code/k3-256k` | `low`, `high`, `max` (default `low`) | **Live-verified** (ACP + Desktop OAuth) |
| `devin-sub` | Persistent ACP | `swe-2-high`, `swe-2.1`, `swe-2-flash-medium` | `medium`, `high`, `max` (default `medium`) | **Live-verified** (ACP + Devin OAuth, incl. `swe-2.1` & Antigravity host) |
| `acp` | Persistent ACP (explicit only) | Determined by target ACP agent (`--acp-command`) | Negotiated dynamically | Fixture-tested generic ACP client |
| `claude-code-sub` | Legacy one-shot | `sonnet`, `haiku` | `low` through `max` (default `medium`) | Fixture-tested (not live-run) |
| `codex-sub` | Legacy one-shot | `gpt-6-luna`, `gpt-6.1-terra` | `low` through `max` (default `high`) | Fixture-tested (effort key & Luna availability unverified) |
| `codex-deepseek` | Legacy, explicit only | `deepseek-flash` | `low`, `medium`, `high` | Optional host-specific manager |
| `opencode-api`, `pi-api` | Stub | DeepSeek | — | Registry entries only; launch not implemented |

**Blocked as Builder:** Claude `best`, `fable`, `opus*`, `opusplan`, `default`; Codex Sol/Astra; Kimi `kimi-for-coding-highspeed`; Devin `neon`, `argon`, `carbon`, `hydrogen`, `opus`, `fable`, `sol`, `astra`, `fusion`, `adaptive`, `lightning`, `pro`, `ultra`.

---

## Delegation Modes (Chosen Automatically)

- **`brief_only`**: Mechanical, well-tested work — Navigator plans without editing code, and Builder implements everything.
- **`sample_guided`**: Multi-file pattern change — Navigator lands one coherent sample edit (`L1`), and Builder extends the pattern across the rest of the scope.
- **`navigator_only`**: Small or judgment-heavy task — Navigator completes it directly with no Builder overhead.

---

## FAQ

<details>
<summary><strong>Will Prewalk overwrite my uncommitted changes?</strong></summary>

No. Prewalk captures your current working tree (including dirty edits) as a pure-Git `L0` snapshot and runs the Builder in a separate worktree. Your `HEAD`, index, and original files stay untouched until Navigator approves and `git apply --check` passes.

</details>

<details>
<summary><strong>How do I see how much money/tokens Prewalk saved? (Opt-in)</strong></summary>

Savings reporting is **off by default** because displaying it adds a small Navigator token cost (extra stdout fields, an optional `record-usage` call on non-Kimi hosts, and reply output). Enable it anytime via:

- Per run: `prewalk_plan.py create --savings` or `PREWALK_SAVINGS=1`
- Persistently: `python3 prewalk/scripts/prewalk.py setup --savings`
- After a run (zero chat overhead): `python3 prewalk/scripts/prewalk_builder.py report --run-dir <run-dir>`

Provide your model rates in `~/.prewalk/prices.json` (run `python3 prewalk/scripts/prewalk_savings.py prices-template` for a starter file). Estimates explicitly state their assumptions and are not provider invoices.

</details>

<details>
<summary><strong>How do I stop a stuck or unwanted run?</strong></summary>

Prewalk uses an activity-based idle timeout (`PREWALK_BUILDER_IDLE_TIMEOUT`, default 1800 s) that resets on streamed output. You can also stop any run manually while preserving its worktree:

```sh
python3 prewalk/scripts/prewalk_builder.py cancel --run-dir <run-dir> --wait
```

</details>

---

## Advanced: Architecture & Developer CLI Reference

<details>
<summary><strong>Architecture & Persistent Builder State Machine</strong></summary>

```mermaid
flowchart TD
    subgraph N["Navigator — strong model"]
        A["Orient: Git, ripgrep, deterministic index"] --> B{"Classify"}
        B -->|"brief_only"| C["Plan only; no Navigator edit"]
        B -->|"sample_guided"| D["L0 + Navigator sample L1"]
        B -->|"navigator_only"| E["Navigator implements directly; no Builder"]
        C --> F["Complete plan and validation commands"]
        D --> F
    end

    F --> G["Launch one persistent Builder"]
    G --> H["Optional scoped exploration; no edits"]
    H --> I["AWAITING_NAVIGATOR"]
    I --> J["Execute in isolated Git worktree"]
    J --> K["Independent validation and full diff"]
    K --> L{"Navigator reviews evidence"}
    L -->|"correction"| I
    L -->|"route at compaction"| I
    L -->|"approve"| M["Conflict check; apply base..final patch"]
    L -->|"discard / take over"| N2["Preserve or explicitly discard worktree"]
    E --> O["Done"]
    M --> O
    N2 --> O
```

```mermaid
stateDiagram-v2
    [*] --> PLANNED
    PLANNED --> AWAITING_NAVIGATOR: launch (explore off)
    PLANNED --> EXPLORING: launch (plan.explore)
    EXPLORING --> AWAITING_NAVIGATOR: exploration reply captured
    AWAITING_NAVIGATOR --> EXECUTING: execute delta
    AWAITING_NAVIGATOR --> AWAITING_NAVIGATOR: route at compaction
    EXECUTING --> VALIDATING
    EXECUTING --> FAILED: process error
    EXECUTING --> CANCELLED: cancel
    VALIDATING --> READY_FOR_REVIEW: all checks pass
    VALIDATING --> VALIDATION_FAILED: command failed
    VALIDATION_FAILED --> EXECUTING: correction delta
    READY_FOR_REVIEW --> EXECUTING: correction delta
    READY_FOR_REVIEW --> [*]: approve or discard
    VALIDATION_FAILED --> [*]: discard or take over
    FAILED --> [*]: preserve or discard
    CANCELLED --> [*]
```

</details>

<details>
<summary><strong>Manual CLI Walkthrough</strong></summary>

Use a run directory **outside** the source worktree (e.g., `/tmp/prewalk-run` for `/path/to/repo`).

#### 1. Model discovery (read-only)

```sh
python3 prewalk/scripts/prewalk.py models --navigator-host devin
```

#### 2. Optional deterministic exploration index & query

```sh
python3 prewalk/scripts/prewalk_explore.py \
  --cwd /path/to/repo \
  --run-dir /tmp/prewalk-run \
  --scope src/ \
  --entry RelevantSymbol

python3 prewalk/scripts/prewalk_explore.py query \
  --run-dir /tmp/prewalk-run --symbol RelevantSymbol
```

#### 3. Create the plan

```sh
python3 prewalk/scripts/prewalk_plan.py create \
  --run-dir /tmp/prewalk-run \
  --handoff-id demo \
  --mode brief_only \
  --goal "Extend the existing handler pattern to the remaining handlers" \
  --success "All handlers follow the same pattern and tests pass" \
  --scope "src/handlers/" \
  --cwd /path/to/repo \
  --validation "python3 -m unittest discover -s tests" \
  --model kimi-code/kimi-for-coding \
  --effort low
```

For `sample_guided`, capture `L0` and `L1` snapshots before launch:

```sh
python3 prewalk/scripts/prewalk_layers.py snapshot \
  --run-dir /tmp/prewalk-run --handoff-id demo \
  --cwd /path/to/repo --layer L0 --message "inherited baseline"

# After Navigator makes one coherent sample edit:
python3 prewalk/scripts/prewalk_layers.py snapshot \
  --run-dir /tmp/prewalk-run --handoff-id demo \
  --cwd /path/to/repo --layer L1 --message "Navigator sample edit"
```

#### 4. Launch, execute, review, and approve

```sh
python3 prewalk/scripts/prewalk_builder.py launch \
  --run-dir /tmp/prewalk-run \
  --plan /tmp/prewalk-run/plan.json \
  --backend kimi-sub

python3 prewalk/scripts/prewalk_builder.py execute \
  --run-dir /tmp/prewalk-run \
  --text "Implement the approved plan within the declared scope" --wait

python3 prewalk/scripts/prewalk_builder.py review --run-dir /tmp/prewalk-run
python3 prewalk/scripts/prewalk_builder.py approve --run-dir /tmp/prewalk-run --wait
```

Compaction-time model/effort routing on the same live ACP session & PID:

```sh
python3 prewalk/scripts/prewalk_builder.py route \
  --run-dir /tmp/prewalk-run \
  --model kimi-code/k3-256k \
  --effort high \
  --reason "Mechanical work with a larger remaining scope" \
  --compaction-id compact-1
```

Optional `~/.prewalk/prices.json` format (USD per 1M tokens) and manual Navigator usage recording:

```json
{
  "kimi-code/k3.1-pro": {"input": 10, "cache_read": 1, "cache_write": 2, "output": 30},
  "cheap/model": {"input": 1, "cache_read": 0.1, "cache_write": 0.2, "output": 3},
  "aliases": {"alias/name": "cheap/model"}
}
```

```sh
python3 prewalk/scripts/prewalk_builder.py record-usage \
  --run-dir /tmp/prewalk-run --input 12000 --output 800 --model nav/model
```

</details>

<details>
<summary><strong>Run Directory Artifacts & Repository Layout</strong></summary>

| Artifact | Purpose |
| --- | --- |
| `plan.json` | Validated mode, goal, scope, acceptance, model/effort, and validation commands |
| `exploration-index.json` / `nav-digest.json` | Optional deterministic index & small classification digest |
| `first-edit.patch` | Complete `L0..L1` patch when `L1` exists |
| `layers.json` | `L0`, optional `L1`, `L2` checkpoints and snapshot errors |
| `state.json` | Phase, PID/session, worktree, model/integrity evidence, counts, and errors |
| `commands.jsonl` | Append-only execute/route/approve/discard commands |
| `builder-events.jsonl`, `builder.err` | Native ACP events and stderr |
| `turn-NNN-reply.md` | Captured Builder reply text per turn |
| `builder-review.patch`, `builder-review.json` | Actual `base..final` diff, content hash, changed paths, and validation summary |
| `validation/` | Independent command records, stdout, and stderr |
| `usage.json` / `builder-usage.json` | Builder & Navigator usage records (missing data is `unavailable` / `not_collected`, never zero) |
| `savings.json`, `savings.md` | Optional per-run savings estimate (`savings-history.jsonl` in `~/.prewalk/`) |
| `routes.jsonl`, `continuation-<id>.json` | Launch & compaction-routing evidence (never a full transcript) |
| `progress.jsonl` | Bounded machine events read by sequence |

```text
prewalk/
  VERSION                          # Release version (1.1.0)
  SKILL.md                         # Lean agent orchestration instructions
  adapters/                        # Host-specific launch/resume/usage contracts
  references/                      # Full persistent protocol, backend registry, legacy docs
  scripts/                         # Python stdlib CLI, supervisor, layers, savings
  tests/                           # Offline unit & end-to-end test suite (241 tests)
codex-deepseek-subagent/           # Optional host-specific Codex manager (21 tests)
README.md                          # Chinese-first user guide
README.en.md                       # English documentation (this file)
CHANGELOG.md                       # Release changelog
LICENSE                            # Commercial license notice
```

</details>

<details>
<summary><strong>Validation & Protocol References</strong></summary>

Run the full test suites:

```sh
python3 -m unittest discover -s prewalk/tests
python3 -m unittest discover -s codex-deepseek-subagent/tests
```

Current `v1.1.0` verification evidence:

- **`prewalk/tests`**: **241 tests pass** (one POSIX-only process-group test skipped on Windows).
- **`codex-deepseek-subagent/tests`**: **21 tests pass**.
- **Live ACP verification**: Verified end-to-end on both Kimi ACP (`kimi-sub`) and Devin ACP (`devin-sub`, including `swe-2.1` and Antigravity Navigator host).

Protocol references:

- [Persistent Builder design](prewalk/references/builder-fusion.md)
- [Backend registry and validation status](prewalk/references/backends.md)
- [Legacy one-shot protocol](prewalk/references/legacy-oneshot.md)
- [Legacy async mode](prewalk/references/async-mode.md)
- [Session continuity](prewalk/references/session-continuity.md)
- [Adapter contract and generic shim](prewalk/adapters/README.md)

</details>

---

## License

Prewalk is open source under the **MIT License**. See [`LICENSE`](LICENSE) for details.
