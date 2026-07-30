# OpenMontage 面试技术文档（由浅入深）

> 用途：应对 AI 应用开发岗位面试中对该项目的层层追问。
> 结构：L1 电梯陈述 → L2 整体架构 → L3 核心模块实现细节 → L4 设计决策与权衡 → L5 高频追问 Q&A。
> 建议：L1/L2 背熟，L3 理解到能画图讲代码，L4/L5 理解思路即可现场组织语言。

---

## L1. 电梯陈述（30 秒 / 2 分钟版）

### 30 秒版

> "我做的是一个 **LLM Agent 编排的 AI 视频自动化生产平台**。核心思路是：不写 Python 编排器，而是让 LLM Agent 本身充当控制平面——Agent 读取 YAML 流水线清单和 Markdown 技能指令，调用 Python 工具层完成「调研→脚本→分镜→素材生成→剪辑→合成」的端到端生产。平台统一接入了 20 多家 AI 供应商的 57+ 个工具，带自动降级、断点续跑、人工审批和预算治理。"

### 2 分钟版（在 30 秒版基础上补充）

- **痛点**：视频生产链路长（文案、配音、画面、剪辑、合成），单点 AI 工具（可灵、Runway、ElevenLabs）只覆盖一环；多供应商 API 契约不一、随时挂掉、费用黑盒。
- **方案**：三个关键设计——
  1. **Agent-First**：编排智能不写死在代码里，而是写在指令文件里（YAML 清单 + MD 技能），Agent 读指令做决策。改行为=改文档，不用改代码、不用重新部署。
  2. **能力抽象**：统一工具契约（BaseTool）+ 自动发现注册表 + Selector 路由，供应商可插拔、可降级。
  3. **工程治理**：JSON Schema 校验的阶段产物、Checkpoint 断点续跑、人工审批门禁、三段式预算控制。
- **结果**：12 条生产级流水线，成片周期从人工数天降到小时级，单条成本压在 $2 预算内。

### 技术栈一句话

Python 3.10+（Pydantic / jsonschema / dataclass+ABC）、YAML 声明式流水线、JSON Schema 契约、FFmpeg、Node.js（Remotion=React 视频渲染、HyperFrames=HTML/GSAP 渲染）、20+ 多模态 AIGC API（视频：Kling/Veo/Runway/MiniMax…；图像：FLUX/Imagen/GPT-Image…；语音：ElevenLabs/OpenAI/Google/Piper；音乐生成）、本地 GPU 开源模型（Wan/Hunyuan/LTX/CogVideo、SDXL、Whisper）、pytest 契约测试、Flask 轻量看板（Backlot）。

---

## L2. 整体架构（面试画图讲这个）

### 2.1 核心流程

```
用户给一个主题/想法
      │
      ▼
Agent 读流水线清单 pipeline_defs/<pipeline>.yaml   ← 声明式：阶段顺序、可用工具、审批门禁
      │
      ▼  对每个阶段：
  1. 读该阶段的 director 技能 (skills/pipelines/<p>/<stage>-director.md)  ← 教 Agent"怎么做好"
  2. 通过注册表调用 Python 工具 (tools/)                                  ← 具体能力
  3. 产出规范产物 (JSON, 过 Schema 校验)
  4. 用 reviewer 元技能自审（最多 2 轮）
  5. 写 Checkpoint；若该阶段 human_approval_default=true → 停下等人批
      │
      ▼
最终成片 projects/<id>/renders/final.mp4
```

### 2.2 八阶段生产状态机

```
research → proposal → script → scene_plan → assets → edit → compose → publish
 调研       提案       脚本      分镜        素材      剪辑     合成      发布
```

每个阶段产出一个**规范产物（canonical artifact）**，作为下一阶段的输入契约：

| 阶段 | 产物 | 内容 |
|------|------|------|
| research | `research_brief` | 领域调研、数据点、受众洞察 |
| proposal | `proposal_packet` | 概念方案、生产计划、成本估算 |
| script | `script` | 带时间戳的分段脚本、发音提示 |
| scene_plan | `scene_plan` | 场景定义、时长、素材需求 |
| assets | `asset_manifest` | 生成的素材路径、来源工具、模型/种子元数据 |
| edit | `edit_decisions` | 剪切点、字幕/音乐决策、渲染引擎 |
| compose | `render_report` | 输出路径、编码参数、校验信息 |

共 11 种产物类型，全部有 JSON Schema（`schemas/artifacts/`），写 Checkpoint 前强制校验。

### 2.3 三层知识架构（防上下文爆炸的关键设计）

```
Layer 3: .agents/skills/     供应商/技术原生知识（47+ 技能）："这个技术怎么用"
             ▲  由工具的 agent_skills[] 字段指向
Layer 2: skills/             项目级约定："本项目要怎么用这个技术"（阶段导演技能、审查技能）
             ▲  由流水线清单的 skill 字段指向
Layer 1: tools/ + pipeline_defs/   可执行能力 + 编排定义："有什么、什么时候用"
```

**要点（面试常问）**：Agent 上下文有限，不可能把 47+ 技能全塞进去。方案是 **指针树 + 惰性精读**——注册表只返回轻量元数据（含技能文件路径指针），Agent 只在真正要调用某工具前，才去读它 `agent_skills` 指向的 Layer 3 技能全文。类似操作系统的按需分页。

### 2.4 目录分层

```
lib/               核心运行时（checkpoint、pipeline_loader、config、media_profiles）
tools/             57+ 工具（base_tool.py 契约 + tool_registry.py 注册表 + cost_tracker.py）
pipeline_defs/     12 条流水线 YAML 清单
schemas/           JSON Schema（artifacts / checkpoints / pipelines / styles / tools）
skills/            Layer 2 项目技能（core / creative / meta / pipelines）
.agents/skills/    Layer 3 供应商技能
styles/            视觉风格 playbook（YAML 设计令牌）
remotion-composer/ Remotion (React+TS) 渲染子项目
backlot/           Flask 轻量 Web 看板（观察者，从磁盘状态派生一切）
tests/             contracts / qa / eval 三层测试
projects/          运行时工作区（gitignored，全部可再生）
```

---

## L3. 核心模块实现细节（深挖必备）

### 3.1 BaseTool 工具契约（`tools/base_tool.py`）

所有工具继承抽象基类 `BaseTool`，用 dataclass + Enum 声明完整契约：

**身份与分类字段**：
- `name` / `version`：唯一标识
- `tier`：CORE / VOICE / ENHANCE / GENERATE / SOURCE / ANALYZE / PUBLISH
- `capability`：能力族（`tts`、`image_generation`、`video_generation`、`video_post`…）
- `provider`：供应商（`elevenlabs`、`ffmpeg`、`selector`…）
- `runtime`：**LOCAL**（本地免费）/ **LOCAL_GPU**（需显存）/ **API**（云端付费）/ **HYBRID**
- `stability`：EXPERIMENTAL / BETA / PRODUCTION
- `determinism`：DETERMINISTIC / SEEDED / STOCHASTIC（可复现性声明）

**运维字段**：
- `dependencies`：声明式依赖，前缀区分类型——`cmd:ffmpeg`（二进制）、`env:ELEVENLABS_API_KEY`（环境变量）、`python:torch`（包）。注册表据此**自动判定工具可用性**，不用运行就知道缺什么。
- `input_schema` / `output_schema`：JSON Schema 定义 I/O
- `fallback_tools`：有序降级链
- `agent_skills`：指向 Layer 3 技能（指针）
- `resource_profile`：CPU/RAM/VRAM/磁盘/网络需求（dataclass `ResourceProfile`）
- `retry_policy`：最大重试次数、退避秒数、可重试错误列表

**执行契约**：唯一必须实现的方法 `execute(inputs) -> ToolResult`。

```python
@dataclass
class ToolResult:
    success: bool
    data: dict          # 结构化返回
    artifacts: list     # 产出文件路径
    error: str | None
    cost_usd: float     # 本次调用花费
    duration_seconds: float
    seed: int | None    # 可复现性
    model: str | None   # 溯源
```

**实现细节（能讲出来很加分）**：
- `.env` 在 `base_tool.py` 模块导入时自动加载（`_load_dotenv()`），手写解析器处理引号值、行内注释（`KEY=val # note`），且**不覆盖已有环境变量**——保证无论工具怎么被 import，API Key 都已就位。
- `execute()` 被装饰器 `_instrument_execute` 包裹，自动向看板发事件；用 **thread-local 嵌套深度计数器**（`_EXECUTE_DEPTH`）区分"工具内部调工具"（如 selector 调 provider），避免并行线程互相污染、避免重复上报。

### 3.2 ToolRegistry 自动发现注册表（`tools/tool_registry.py`）

- **单例**注册表，`discover()` 用 `pkgutil.walk_packages()` 递归 import `tools/` 包树，`inspect.getmembers` 反射找出所有**具体的**（非抽象、定义在本模块的）`BaseTool` 子类，实例化并注册。**新增工具 = 新建一个文件，零手工注册**。
- 关键查询 API：
  - `get_by_capability("tts")` / `get_by_provider("elevenlabs")`
  - `get_available()`：依赖满足的工具（据 `dependencies` 声明检查 env/二进制/包）
  - `find_fallback(name)`：解析降级链
  - `support_envelope()`：全量能力报告（很大，机读用）
  - `provider_menu_summary()`：人读汇总——每能力族 "X/Y 已配置"、一分钟即可修复的 `setup_offers`、运行时警告 `runtime_warnings`
- **工程细节**：`provider_menu_summary()` 输出前递归做 Unicode 标点 → ASCII 清洗（em-dash、弯引号等），解决 **Windows cp1252 stdout 打印崩溃** 问题。这是真实跨平台踩坑点，面试可主动讲。

### 3.3 Selector 多供应商路由模式

三个 selector 工具：`tts_selector`、`image_selector`、`video_selector`。

- **自动发现**：selector 不硬编码供应商列表，运行时 `registry.get_by_capability("tts")` 拿到全部同族工具。**新接一个 TTS 供应商，selector 代码零改动**（开闭原则）。
- **选路策略**：显式用户偏好 > 可用性 > 多维评分排序（任务契合度、质量、可控性、可靠性、成本、延迟、音色连续性）。
- **Schema 适配**：不同供应商入参不同（voice_id 命名、采样率参数…），selector 做透明转换，上层只面对统一 schema。
- **双轨设计**：每个能力族都要求"云端付费 API + 本地开源方案"并存（如 TTS：ElevenLabs ↔ Piper 本地；视频：Kling ↔ 本地 Wan/Hunyuan GPU）。没配 API Key 时优雅降级到本地。

### 3.4 Checkpoint 状态机（`lib/checkpoint.py`）

**为什么需要**：链路长（8 阶段）、贵（每阶段可能烧钱）、易失败（外部 API）。必须能"从上次断的地方继续"，且不能重跑已完成的付费阶段。

**实现**：
- 每阶段完成 → 写 `projects/<id>/checkpoint_<stage>.json`，状态机：`pending → in_progress → (awaiting_human) → completed | failed`。
- 写入前**双重校验**：Checkpoint 结构过 `checkpoint.schema.json`；内嵌规范产物过对应 artifact schema。校验失败即抛 `CheckpointValidationError` **快速失败**——防止垃圾产物向下游传播（garbage propagation）。
- 恢复：`get_next_stage()` 扫描已完成 checkpoint，返回下一个该跑的阶段。
- 阶段顺序**不硬编码**：`get_pipeline_stages(pipeline_type)` 从流水线清单动态取（曾修过一个 bug：早期用 set 交集导致顺序不确定，改为稳定列表）。
- **审批门禁强制执行**：`human_approval_default: true` 的阶段，没有 `human_approved=True` 就写 `completed` → 直接抛 GATE VIOLATION。治理规则在**代码层兜底**，不指望 Agent 自觉。
- 阶段重跑时旧 checkpoint 自动归档到 `history/`，运行历史不丢。
- Schema 加载用 `@lru_cache` 缓存。

**审批策略三档**（配置在 `config.yaml` / 清单）：
- `guided`：关键创意阶段停，机械阶段自动过（默认）
- `manual_all`：每阶段都停
- `auto_noncreative`：只有创意阶段（assets/edit）停

### 3.5 CostTracker 预算治理（`tools/cost_tracker.py`）

**三段式生命周期**（类比数据库两阶段提交/预授权）：

```
estimate(tool, operation, $) → entry_id   # 预估
reserve(entry_id)                          # 锁定预算额度
reconcile(entry_id, actual_$)              # 用实际花费冲销
```

**三种模式**：`observe`（只记录）/ `warn`（超支告警但放行）/ `cap`（超预算直接拒绝执行）。

**控制项**：总预算默认 $10；10% 保留金（holdback）作为安全边际；单次操作超 $0.50 需人工确认；**首次使用任何付费工具需确认**。每项目持久化 `cost_log.json`，全程可审计。

**设计动机**：Agent 是自主决策的，如果没有硬预算约束，它可能为了效果反复重试付费 API——预算必须是一等公民，而不是事后对账。

### 3.6 多渲染引擎合成层（`tools/video/video_compose.py`）

一个 `video_compose` 工具背后三个渲染引擎，**在提案阶段选定并锁进 `edit_decisions.render_runtime`**，合成时按该字段分发：

| 引擎 | 技术 | 擅长 | 分发方法 |
|------|------|------|---------|
| FFmpeg | CLI | 纯剪切/拼接/字幕烧录 | `_render_via_ffmpeg` |
| Remotion | React 18 + TS，帧=React组件函数 | 数据卡片、图表、弹簧物理动画、逐词字幕 | `_remotion_render`（npx 调 `remotion-composer/`）|
| HyperFrames | HTML/CSS/GSAP，单一 seek-safe 时间轴 | 动态排版、产品宣传、SVG 角色动画 | `_render_via_hyperframes`（物化工作区→lint→validate→render）|

**硬规则**：禁止静默切换引擎。锁定的引擎不可用时返回结构化 blocker，向用户升级（发生了什么/为什么/有哪些选项/推荐哪个），经批准并记录决策日志后才能换。**动机**：换引擎会实质改变成片观感，属于用户已批准的创意决策，Agent 无权单方面变更。

### 3.7 Backlot 观察者看板（`backlot/`）

- Flask 轻量 Web 服务，**纯观察者**：不参与编排，只 watch `projects/<id>/` 下的 `project.json`、checkpoint、artifact 文件，从**磁盘状态派生一切 UI**（阶段进度、素材缩略胶片、决策日志时间线、成本）。
- Agent 对看板的唯一职责：项目初始化时 `python -m backlot open <id>`；打不开也不阻塞生产（观察者永不成为 blocker）。
- `decision_log` 是 **append-only** 审计轨道，以 `(category, subject)` 二元组为决策主键，同键最新条目即当前生效决策（标 "revised"），改决策=追加新条目而非改旧条目——完整保留决策演变历史。

### 3.8 测试体系（`tests/`）

三层：
1. **契约测试**（`tests/contracts/`）：校验全部 57+ 工具满足 BaseTool 契约——身份字段齐全、schema 合法、依赖声明规范、正确继承。**新工具跑一遍就知道接没接对**。
2. **QA 集成测试**（`tests/qa/`）：调真实 API/二进制，检查产出质量（TTS 音频、图像、混音、合成视频、E2E）。
3. **评测回放**（`tests/eval/replay_harness/`）：黄金场景回放 + **容差比较**——AIGC 输出是随机的，不能 assert 完全相等，用容差/结构断言做回归。

---

## L4. 设计决策与权衡（"为什么这么做"类问题）

### 4.1 为什么不写 Python 编排器？（最核心的架构问题）

**答**：传统做法是写一个 Python 编排器内部调 LLM API（LangChain/LlamaIndex 那套）。我们反过来：**Agent 即编排器**，Python 只做工具和持久化。收益：

1. **可调试性**：编排行为出问题，读 Markdown 技能文件就能定位，不用 debug 复杂的 prompt 拼接代码。
2. **可调优性**：改行为 = 改文本文件，不改代码、不重部署。创意质量标准、审查清单都是文档。
3. **模型无关**：不绑定任何 LLM，Claude/GPT/Gemini 驱动的编码助手都能开箱驱动。
4. **零运行时 LLM 成本**：平台自身不调 LLM API（用户 IDE 里的助手就是那个 LLM），只有多模态生成工具调各自领域 API。
5. **利用 LLM 长处**：创意决策、审美判断、异常处理本来就是 LLM 强项，写成 if-else 反而僵硬。

**代价（要主动说，显得客观）**：行为不如代码确定，所以需要"治理层"——Schema 校验、代码层门禁（GATE VIOLATION）、预算 cap、决策日志——**指令引导 + 代码兜底**双保险。

### 4.2 为什么用声明式 YAML 而不是代码定义流水线？

- 流水线是**数据不是逻辑**：阶段顺序、可用工具白名单、审批点、审查重点，全是配置。
- **双重读者**：YAML 同时被 Agent（读懂流程语义）和 Python（`pipeline_loader.py` 加载校验、checkpoint 取阶段顺序）消费。
- 新增一条流水线 = 一个 YAML + 几个 MD 技能文件，不动核心代码。
- 有 `pipeline_manifest.schema.json` 保证清单本身合法。

### 4.3 为什么自研工具注册而不用现成插件框架？

需求特殊：不只要"注册和调用"，还要**能力报告**——每个工具的可用性（依赖检查）、成本、运行时类型、降级链、技能指针，都要能汇总成 Agent 可消费的"能力菜单"。现成框架没有这个语义。核心也就几百行：`pkgutil` 遍历 + `inspect` 反射 + 依赖探测。

### 4.4 供应商失败怎么处理？（可靠性问题）

分层防御：
1. **事前**：preflight 预检——注册表检查全部 required_tools，输出 `passed / degraded / blocked` 三态结论，能力残缺在开工前暴露而非烧钱后。
2. **工具级**：`retry_policy` 声明可重试错误 + 退避。
3. **能力级**：`fallback_tools` 降级链 + selector 自动换供应商。
4. **治理级**：降级不能静默——必须告知用户、获批、记 decision_log。特别是"动态视频降级成静态图 Ken Burns"这类实质改变交付物的降级，硬性禁止静默发生。

### 4.5 可复现性怎么做？（AIGC 特有问题）

- 工具契约声明 `determinism`（确定/带种子/随机）。
- `ToolResult` 强制回传 `seed` 和 `model`，写进 `asset_manifest`——每个素材都有完整溯源（provenance）。
- 回归测试用容差比较而非精确断言。

### 4.6 上下文窗口怎么管理？（Agent 应用核心问题）

- 三层指针树，惰性精读（见 2.3）。
- 注册表提供两档 API：`provider_menu_summary()`（几 KB 人读汇总）vs `support_envelope()`（MB 级全量，仅调试）。防止 Agent 把 firehose 直接倒进对话。
- 阶段间通信只靠**规范 JSON 产物**，不靠对话历史——上下文被截断也能从磁盘恢复全部状态（checkpoint 续跑）。

### 4.7 遇到过什么坑？（真实工程细节，很能体现深度）

1. **Windows cp1252 编码崩溃**：注册表输出含 em-dash/弯引号，Windows 终端打印直接 UnicodeEncodeError。解法：对人读输出递归做 Unicode→ASCII 清洗（只清洗渲染给用户的字符串叶子，不动结构）。
2. **.env 解析边界情况**：行内注释 `KEY=val # note` 会把注释吃进值里；引号内的 `#` 又不能删。手写解析器区分带引号/不带引号两条路径。
3. **阶段顺序不确定 bug**：早期 `get_pipeline_stages` 用 set 交集求可用阶段，Python set 无序导致断点续跑顺序漂移。改为从清单读稳定列表 + 确定性 fallback。
4. **selector 嵌套调用重复计费/重复上报**：selector 内部调 provider，两层 execute 都会触发事件与计费。用 thread-local 深度计数器识别嵌套，只在最外层上报。
5. **Agent 不守规矩**：光靠 prompt 约束 Agent 会跳过审批门禁。最终方案是**代码层强制**——checkpoint 写入器直接抛 GATE VIOLATION，把治理从"软约束"变"硬约束"。

---

## L5. 高频追问 Q&A 速查（按面试深度递进）

### 第一轮（HR/初面：项目理解）

**Q: 项目最大的亮点是什么？**
A: Agent-First 架构——把编排智能从代码移到指令文件，LLM Agent 直接当控制平面。这是和 LangChain 式"代码里调 LLM"根本不同的范式，带来可调试、可调优、模型无关三大收益。

**Q: 你负责哪些部分？**（按你实际想主张的范围回答，建议主张下面这组内聚的模块）
A: 建议主张：工具契约与注册表体系（BaseTool + ToolRegistry + Selector）、Checkpoint 状态机与审批门禁、成本治理，以及若干供应商工具接入。这一组是平台的"地基"，逻辑自洽、细节都在本文档 L3。

**Q: 项目规模/成果数字？**
A: 57+ 工具、20+ 供应商、12 条流水线、11 种 Schema 化产物、3 个渲染引擎、47+ Layer3 技能；成片周期数天→小时级；单条成本 $2 预算内。

### 第二轮（技术面：架构与实现）

**Q: Agent 怎么知道有哪些工具可用？**
A: 注册表 `discover()` 反射扫描全部 BaseTool 子类，按 `dependencies` 声明（env:/cmd:/python: 前缀）探测依赖满足情况，输出能力菜单："视频生成 0/13 已配置、TTS 1/4 已配置…"，并附一分钟即可修复的 setup_offers。

**Q: 新接一个供应商要做什么？**
A: 在对应能力包下新建一个继承 BaseTool 的类，填契约字段（capability/provider/dependencies/fallback_tools/agent_skills），实现 execute()。注册表自动发现，selector 自动纳入路由，契约测试自动覆盖。零处手工注册。

**Q: 断点续跑具体怎么实现？**
A: 每阶段产物+状态写 JSON checkpoint（先过双重 Schema 校验），恢复时 `get_next_stage()` 扫已完成阶段推进度。阶段间只靠磁盘产物通信，不依赖内存/对话状态，所以进程死了、上下文丢了都能续。重跑归档旧 checkpoint 到 history/。

**Q: 怎么防止 Agent 乱花钱？**
A: 四道闸：① estimate→reserve→reconcile 生命周期，先锁额度再执行；② cap 模式超预算直接拒绝；③ 单次 >$0.50 与首次用任何付费工具需人工确认；④ cost_log.json 全程可审计。

**Q: JSON Schema 校验为什么重要？**
A: 阶段产物是下一阶段的输入契约。LLM 产出结构不稳定，不校验的话垃圾会沿流水线传播，到 compose 阶段才爆炸（那时钱已经烧了）。快速失败把问题拦在最便宜的位置。

### 第三轮（深挖：权衡与细节）

**Q: 为什么不用 LangChain/LlamaIndex？**
A: 它们解决的是"我的代码怎么调 LLM"；我们的范式是"LLM 怎么调我的代码"，平台运行时根本不需要 LLM API。工具抽象我们需要的是能力报告语义（可用性/成本/降级链/技能指针），现成框架没有，自研核心也就几百行。

**Q: 指令驱动 Agent 不确定性怎么兜底？**
A: 分两层：指令层（清单声明审批点、reviewer 技能限 2 轮自审、决策沟通契约）+ 代码硬约束层（Schema 校验抛异常、门禁 GATE VIOLATION、预算 cap 拒绝执行）。原则是**创意交给 Agent，安全交给代码**。

**Q: 多渲染引擎为什么不做成自动选择？**
A: 引擎决定成片观感，是创意决策不是技术细节。规则是：提案阶段向用户呈现全部可用引擎+权衡+推荐，用户批准后锁定；不可用时结构化升级而非静默换。硬规则写进代码与治理文档。

**Q: 如果并发跑多个项目会怎样？**
A: 项目级隔离——每个项目独立工作区（checkpoint/产物/成本日志都 per-project），互不干扰。工具层用 thread-local 处理并行执行的事件嵌套。当前设计是单 Agent 顺序驱动单项目，多项目并发主要靠工作区隔离；真要高并发需要引入项目级锁与队列，这是已识别的演进方向。

**Q: 怎么评估生成质量？**
A: ① 每阶段 reviewer 自审（按清单的 review_focus，发现分 critical/suggestion/nitpick 三级，critical 必须修复）；② 关键阶段人工审批（assets 阶段看板逐场景胶片审查）；③ QA 集成测试检查真实输出；④ 黄金场景容差回放防回归。

**Q: 这个架构的局限？**
A: ① 强依赖 Agent 遵循指令的能力，弱模型驱动效果打折——所以关键约束都有代码兜底；② 吞吐受限于 Agent 交互式回合制，不适合无人值守大批量（可通过降低审批档位缓解）；③ 指令文件多了之后一致性维护成本上升，需要类似 lint 的文档治理。主动讲局限反而加分。

### 第四轮（开放题）

**Q: 如果重新设计你会改什么？**
A: ① 给指令文件加自动化一致性检查（技能引用的工具名/字段是否存在）；② cost tracker 接入各供应商实时定价 API 替代静态估价表；③ 把 checkpoint 从文件升级为可选 SQLite 后端，支持并发锁；④ 评测层加 VLM 自动打分（画面-脚本一致性），减少人审负担。

**Q: 这个项目和 Coze/Dify 这类工作流平台的区别？**
A: 它们是"人拖节点、引擎执行"的确定性 DAG；OpenMontage 是"Agent 读指令、自主决策"的柔性流程——阶段内怎么做、用哪家供应商、要不要重试换路，都是 Agent 现场决策，DAG 只固定阶段骨架和治理点。适合创意生产这种"目标明确、路径开放"的任务。

---

## 附录 A：可量化数字备忘

| 指标 | 数值 |
|------|------|
| 工具数 | 57+（视频 18、图形 13、音频 8、增强 5、分析 4、头像 2、字幕 1、选择器 3…）|
| AI 供应商 | 20+（Kling/Veo/Runway/MiniMax/HeyGen/Grok/ElevenLabs/OpenAI/Google/FLUX/Recraft/Pexels…）|
| 流水线 | 12 条（animated-explainer、cinematic、talking-head、clip-factory、podcast-repurpose、localization-dub…）|
| 产物 Schema | 11 种，全 JSON Schema 校验 |
| 渲染引擎 | 3（FFmpeg / Remotion / HyperFrames）|
| Layer 3 技能 | 47+ |
| 默认预算 | $10 总额 / 单视频 ~$2 / 单操作审批线 $0.50 |
| 媒体档位 | 8 种平台 profile（YouTube 横屏/4K/Shorts、抖音竖屏、Reels、LinkedIn…）|

## 附录 B：一图讲清架构（面试白板版）

```
                  ┌─────────────────────────────┐
                  │   LLM Agent（控制平面）        │
                  │  读YAML清单 · 读MD技能 · 决策   │
                  └──────┬──────────────┬───────┘
              指令层       │              │  执行层
   ┌─────────────────────┴──┐      ┌────┴──────────────────────┐
   │ pipeline_defs/*.yaml    │      │ ToolRegistry（自动发现）     │
   │ skills/（L2 项目技能）    │      │  ├ Selector 路由（tts/img/vid）│
   │ .agents/skills/（L3）    │      │  ├ 57+ BaseTool 工具        │
   └────────────────────────┘      │  └ CostTracker 预算治理      │
                                    └────┬──────────────────────┘
                          持久化/治理层     │
   ┌────────────────────────────────────┴────────────────────┐
   │ Checkpoint 状态机（Schema校验+门禁） · projects/ 工作区      │
   │ decision_log（append-only审计） · Backlot 看板（纯观察者）    │
   └─────────────────────────────────────────────────────────┘
```

## 附录 C：简历 STAR 文案（可直接复制）

### 项目名称

**OpenMontage —— Agent 编排的 AI 视频自动化生产平台**（实习项目 / 核心开发）

### STAR 完整版

- **S（情境）**：实习期间团队需要批量生产讲解、宣传等短视频内容，传统人工制作单条成本高、周期长（数天/条）；市面单点 AI 生成工具（Kling、Runway 等）只覆盖单一环节，缺乏从选题到成片的端到端自动化能力，且多供应商 API 各自为政、成本不可控。
- **T（任务）**：负责设计并实现一个 LLM Agent 驱动的端到端视频生产平台：① Agent 自主编排「调研→提案→脚本→分镜→素材生成→剪辑→合成」全流程；② 统一接入 20+ 家 AI 供应商（视频/图像/TTS/音乐）并支持自动降级；③ 全程可断点续跑、可人工审批、成本可控。
- **A（行动）**：
  1. 设计 **Agent-First 架构**：Python 只提供工具与状态持久化，编排逻辑下沉为 YAML 流水线清单 + Markdown 技能指令，由 LLM Agent 作为控制平面驱动，零 LLM 运行时依赖、模型无关；
  2. 设计 **三层知识架构**（工具注册表 → 项目级技能 → 供应商级技能），通过 `agent_skills` 指针实现按需惰性加载，避免上下文爆炸；
  3. 实现 **统一工具契约（BaseTool）与自动发现注册表**：基于 `pkgutil.walk_packages` 反射扫描自动注册 57+ 工具，声明式依赖检测（API Key/二进制/GPU），输出机器可读的能力清单；
  4. 实现 **Selector 路由模式**：TTS/图像/视频三大能力族的多供应商自动选路（用户偏好 > 可用性 > 评分排序），新增供应商零改动接入，Schema 自动适配；
  5. 实现 **Checkpoint 状态机**：每阶段产物经 JSON Schema 校验后落盘，支持任意阶段失败后断点续跑，人工审批门禁在代码层强制拦截；
  6. 实现 **预算治理系统**：estimate → reserve → reconcile 三段式成本生命周期，observe/warn/cap 三种模式，杜绝 Agent 静默超支；
  7. 构建 **多渲染引擎合成层**：FFmpeg / Remotion(React) / HyperFrames(HTML+GSAP) 三引擎统一路由，提案时锁定运行时，禁止静默切换。
- **R（结果）**：
  - 支持 **12 条生产级流水线**（讲解视频、口播、电影感剪辑、播客二创、本地化配音等），单条视频从选题到成片 **小时级** 自动完成，人工仅在关键审批点介入；
  - 接入 **20+ AI 供应商、57+ 工具**，任一供应商不可用时自动降级到备选或本地开源方案（云端付费 ↔ 本地 GPU 双轨）；
  - 单条视频生产成本控制在 **$2 以内**（预算硬上限），全流程成本可审计；
  - 建立契约测试 + QA 集成测试 + 黄金场景回放评测三层测试体系，保障 57+ 工具契约一致性。

### 简历项目栏精简版（3-5 行 bullet）

> **OpenMontage — LLM Agent 编排的 AI 视频生产平台**（Python / LLM Agent / 多模态 AIGC）
> - 设计 Agent-First 架构：以 LLM Agent 为控制平面，YAML 流水线 + Markdown 技能指令驱动 8 阶段生产状态机，Python 仅承担工具与持久化，实现模型无关、零运行时 LLM 依赖
> - 实现统一工具契约与自动发现注册表，接入 20+ AI 供应商 57+ 工具；设计 Selector 多供应商路由与降级链，新增供应商零代码接入
> - 实现 JSON Schema 校验的 Checkpoint 状态机（断点续跑 + 人工审批门禁）与三段式预算治理（estimate/reserve/reconcile），成本可控可审计
> - 构建 FFmpeg/Remotion/HyperFrames 三渲染引擎统一合成层；支撑 12 条生产级流水线，视频制作周期从数天降至小时级

---

*文档基于仓库实际代码整理（base_tool.py / tool_registry.py / checkpoint.py / cost_tracker.py / video_compose.py / AGENT_GUIDE.md / docs/ARCHITECTURE.md）。面试前建议把 L3 的每个模块对照源码过一遍，确保能现场展开任意一段。*
