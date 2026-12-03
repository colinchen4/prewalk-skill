# Prewalk

**简体中文** | [English](README.en.md) | [更新日志 (Changelog)](CHANGELOG.md) | [开源协议 (License)](LICENSE)

> **让强模型负责思考和验收，让快/省模型负责写代码和跑测试——更省额度，也不怕改坏你的项目。**
>
> *Prewalk pairs a strong **Navigator** (plans & reviews real diffs) with a lightweight persistent **Builder** (codes & tests in an isolated Git worktree) — cutting token/quota burn without sacrificing quality.*

**当前正式版本：`v1.1.0`** · [下载发布包 (Releases)](https://github.com/colinchen4/prewalk-skill/releases/latest)

---

## 一句话看懂 Prewalk

平时用 AI 写代码，经常遇到两个纠结：

- **全程用最强模型**：理解准、方案好，但大批量改代码、补测试非常烧额度 / 烧钱；
- **直接换便宜模型**：省钱是省钱，但容易理解跑偏、改乱文件，甚至嘴上汇报“已修复”其实测试根本没过。

**Prewalk 把这两种能力拆开配合：**

1. **领航员（Navigator，你当前对话里的强模型）**：先读代码、理清思路、定好修改方案；必要时先亲手改好 1 个“样板文件”。
2. **施工员（Builder，后台轻量/低成本模型）**：在一个**完全独立隔离的 Git 工作区**里，照着方案一口气把代码写完并跑完测试，**绝不碰你当前正在改的文件**。
3. **眼见为实的验收（Navigator Review）**：领航员**不听施工员口头汇报**，只检查真实的代码 Diff 和独立跑出来的测试日志；确认全部通过、且无合并冲突后，才把改动应用回你的项目。

---

## 3 分钟快速上手（普通用户推荐）

你**不需要记任何复杂命令**。装好 Skill 后，像平时一样用自然语言跟 AI 说话就行。

### 第 1 步：安装 Skill

推荐使用 skills CLI 一键安装：

```sh
npx skills add colinchen4/prewalk-skill
```

也可以从 [Releases 页面](https://github.com/colinchen4/prewalk-skill/releases/latest) 下载 `v1.1.0` 压缩包（`Source code (zip)` 或独立发布包），解压后将其中的 `prewalk/` 文件夹放到你正在用的 AI 编程工具对应的目录里：

| 你使用的工具 | 全局安装目录（所有项目可用） | 仅当前项目可用 |
| --- | --- | --- |
| **Kimi Code**（推荐） | `~/.agents/skills/prewalk/` | `<项目目录>/.agents/skills/prewalk/` |
| **Devin CLI / Desktop**（推荐） | macOS / Linux: `~/.config/devin/skills/prewalk/`<br>Windows: `%APPDATA%\devin\skills\prewalk\` | `<项目目录>/.devin/skills/prewalk/` |
| **Claude Code** | `~/.claude/skills/prewalk/` | `<项目目录>/.claude/skills/prewalk/` |
| **Codex** | `~/.codex/skills/prewalk/` | 项目对应的 skills 目录 |

> **小提示：** 放进去后，请确认 `SKILL.md` 的路径形如 `.../skills/prewalk/SKILL.md`（不要多套一层目录）。也可以直接用 `git clone --branch v1.1.0` 拉取后复制 `prewalk/` 文件夹。

### 第 2 步：确认基础环境

- 已安装 **Python 3.11+** 和 **Git**（Windows 如果没有 `python3` 命令，用 `python` 或 `py` 即可）。
- 你的 AI 编程工具已完成正常登录（例如 Kimi Desktop 登录，或执行过 `devin auth login`）。
  - **无需配置任何 API Key**，也无需繁琐的初始化向导。

如果想先确认本机安装版本和可用的施工员模型，可以选跑这两条只读命令（不会修改任何配置）：

```sh
python3 prewalk/scripts/prewalk.py --version
python3 prewalk/scripts/prewalk.py models
```

### 第 3 步：直接用自然语言跟 AI 对话

打开你的 AI 编程工具，直接在聊天框里带上 **Prewalk** 即可，比如：

- **批量改造场景**
  > “用 Prewalk 帮我把 `src/handlers/` 下剩下的接口都按 `user_handler.py` 的写法补上参数校验，并跑通全部单元测试。”
- **补测试 / 写样板代码场景**
  > “用 Prewalk 给 `services/` 里的核心函数补全边界条件单元测试，确保测试全部通过。”
- **英文提示同样支持**
  > `Use prewalk to migrate the remaining endpoints in src/api/ to the new error handler and verify with pytest.`

#### 对话时会发生什么？

1. **确认一次模型搭配**：AI 会先向你确认“领航员”和“施工员”用的模型。首次直接回复 **“用默认”**（`use defaults`），之后直接回复 **“复用上次”**（`reuse last`）即可，全程不会反复打扰你。
2. **领航员分析与规划**：强模型先查看代码并制定方案（如果任务很小或全靠架构判断，领航员会自动选择自己直接做完，不会多此一举）。
3. **施工员后台隔离施工**：轻量模型在独立临时工作区写代码并跑测试；你的原项目目录和未提交改动完全安全。
4. **验收并合并**：领航员核对真实 Diff 和测试结果，确认无误后自动应用到你的工作区并向你汇报结果。

---

## 为什么大家放心用 Prewalk？（6 大核心保障）

- **先想清楚再派工**：领航员没完成排查和规划之前，绝不会启动任何施工员进程。
- **独立工作区，不弄脏现场**：施工员在独立的 Git worktree 里干活；你原目录里没提交的草稿（dirty changes）会被完整保留，绝不会被覆盖。
- **不听口头汇报，只看真实证据**：施工员说“改好了、测试过了”不算数，领航员只认真实代码 Diff 和监控脚本独立跑出来的测试退出码与日志。
- **先测冲突再合并**：验收通过后，会先做 `git apply --check` 冲突检测再应用补丁；万一失败或冲突，失败现场完整保留，绝不静默丢弃。
- **零密钥接触**：复用你本机官方 CLI 的 OAuth 登录态，Prewalk 不读取、不保存、不转发任何 API Key 或登录 Token。
- **自动防踩坑省额度**：默认不把施工员开到 `max` 思考力度（`max` 容易过度重复规划、白烧额度），并自动禁止高价旗舰模型被误选为施工员。

---

## 支持的工具与模型一览

| 工具 / 后端 | 运行方式 | 默认 / 可选施工员模型 | 思考力度（默认） | 当前验证状态 |
| --- | --- | --- | --- | --- |
| **Kimi Code (`kimi-sub`)** | 持久 ACP 会话 | `kimi-code/kimi-for-coding`、`kimi-code/k3-256k` | `low` / `high` / `max`（默认 `low`） | **已实测通过**（ACP + Desktop OAuth） |
| **Devin (`devin-sub`)** | 持久 ACP 会话 | `swe-2-high`、`swe-2.1`、`swe-2-flash-medium` | `medium` / `high` / `max`（默认 `medium`） | **已实测通过**（ACP + Devin OAuth，含 `swe-2.1` 与 Antigravity 宿主） |
| **通用 ACP (`acp`)** | 持久 ACP 会话（显式指定） | 视目标 ACP Agent 而定（`--acp-command`） | 自动协商 | 测试夹具验证（支持任意标准 ACP CLI） |
| **Claude Code (`claude-code-sub`)** | 兼容单次模式 | `sonnet`、`haiku` | `low` ~ `max`（默认 `medium`） | 测试夹具验证（未做在线端到端实测） |
| **Codex (`codex-sub`)** | 兼容单次模式 | `gpt-6-luna`、`gpt-6.1-terra` | `low` ~ `max`（默认 `high`） | 测试夹具验证（参数与模型可用性未全局实测） |
| **Codex + DeepSeek (`codex-deepseek`)** | 兼容显式模式 | `deepseek-flash` | `low` / `medium` / `high` | 可选，需配合 `codex-deepseek-subagent` |
| **DSH / 其他工具** | 适配器接入 | 视具体工具而定 | — | 见 [`prewalk/adapters/README.md`](prewalk/adapters/README.md) |

> **关于思考力度与模型保护：**
> - 领航员默认沿用你**当前聊天窗口的模型和思考力度**。
> - 施工员推荐轻量模型配 `medium`（Kimi 默认 `low`），简单批量改造用 `low`，遇到连续报错才按需升到 `high`；涉及需求或架构决策时直接退回给领航员，而不是硬开 `max`。
> - 所有高价/旗舰模型（如 Claude `opus*`/`best`、Codex Sol/Astra、Kimi `kimi-for-coding-highspeed`、Devin `neon`/`argon`/`opus`/`fusion`/`pro`/`ultra` 等）默认被禁止作为施工员，防止误烧额度。

---

## 三种协作模式（AI 自动选择，无需手填）

你不需要背这些模式名，领航员看完代码后会自动帮你挑最合适的一种：

| 模式 | 适合什么任务 | 谁来写代码 |
| --- | --- | --- |
| **纯方案派工 (`brief_only`)** | 需求清楚、改动偏机械重复、有测试兜底（如批量补单测、按规范改文案/日志） | 领航员只写方案，施工员全部实现 |
| **打样带飞 (`sample_guided`)** | 有一定设计技巧的批量改造（如统一重构 15 个接口） | 领航员先亲手改好 1 个样板（L1），施工员照着样板改完剩下的 |
| **领航员直做 (`navigator_only`)** | 改动很小，或几乎每一步都需要架构/业务判断 | 领航员自己直接做完，不启动施工员 |

---

## 常见问题（FAQ）

<details>
<summary><strong>1. 我当前工作区还有没提交的改动，用 Prewalk 会不会搞丢？</strong></summary>

不会。启动时 Prewalk 会先用纯 Git 记录你的当前状态作为基线快照（L0），施工员在完全独立的 Git worktree 里干活，不会修改你原目录的 `HEAD`、暂存区或工作区文件。只有在领航员验收通过且冲突检测无误后，才会把本次改动补丁应用回来。

</details>

<details>
<summary><strong>2. 需要单独买 API Key 吗？安全吗？</strong></summary>

不需要。推荐路径（Kimi Code / Devin）直接复用你本机官方客户端已登录的订阅/账号 OAuth 状态。施工员子进程启动时还会自动清理环境变量中多余的第三方 API Key 与模型覆盖变量，配置文件（`~/.prewalk/config.json`）也只保存模型名与偏好，绝不存任何密钥。

</details>

<details>
<summary><strong>3. 怎么看这次任务帮我省了多少钱？（可选省钱报告）</strong></summary>

省钱估算报告**默认关闭**——因为开启后会在对话结束时多返回一点汇总字段，稍微多消耗一点点领航员 Token。如果你想看省钱估算，可以任选以下方式开启：

- 单次开启：在规划时加 `--savings`，或运行前设置环境变量 `PREWALK_SAVINGS=1`；
- 长期开启：`python3 prewalk/scripts/prewalk.py setup --savings`；
- 跑完再看（不耗对话 Token）：`python3 prewalk/scripts/prewalk_builder.py report --run-dir <运行目录>`。

定价表由你自己维护在 `~/.prewalk/prices.json`（运行 `python3 prewalk/scripts/prewalk_savings.py prices-template` 可打印模板）。报告仅作为估算参考，并非账单，且会明确标出计算假设。

</details>

<details>
<summary><strong>4. 如果施工员卡住了，或者我想中途取消怎么办？</strong></summary>

Prewalk 内置了基于输出活跃度的空闲超时（默认 1800 秒，有流式输出会自动续期），也可以随时运行：

```sh
python3 prewalk/scripts/prewalk_builder.py cancel --run-dir <运行目录> --wait
```

取消后状态会标记为 `cancelled`，但施工员已经写了一半的代码和独立 worktree 仍会保留，方便你排查或手动接管。

</details>

<details>
<summary><strong>5. Windows 下提示找不到 <code>python3</code> 怎么办？</strong></summary>

把命令里的 `python3` 换成 `python` 或 `py` 即可。Prewalk 已针对 Windows 做了进程组控制、环境变量大小写清理和文件锁重试兼容。

</details>

---

## 进阶：架构与开发者命令行参考

普通 C 端用户看到这里就已经够用了；如果你是开发者，想了解内部协议或手动调用脚本编排，可以展开下方详细说明。

<details>
<summary><strong>📐 架构流程图与持久施工员状态机</strong></summary>

### 整体工作流

```mermaid
flowchart TD
    subgraph N["领航员 Navigator（强模型）"]
        A["排查代码：Git / ripgrep / 确定性索引"] --> B{"任务分类"}
        B -->|"brief_only（纯方案）"| C["仅定方案，不动代码"]
        B -->|"sample_guided（打样）"| D["记录 L0 + 写 1 个样板 L1"]
        B -->|"navigator_only（直做）"| E["领航员直接完成，不启动施工员"]
        C --> F["生成完整计划与独立验证命令"]
        D --> F
    end

    F --> G["启动单一持久施工员（ACP 会话）"]
    G --> H["可选：只读范围核查（不改文件）"]
    H --> I["AWAITING_NAVIGATOR（等待指令）"]
    I --> J["在独立 Git worktree 中编码"]
    J --> K["独立执行验证命令 + 生成完整 Diff"]
    K --> L{"领航员按证据验收"}
    L -->|"需要返工修正"| I
    L -->|"压缩点切换模型/力度"| I
    L -->|"验收通过"| M["冲突检查 + 应用 base..final 补丁"]
    L -->|"放弃 / 接管"| N2["保留现场或显式清理 worktree"]
    E --> O["完成"]
    M --> O
    N2 --> O
```

### 持久施工员状态机

```mermaid
stateDiagram-v2
    [*] --> PLANNED
    PLANNED --> AWAITING_NAVIGATOR: launch（默认关闭探索）
    PLANNED --> EXPLORING: launch（开启 plan.explore）
    EXPLORING --> AWAITING_NAVIGATOR: 记录探索回复
    AWAITING_NAVIGATOR --> EXECUTING: 发送 execute 增量指令
    AWAITING_NAVIGATOR --> AWAITING_NAVIGATOR: 压缩点 route 切换模型
    EXECUTING --> VALIDATING
    EXECUTING --> FAILED: 进程异常
    EXECUTING --> CANCELLED: cancel
    VALIDATING --> READY_FOR_REVIEW: 全部验证通过
    VALIDATING --> VALIDATION_FAILED: 验证命令失败
    VALIDATION_FAILED --> EXECUTING: 发送修正增量指令
    READY_FOR_REVIEW --> EXECUTING: 发送补充修正指令
    READY_FOR_REVIEW --> [*]: approve 或 discard
    VALIDATION_FAILED --> [*]: discard 或人工接管
    FAILED --> [*]: 保留现场或 discard
    CANCELLED --> [*]
```

</details>

<details>
<summary><strong>🛠️ 手动命令行完整操作流程（CLI Walkthrough）</strong></summary>

> 注意：运行目录（`--run-dir`）必须放在**源码仓库之外**，下面示例使用 `/tmp/prewalk-run` 与 `/path/to/repo`。

#### 1. 查看可用模型（只读）

```sh
python3 prewalk/scripts/prewalk.py models --navigator-host devin
```

示例输出：

```text
kimi-sub (persistent): models=kimi-code/kimi-for-coding, kimi-code/k3-256k; default=kimi-code/kimi-for-coding/low; efforts=low, high, max
devin-sub (persistent): models=swe-2-high, swe-2-flash-medium; default=swe-2-high/medium; efforts=medium, high, max
```

#### 2. 可选：生成确定性代码索引与按需查询

```sh
python3 prewalk/scripts/prewalk_explore.py \
  --cwd /path/to/repo \
  --run-dir /tmp/prewalk-run \
  --scope src/ \
  --entry RelevantSymbol

# 按符号查询（只返回路径、行号、关系，不倾倒大段源码）
python3 prewalk/scripts/prewalk_explore.py query \
  --run-dir /tmp/prewalk-run --symbol RelevantSymbol
```

#### 3. 创建计划（`plan.json`）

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

如果是 `sample_guided` 模式，需在启动前先采集基线 `L0` 和样板改动 `L1`：

```sh
python3 prewalk/scripts/prewalk_layers.py snapshot \
  --run-dir /tmp/prewalk-run --handoff-id demo \
  --cwd /path/to/repo --layer L0 --message "inherited baseline"

# 领航员完成 1 个连贯的样板修改后：
python3 prewalk/scripts/prewalk_layers.py snapshot \
  --run-dir /tmp/prewalk-run --handoff-id demo \
  --cwd /path/to/repo --layer L1 --message "Navigator sample edit"
```

#### 4. 启动持久施工员并下发执行

```sh
python3 prewalk/scripts/prewalk_builder.py launch \
  --run-dir /tmp/prewalk-run \
  --plan /tmp/prewalk-run/plan.json \
  --backend kimi-sub

python3 prewalk/scripts/prewalk_builder.py execute \
  --run-dir /tmp/prewalk-run \
  --text "Implement the approved plan within the declared scope" --wait
```

#### 5. 验收、合并、返工或切换模型

```sh
# 查看验收摘要（结合 builder-review.patch、builder-review.json、validation/）
python3 prewalk/scripts/prewalk_builder.py review --run-dir /tmp/prewalk-run

# 确认无误后应用回原工作区
python3 prewalk/scripts/prewalk_builder.py approve --run-dir /tmp/prewalk-run --wait

# 如需显式放弃本次改动
python3 prewalk/scripts/prewalk_builder.py discard --run-dir /tmp/prewalk-run --wait

# 如需在真实压缩点（compaction）切换同会话模型/力度（保持同一 PID/Session）
python3 prewalk/scripts/prewalk_builder.py route \
  --run-dir /tmp/prewalk-run \
  --model kimi-code/k3-256k \
  --effort high \
  --reason "Mechanical work with a larger remaining scope" \
  --compaction-id compact-1
```

#### 6. 可选：配置自定义单价表以生成省钱报告

创建 `~/.prewalk/prices.json`（单位：美元 / 百万 Token）：

```json
{
  "kimi-code/k3.1-pro": {"input": 10, "cache_read": 1, "cache_write": 2, "output": 30},
  "cheap/model": {"input": 1, "cache_read": 0.1, "cache_write": 0.2, "output": 3},
  "aliases": {"alias/name": "cheap/model"}
}
```

非 Kimi 宿主在 `approve` 前可记录领航员用量：

```sh
python3 prewalk/scripts/prewalk_builder.py record-usage \
  --run-dir /tmp/prewalk-run --input 12000 --output 800 --model nav/model
```

</details>

<details>
<summary><strong>📁 运行目录产物与仓库结构速查</strong></summary>

### 运行目录（`<run-dir>`）产物说明

| 文件 / 目录 | 说明 |
| --- | --- |
| `plan.json` | 经校验的模式、目标、范围、验收标准、模型/力度与验证命令 |
| `exploration-index.json` / `nav-digest.json` | 可选确定性导航索引与精简分类摘要 |
| `first-edit.patch` | `sample_guided` 模式下的完整 L0..L1 样板补丁 |
| `layers.json` | L0、L1、L2 检查点及快照状态 |
| `state.json` | 当前阶段、PID/Session、worktree、完整性与模型校验状态 |
| `commands.jsonl` | 追加写入的 execute / route / approve / discard 命令流 |
| `builder-events.jsonl`、`builder.err` | 原生 ACP 事件流与标准错误输出 |
| `turn-NNN-reply.md` | 每轮施工员回复文本 |
| `builder-review.patch`、`builder-review.json` | 实际 `base..final` 完整补丁、内容哈希、改动路径与验证摘要 |
| `validation/` | 独立验证命令的退出码、stdout 与 stderr 原始记录 |
| `usage.json` / `builder-usage.json` | 施工员与领航员 Token 用量记录（无数据时标 `unavailable` / `not_collected`，绝不伪造 0） |
| `savings.json`、`savings.md` | 可选省钱估算报告（历史记录保存在 `~/.prewalk/savings-history.jsonl`） |
| `routes.jsonl`、`continuation-<id>.json` | 压缩点路由记录与精简续接状态（非全量聊天记录） |
| `progress.jsonl` | 按序读取的机器进度事件 |

### 仓库目录结构

```text
prewalk/
  VERSION                          # 当前版本号 (1.1.0)
  SKILL.md                         # Agent 读取的核心编排指令（保持精简英文以节省 Token）
  adapters/                        # 各宿主工具适配器（Kimi、Devin、Claude Code、Codex、DSH、通用协议）
  references/                      # 持久协议、后端注册表、传统单次模式等详细规范
  scripts/                         # Python 标准库实现的 CLI 与持久监督进程（零外部依赖）
  tests/                           # 完整离线单元与端到端测试套件（241 项测试）
codex-deepseek-subagent/           # 可选：Codex + DeepSeek 专用管理器（21 项测试）
README.md                          # 中文用户指南（本文件）
README.en.md                       # 英文完整文档
CHANGELOG.md                       # 版本更新日志
LICENSE                            # 商业许可声明
```

</details>

<details>
<summary><strong>🧪 测试验证与协议文档链接</strong></summary>

### 运行本地测试

```sh
python3 -m unittest discover -s prewalk/tests
python3 -m unittest discover -s codex-deepseek-subagent/tests
```

当前发布版本（`v1.1.0`）验证结果：

- **`prewalk/tests`：241 项测试全部通过**（Windows 下自动跳过 1 项 POSIX 进程组测试）。
- **`codex-deepseek-subagent/tests`：21 项测试全部通过**。
- **真实在线实测**：Kimi ACP (`kimi-sub`) 与 Devin ACP (`devin-sub`，含 `swe-2.1` 及 Antigravity 宿主) 均已通过完整持久会话、隔离 worktree 执行、独立测试验证、用量采集与安全合并实测。

### 详细技术规范

- [持久施工员协议设计 (builder-fusion.md)](prewalk/references/builder-fusion.md)
- [后端注册表与验证状态 (backends.md)](prewalk/references/backends.md)
- [传统单次模式协议 (legacy-oneshot.md)](prewalk/references/legacy-oneshot.md)
- [异步监控模式 (async-mode.md)](prewalk/references/async-mode.md)
- [会话连续性规范 (session-continuity.md)](prewalk/references/session-continuity.md)
- [宿主适配器规范与通用接入 (adapters/README.md)](prewalk/adapters/README.md)

</details>

---

## 开源协议

本项目以 **MIT 协议**开源。详见 [`LICENSE`](LICENSE)。
