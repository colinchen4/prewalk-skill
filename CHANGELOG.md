# Changelog / 更新日志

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
