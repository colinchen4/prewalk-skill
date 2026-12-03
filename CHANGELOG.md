# Changelog / 更新日志

## [Unreleased]

- Relicensed to MIT and listed for skills.sh (`npx skills add colinchen4/prewalk-skill`).

## [v1.1.0] - 2026-11-28

新增 Devin `swe-2.1` 模型支持、Antigravity 宿主自动识别与通用持久 ACP 施工员后端 / Adds Devin `swe-2.1` Builder support, Antigravity Navigator host auto-detection, and a generic persistent ACP Builder backend.

### 中文摘要

- **Devin `swe-2.1` 施工员模型支持与实测验证**：
  - `devin-sub` 新增 `swe-2.1` 可选模型（支持 `swe-2.1` / `swe-2-1-*` / `SWE-2.1` 归一化与 ACP 选项动态匹配），并在 Devin CLI `3000.15.14` 上完成多轮持久会话、缓存统计、独立测试验收与安全合并真机实测。
- **Antigravity 宿主自动识别与环境隔离**：
  - `prewalk.py models` / `doctor` 新增 `antigravity` 宿主自动检测（优先于嵌套环境变量），并在子进程环境中自动剥离 `ANTIGRAVITY_*` 与 `ACP_*` 宿主变量，避免干扰子代理登录态。
- **通用持久 ACP 后端（`--backend acp`）**：
  - 新增显式启用的通用 ACP 后端（`--backend acp --acp-command "<agent> acp"`、`plan.json["acp_command"]` 或 `PREWALK_ACP_COMMAND`），支持动态 `configOptions` / `modes` / `models` 协商、`session/request_permission` 隔离工作区自动放行及通用 ACP 用量提取。
- **测试覆盖**：
  - 新增 `test_acp_compat.py` 及 `swe-2.1` 用例，全量 `prewalk/tests` 241 项测试与 `codex-deepseek-subagent/tests` 21 项测试全部通过。

### English Highlights

- **Devin `swe-2.1` Builder support (live-verified)**:
  - Added `swe-2.1` to `devin-sub` with `swe-2.1` / `swe-2-1-*` normalization, dynamic ACP option mapping, and end-to-end live verification on Devin CLI `3000.15.14` (persistent multi-turn session, cache accounting, independent validation, and clean approval).
- **Antigravity Navigator host auto-detection & env isolation**:
  - Automatically detects `antigravity` as the Navigator host and strips parent `ANTIGRAVITY_*` and `ACP_*` environment variables when spawning probe and Builder child processes.
- **Generic persistent ACP backend (`--backend acp`)**:
  - Added an explicit-only generic ACP backend (`--acp-command`, `plan.json["acp_command"]`, or `PREWALK_ACP_COMMAND`) with dynamic `configOptions` / `modes` / `models` negotiation, automatic `session/request_permission` handling inside isolated worktrees, and generic ACP usage extraction.
- **Verification**:
  - Added `test_acp_compat.py` and `swe-2.1` coverage; all 241 `prewalk/tests` and 21 `codex-deepseek-subagent/tests` pass.

## [v1.0.0] - 2026-11-27

Prewalk 首个正式发布版本 / First official release of Prewalk.

### 中文摘要

- **领航员 + 施工员双角色协作（Navigator + Builder）**：由强模型负责代码分析、方案规划与最终 Diff 验收，轻量/低成本模型在独立 Git worktree 中持续执行编码与测试，兼顾代码质量与成本控制。
- **双持久 ACP 后端实测验证**：
  - `kimi-sub`：基于 Kimi Code ACP 持久会话与 Desktop OAuth 登录态实测通过。
  - `devin-sub`：基于 Devin CLI ACP 持久会话与 OAuth 登录态实测通过，支持 `swe-2-high` / `swe-2-flash-medium` 模型与思考力度切换，并修正了 Devin `turn_stats` 缓存 Token 统计口径。
- **纯 Git 隔离与按证据验收**：
  - 支持 L0（原始基线）、L1（可选领航员示范改动）、L2（施工员检查点）纯 Git 快照。
  - 独立运行验证命令并保留完整 `builder-review.patch` 与测试日志；合并回原工作区前自动执行冲突检查（`git apply --check`），绝不静默覆盖或丢弃现场。
- **Token 效率与可选省钱报告**：
  - 精简 `SKILL.md` 及持久会话增量指令（delta prompts），新增 `prewalk_explore.py` 确定性索引与按需查询（`query`）。
  - 新增可选的单次运行省钱估算报告（`--savings`，默认关闭以避免额外消耗领航员 Token），支持自定义 `prices.json` 与历史记录。
- **C 端友好文档与正式发布包**：
  - 新增中文为主、面向 C 端用户的 `README.md` 与完整英文版 `README.en.md`。
  - 新增 `prewalk/VERSION`、`prewalk.py --version` 与商业许可声明 `LICENSE`。
  - 全量 233 项 `prewalk` 单元测试与 21 项 `codex-deepseek-subagent` 测试全部通过。

### English Highlights

- **Persistent ACP Builder orchestration**: Verified end-to-end on both `kimi-sub` (Kimi Code ACP + Desktop OAuth) and `devin-sub` (Devin CLI ACP + OAuth, including accurate non-cached `input_tokens` + `cached_input_tokens` accounting).
- **Pure-Git isolation & evidence-only approval**: Isolated worktrees from L0/L1 snapshots, independent validation execution, complete diff retention, and conflict-checked patch application before touching the original worktree.
- **Token efficiency**: Slim `SKILL.md`, delta-only follow-up prompts, deterministic index + on-demand `prewalk_explore.py query`, and `--wait` compact status summaries.
- **Opt-in savings estimation**: Off by default (`--savings` / `PREWALK_SAVINGS=1` / `setup --savings`), per-model pricing via `~/.prewalk/prices.json`, and run history tracking.
- **Release packaging & user-friendly docs**: C-end friendly `README.md` (Chinese-first) and `README.en.md`, `prewalk/VERSION`, `prewalk.py --version`, commercial `LICENSE`, and ready-to-unzip release archives.
