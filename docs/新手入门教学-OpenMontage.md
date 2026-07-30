# OpenMontage 新手入门教学文档

> 面向零基础读者：假设你只会一点 Python，从没接触过 AI Agent 或视频生产系统。
> 读完本文，你应该能理解这个项目"是什么、怎么运转、代码在哪、如何跑起来"。

---

## 目录

1. [这个项目是做什么的？](#1-这个项目是做什么的)
2. [最核心的一个设计思想：Agent 就是大脑](#2-最核心的一个设计思想agent-就是大脑)
3. [一个视频是怎么被做出来的（端到端故事）](#3-一个视频是怎么被做出来的端到端故事)
4. [目录结构导览：代码都在哪](#4-目录结构导览代码都在哪)
5. [三层知识架构：项目的"说明书"体系](#5-三层知识架构项目的说明书体系)
6. [核心概念逐个讲](#6-核心概念逐个讲)
7. [Backlot：给人看的实时看板](#7-backlot给人看的实时看板)
8. [Coding Agent 子系统：内嵌的 Web 端智能体](#8-coding-agent-子系统内嵌的-web-端智能体)
9. [渲染三引擎：FFmpeg / Remotion / HyperFrames](#9-渲染三引擎ffmpeg--remotion--hyperframes)
10. [动手跑起来：环境准备与常用命令](#10-动手跑起来环境准备与常用命令)
11. [新手常见坑](#11-新手常见坑)
12. [推荐学习路线](#12-推荐学习路线)

---

## 1. 这个项目是做什么的？

**一句话：OpenMontage 是一个由 AI 智能体（Agent）指挥的自动化视频生产工厂。**

你对它说"帮我做一个 60 秒的黑洞科普视频"，它会：

1. 帮你研究选题、写脚本；
2. 调用 AI 生成配图、视频片段、配音、背景音乐；
3. 把这些素材剪辑合成为一个完整的 `final.mp4`；
4. 全程在浏览器看板（Backlot）上直播进度，关键节点停下来等你点头确认。

用一个类比来理解：

| 现实中的影视公司 | OpenMontage 中的对应物 |
|---|---|
| 导演 | AI Agent（比如你正在用的这个编程助手） |
| 制片流程手册 | `pipeline_defs/*.yaml`（流水线清单） |
| 每个岗位的操作指南 | `skills/` 目录下的 Markdown 技能文档 |
| 摄影机、录音棚、剪辑台 | `tools/` 目录下的 Python 工具 |
| 项目进度墙/白板 | Backlot 看板（`backlot/`） |
| 项目档案柜 | `projects/<项目名>/` 目录里的 JSON 文件 |
| 老板签字环节 | 人工审批门禁（human approval gate） |

---

## 2. 最核心的一个设计思想：Agent 就是大脑

这是理解整个项目的钥匙。传统的自动化系统会写一个 Python "调度器"（orchestrator）来控制流程：

```
传统方式：Python 主程序 → if/else 判断 → 依次调用各模块 → 输出结果
```

**OpenMontage 完全不是这样。** 它的口号是"指令驱动（Instruction-Driven）、智能体优先（Agent-First）"：

```
OpenMontage 方式：
AI Agent 读流水线清单(YAML) → 读阶段导演技能(Markdown)
→ 调用 Python 工具 → 自我审查 → 写检查点(JSON) → 请求人工审批
```

关键区别：

- **项目里没有任何一行 Python 编排代码。** 没有主循环，没有 `main()` 调度器，没有 Python 写的审查器。
- **Python 只干两件事：提供工具（tools）+ 持久化状态（checkpoint）。** 好比工厂里的机床和档案柜——它们不会自己决定"下一步干什么"。
- **所有"聪明的部分"都写在文字说明书里**（YAML 清单 + Markdown 技能），由 AI Agent 阅读并执行。
- **运行时不调用任何 LLM API。** 你 IDE 里的编程助手本身就是那个 LLM。工具只调用领域 API（生图、生视频、TTS 等），不调用通用大模型接口。

> 为什么这样设计？因为大模型换代很快，但"如何做好一个视频"的领域知识相对稳定。把知识写成文档，任何足够聪明的 Agent（Claude Code、Cursor、Copilot……）读了都能上岗，不用改一行代码。

这个思想有一个"宪法级"的规则，写在 `AGENT_GUIDE.md` 里，叫 **Rule Zero**：

> **所有视频生产请求，必须走流水线系统，没有例外。**
> 禁止 Agent 绕过流水线直接写临时脚本调 API——"智能在技能文档里，不在即兴代码里"。

---

## 3. 一个视频是怎么被做出来的（端到端故事）

假设用户说："给我做一个 30 秒的产品介绍视频。" 完整过程如下：

### 第 0 步：预检（Preflight）

Agent 先运行工具注册表的发现命令，弄清楚这台机器上**实际能用什么**：

```bash
python -c "
from tools.tool_registry import registry
import json
registry.discover()
print(json.dumps(registry.provider_menu_summary(), indent=2))
"
```

输出类似"视频生成 0/13 已配置、图像生成 1/7 已配置、TTS 1/3 已配置"。Agent 会把这个"能力菜单"翻译成人话展示给用户，并提示哪些能力只差一个环境变量就能解锁。

### 第 1 步：选流水线

Agent 根据需求匹配 `pipeline_defs/` 里的某条流水线，比如产品介绍适合 `animated-explainer`（动画讲解）。每条流水线是一个 YAML 清单，声明了阶段顺序、每阶段可用工具、审查重点、是否需要人工审批。

### 第 2 步：初始化项目工作区

```bash
python -c "from lib.checkpoint import init_project; init_project('my-product-video', title='产品介绍', pipeline_type='animated-explainer')"
python -m backlot open my-product-video   # 打开浏览器看板
```

这会在 `projects/my-product-video/` 下创建标准目录：

```
projects/my-product-video/
├── project.json          # 项目身份证（看板据此识别项目）
├── artifacts/            # 每个阶段的 JSON 产物（脚本、场景计划等）
├── assets/
│   ├── images/           # 生成的图片
│   ├── video/            # 生成的视频片段
│   ├── audio/            # 配音
│   └── music/            # 背景音乐
└── renders/
    └── final.mp4         # 最终成片
```

### 第 3 步：逐阶段执行（状态机）

流水线是一个状态机，典型阶段顺序：

```
idea(创意) → script(脚本) → scene_plan(分镜) → assets(素材) → edit(剪辑) → compose(合成)
```

**每个阶段的固定节奏**（这是全项目最重要的循环）：

1. Agent 调 `checkpoint.get_next_stage()` 问档案柜："我该从哪个阶段继续？"（支持断点续跑）
2. **先读该阶段的导演技能** `skills/pipelines/<流水线>/<阶段>-director.md`——它教 Agent 这个阶段"怎么做才算好"；
3. 调用工具干活（比如 assets 阶段调用图像生成工具、TTS 工具）；
4. 用审查技能 `skills/meta/reviewer.md` 自我检查（最多两轮，发现严重问题必须修）；
5. 产出该阶段的**规范产物（canonical artifact）**——一个符合 `schemas/artifacts/` 中 JSON Schema 的 JSON 文件；
6. 写检查点 `checkpoint_<阶段>.json` 到项目目录；
7. 如果清单里该阶段标了 `human_approval_default: true`，就把检查点写成 `awaiting_human` 状态，**停下来等人批准**，绝不擅自继续。

每个阶段的产物就是下一阶段的输入契约：

| 阶段 | 产物 | 内容 |
|---|---|---|
| idea | `brief` | 钩子、目标平台、时长、语气 |
| script | `script` | 分段脚本 + 时间轴 + 旁白 |
| scene_plan | `scene_plan` | 有序场景、每个场景需要什么素材 |
| assets | `asset_manifest` | 每个素材的路径、用了哪个模型、和哪个场景关联 |
| edit | `edit_decisions` | 具体的剪辑点、字幕、音乐决策、渲染引擎选择 |
| compose | `render_report` | 输出路径、编码参数、验证结论 |

### 第 4 步：合成与交付

`compose` 阶段调用 `tools/video/video_compose.py`，它读取 `edit_decisions.render_runtime` 字段，路由到三个渲染引擎之一（FFmpeg / Remotion / HyperFrames，见第 9 节），最终产出 `renders/final.mp4`。

全过程中，Backlot 看板一直在浏览器里实时显示：哪个阶段亮了、脚本长什么样、素材一张张填进胶片条、花了多少钱、哪里在等你审批。

---

## 4. 目录结构导览：代码都在哪

```
OpenMontage/
├── AGENT_GUIDE.md          # ★ Agent 的操作总纲（宪法），任何 Agent 必读
├── PROJECT_CONTEXT.md      # 架构与约定的唯一权威摘要
├── config.yaml             # 全局配置
├── .env                    # API 密钥等环境变量（不入库）
│
├── lib/                    # 核心基础设施（Python）
│   ├── checkpoint.py       # ★ 检查点读写 + 阶段状态机 + 审批门禁强制
│   ├── pipeline_loader.py  # 流水线 YAML 清单加载
│   ├── config_model.py     # Pydantic 配置模型
│   ├── media_profiles.py   # 各平台渲染规格（YouTube/TikTok…）
│   └── env_loader.py       # .env 自动加载
│
├── tools/                  # ★ 57+ 个 Python 工具（Agent 的"手脚"）
│   ├── base_tool.py        # 所有工具的基类（工具契约）
│   ├── tool_registry.py    # ★ 工具自动发现注册表
│   ├── cost_tracker.py     # 预算治理（预估→预留→核销）
│   ├── audio/  video/  graphics/  avatar/  analysis/
│   ├── enhancement/  subtitle/  tts/ ...   # 按能力分包
│
├── pipeline_defs/          # ★ 流水线 YAML 清单（流程的事实源）
├── skills/                 # ★ Layer 2：本项目的"怎么做"文档
│   ├── pipelines/<流水线>/<阶段>-director.md   # 阶段导演技能
│   ├── meta/               # reviewer、checkpoint-protocol 等元技能
│   └── core/  creative/
├── .agents/skills/         # ★ Layer 3：厂商/技术原始知识（80+ 个技能包）
│
├── schemas/                # JSON Schema：产物、检查点、清单、工具 I/O 的校验规则
├── styles/                 # 视觉风格手册（YAML playbook）
├── remotion-composer/      # Remotion 渲染引擎（Node.js/React）
│
├── backlot/                # ★ Backlot 看板（FastAPI + SSE 本地服务）
│   ├── server.py  state.py  ui/
│   └── agent/              # 内嵌的 Web 端 Coding Agent 子系统
│
├── projects/               # 各生产项目的工作区（gitignore，产物可再生）
├── tests/                  # 契约测试、QA 测试、E2E 测试
└── learn-claude-code-main/ # 教学参考：Agent 内核的开源原型（s01~s20 分步教程）
```

带 ★ 的是新手应该优先看的。

---

## 5. 三层知识架构：项目的"说明书"体系

Agent 干活时依赖三层知识，从"有什么"到"怎么用"到"底层原理"：

```
Layer 1: tools/tool_registry.py   →  "存在什么工具？"（运行时能力、状态、成本）
Layer 2: skills/                  →  "OpenMontage 想怎么用这些工具？"（项目约定）
Layer 3: .agents/skills/          →  "这项技术本身怎么用？"（厂商 API 知识）
```

举个具体例子——Agent 要生成一段视频片段：

1. **Layer 1**：查注册表，发现 `kling_video` 工具可用（KEY 已配置）；
2. **Layer 2**：读 `skills/pipelines/cinematic/asset-director.md`，知道本项目要求素材必须记录种子和模型版本、写到 `projects/<id>/assets/video/`；
3. **Layer 3**：工具契约上有个 `agent_skills` 字段指向 `.agents/skills/ai-video-gen/`，里面有 Kling 专属的提示词结构、镜头语言语法——**读完再写提示词**，出片质量天差地别。

三层之间用"指针"松耦合连接：工具的 `agent_skills[]` 字段是 Layer 1 → Layer 3 的桥；流水线清单的 `skill` 字段是流程 → Layer 2 的桥。这样任何一层更新都不需要改其他层的代码。

---

## 6. 核心概念逐个讲

### 6.1 工具（Tool）与 BaseTool 契约

每个工具是一个继承 `tools/base_tool.py` 中 `BaseTool` 的 Python 类。它必须声明一份"自我介绍"：

| 字段 | 意思 |
|---|---|
| `name` / `version` | 身份 |
| `capability` | 能力类别：`tts`、`image_generation`、`video_generation`、`video_post`… |
| `provider` | 背后服务商：`elevenlabs`、`ffmpeg`、`fal`… |
| `runtime` | 运行方式：LOCAL（本地）、API（云端付费）、LOCAL_GPU（本地显卡） |
| `dependencies` | 依赖声明：`cmd:ffmpeg`、`env:ELEVENLABS_API_KEY`、`python:torch` |
| `fallback_tools` | 挂了怎么办：有序的备选工具链 |
| `agent_skills` | 指向 Layer 3 知识文档 |
| `input_schema` / `output_schema` | 输入输出的 JSON Schema |

调用方式统一为 `.execute(参数字典)`，返回 `ToolResult`（含 `.success` / `.data` / `.error`）。

命名约定：类名是 PascalCase 且**不带 Tool 后缀**（`MusicGen` 而不是 `MusicGenTool`）。

### 6.2 工具注册表（Registry）：自动发现

`tools/tool_registry.py` 是一个单例。`registry.discover()` 会扫描 `tools/` 下所有包，自动实例化每个 BaseTool 子类并检查其依赖是否满足（命令存在吗？环境变量配了吗？）。所以：

- **加一个新工具 = 写一个新文件**，不需要在任何地方"登记"；
- 工具是否可用（AVAILABLE / UNAVAILABLE）在运行时动态判定，文档永远不会过时。

### 6.3 选择器模式（Selector Pattern）

同一能力往往有多个供应商（TTS 就有 ElevenLabs / Google / OpenAI / Piper 四家）。项目用"选择器 + 供应商工具"两层：

```
tts_selector（路由器） ──→ registry.get_by_capability("tts") 自动发现所有 TTS 工具
                            按 用户偏好 > 可用性 > 发现顺序 路由
```

新增一个 TTS 供应商工具后，选择器**自动**就能用它，一行选择器代码都不用改。

### 6.4 检查点（Checkpoint）：项目的记忆

检查点是 `projects/<id>/checkpoint_<阶段>.json` 文件，是整个系统的"存档点"：

- 状态四选一：`in_progress` / `completed` / `awaiting_human` / `failed`；
- `completed` 和 `awaiting_human` 必须携带该阶段的规范产物；
- **门禁在代码层强制**：清单标了 `human_approval_default: true` 的阶段，如果没有 `human_approved=True` 就想写成 `completed`，`lib/checkpoint.py` 会直接抛出 GATE VIOLATION 异常——这是"基础设施即治理"：不指望 Agent 自觉，用物理防线兜底；
- 阶段重跑时旧检查点自动归档到 `history/`，运行历史永不丢失；
- 断点续跑：新会话的 Agent 只需调 `get_next_stage()` 就知道从哪继续，不依赖对话记忆。

### 6.5 人工审批门禁（Human Approval Gate）

典型被门禁的阶段：`idea`、`script`、`scene_plan`、`assets`。到达门禁时 Agent 必须：

1. 写 `awaiting_human` 检查点；
2. 展示产物摘要、审查结论、花费快照；
3. **立即结束本轮回合**——在同一条回复里继续干活属于违规；
4. 等人类批准/要求修改/中止。

注意：审批是"一门一批"，早先说的"可以继续"不覆盖后面的门。

### 6.6 决策日志（decision_log）：只增不改的审计轨迹

所有重大生产决策（选哪个供应商、哪个模型、哪个渲染引擎、哪个配音音色）都要在行动**之前**告知用户，并记入 `decision_log`。决策变更时不能改旧记录，必须**追加**一条相同 `(category, subject)` 的新记录，看板会自动把最新一条渲染为当前决策（标"revised"）。

### 6.7 成本追踪（Cost Tracker）

`tools/cost_tracker.py` 管预算，三步走：**预估（estimate）→ 预留（reserve）→ 核销（reconcile）**。花费快照写进检查点，看板上有实时费用表。

### 6.8 风格手册（Style Playbook）

`styles/*.yaml` 定义视觉语言：配色、字体、动效、素材生成约束。比如 `clean-professional` 适合企业/教育，`flat-motion-graphics` 适合 TikTok。手册里的 `quality_rules` 是硬约束不是建议。

---

## 7. Backlot：给人看的实时看板

Backlot（`backlot/` 目录）是一个**只读**的本地 Web 看板，让人类实时"看见"生产过程：

```bash
python -m backlot open <project-id>   # 启动服务（如未启动）并打开浏览器
python -m backlot open                # 项目库视图（所有项目）
python -m backlot serve --port 4750   # 前台运行服务器
```

**它的设计精髓：Agent 对看板零感知。**

- 看板不接收任何推送。它用 `watchfiles` 监视 `projects/` 目录，文件一变就通过 SSE（Server-Sent Events）通知浏览器重新拉取状态；
- 看板上的一切都是从磁盘文件**推导**出来的：

| 看板元素 | 磁盘来源 |
|---|---|
| 项目身份、阶段栏顺序 | `project.json` + 流水线 YAML |
| 阶段状态、门禁、版本 | `checkpoint_<阶段>.json` + `history/` |
| 剧本卡片 | `artifacts/script.json` |
| 胶片条（逐场景素材） | scene_plan × script × asset_manifest 三表连接 |
| "生成中"闪烁、活动流 | `events.jsonl`（BaseTool 自动埋点写入） |
| 费用表 | 检查点里的 `cost_snapshot` |
| 成片 | `renders/*.mp4` |

- 看板永远是**观察者，不是阻塞者**：它挂了不影响生产；
- 完成的项目可以"回放"（REPLAY RUN）：从检查点历史和事件时间戳重建整场生产的时间线。

想不跑真实生产就体验看板？有模拟脚本：

```bash
python scripts/backlot_simulate_run.py     # 约 1 分钟的模拟直播
python -m backlot open backlot-demo-run
```

---

## 8. Coding Agent 子系统：内嵌的 Web 端智能体

`backlot/agent/` 是一个内嵌在 Backlot 服务里的 Web 端执行智能体。它的内核移植自开源教学项目 **learn-claude-code**（就是仓库里 `learn-claude-code-main/` 目录，s01~s20 一步步教你从零写一个 Claude Code 风格的 Agent）的 s20 综合版，在此基础上做了深度的 Web 化改造：

| 原内核（CLI 教学代码） | 本项目的工程改造 |
|---|---|
| 终端里单机运行 | 接入 FastAPI，通过 SSE 向浏览器推送实时事件流 |
| 单会话 | 线程隔离的多会话管理（会话持久化在 `.studio/sessions/`） |
| 无审批概念 | 嵌入审批门禁机制，对齐检查点协议 |
| 通用工具 | 对接本项目的领域工具、checkpoint 与 Backlot 看板体系 |

如果你想学"一个 Agent 内核是怎么写出来的"，`learn-claude-code-main/` 是极好的教材：s01 讲最小 Agent 循环，s02 讲工具调用，s03 讲权限，s05 讲 TodoList，s06 讲子智能体，s08 讲上下文压缩……s20 是集大成。

---

## 9. 渲染三引擎：FFmpeg / Remotion / HyperFrames

最终把素材合成为视频的 `video_compose` 工具内置三个并列（不分高低）的渲染引擎：

| 引擎 | 擅长 | 依赖 |
|---|---|---|
| **FFmpeg** | 纯视频剪切、拼接、字幕烧录 | `ffmpeg` 命令（基本总是可用） |
| **Remotion** | React 组件式合成：静图动画化、文字卡、数据图表、弹簧物理转场、逐词字幕 | Node.js + `remotion-composer/` |
| **HyperFrames** | HTML/CSS/GSAP 合成：动态文字排版、产品宣传片、网站转视频 | Node.js ≥ 22 + FFmpeg |

几条硬规则（新手也要知道，因为它们解释了很多代码逻辑）：

- 渲染引擎在 **proposal 阶段锁定**（写入 `render_runtime` 字段），之后原样传递到 `edit_decisions`，`video_compose` 按此路由——**禁止静默换引擎**；
- 当 Remotion 和 HyperFrames 都可用时，Agent **必须把两个选项都摆给用户**（可以推荐一个），不许自作主张选"默认"；
- 对"必须有真实运动"的需求（预告片、炫技剪辑），禁止悄悄降级成静态图片+Ken Burns 平移缩放。

合成的"创作模式"也分两种：**Templated**（拼装现成场景组件，快而廉价但千篇一律）和 **Atelier**（从零手写合成，用于品牌/发布等"英雄级"作品）。

---

## 10. 动手跑起来：环境准备与常用命令

### 10.1 前置条件

- Python（版本见 `.python-version`），`pip install -r requirements.txt`
- FFmpeg 已安装并在 PATH 中
- Node.js（用 Remotion/HyperFrames 渲染时需要；HyperFrames 要求 ≥ 22）
- 在根目录 `.env` 中配置你手头有的 API 密钥（如 `ELEVENLABS_API_KEY`、`FAL_KEY` 等）。没有也能跑——本地免费路径（FFmpeg + 本地 TTS + 静图）依然可用，只是能力菜单会显示"0/N 已配置"。

`.env` 会被 `lib/env_loader.py` 自动加载，不需要手动 export。

### 10.2 第一件事：预检

```bash
python -c "from tools.tool_registry import registry; import json; registry.discover(); print(json.dumps(registry.provider_menu_summary(), indent=2))"
```

看懂输出的四个字段：`composition_runtimes`（三个渲染引擎哪个能用）、`capabilities[]`（各能力"已配置/总数"）、`setup_offers[]`（一分钟即可解锁的工具）、`runtime_warnings[]`（环境警告）。

### 10.3 初始化项目 + 打开看板

```bash
python -c "from lib.checkpoint import init_project; init_project('my-first-video', title='我的第一个视频', pipeline_type='animated-explainer')"
python -m backlot open my-first-video
```

### 10.4 不花一分钱先体验全流程

```bash
python scripts/backlot_simulate_run.py
python -m backlot open backlot-demo-run
```

### 10.5 跑测试

```bash
pytest tests/contracts/    # 契约测试：清单/schema/工具契约是否自洽
```

---

## 11. 新手常见坑

1. **改了 Python 代码但服务行为没变** → 后端 Python 没有热更新，必须重启进程（Backlot 服务同理）。
2. **Windows 下读 JSON/Schema 文件报编码错** → 打开文件必须显式 `encoding="utf-8"`，否则默认 GBK 会炸。
3. **PowerShell 里 `&&` 报错** → 本机 PowerShell 不支持 `&&`，用 `;` 分隔命令。
4. **素材"生成成功了"但看板上看不到** → 工具输出必须写到 `projects/<项目id>/` 下的规定路径（显式传 `output_path`）。写到仓库根目录或临时目录，看板永远发现不了。
5. **想给项目加工具时到处找"注册"入口** → 没有注册入口。继承 `BaseTool`、放进正确的能力包目录，注册表会自动发现它。
6. **直接读工具源码学用法** → 优先读技能文档（Layer 2/3），源码只在调试和审计时读。
7. **`projects/`、`.studio/` 目录不在 git 里** → 故意的。生成产物可再生，会话是本地状态，都被 gitignore。

---

## 12. 推荐学习路线

按顺序读，每一步都比上一步深入：

1. **`README.md` + 本文档** — 建立全局图景；
2. **`AGENT_GUIDE.md`** — 项目宪法，理解 Rule Zero、预检、审批门禁、决策沟通契约；
3. **`PROJECT_CONTEXT.md` + `docs/ARCHITECTURE.md`** — 架构细节与关键文件索引；
4. **挑一条流水线通读**：`pipeline_defs/animated-explainer.yaml` + 对应的 `skills/pipelines/animated-explainer/` 全部导演技能 — 感受"指令驱动"到底长什么样；
5. **读两个核心 Python 文件**：`tools/base_tool.py`（工具契约）和 `lib/checkpoint.py`（状态机+门禁）— 这是全项目仅有的两块"硬逻辑"；
6. **跑 `scripts/backlot_simulate_run.py`** — 在看板上亲眼看一次完整生产；
7. **（进阶）读 `learn-claude-code-main/` 的 s01→s20** — 理解 Agent 内核本身是怎么造出来的；
8. **（实战）配一个最便宜的 API KEY，让 Agent 真正做一条视频** — 观察它如何预检、提案、等你审批、生成素材、合成出片。

---

## 附：一张总结全局的图

```
                         ┌─────────────────────────────┐
                         │        人类（老板）           │
                         │   提需求 · 审批门禁 · 看看板    │
                         └────────────┬────────────────┘
                                      │
              ┌───────────────────────▼───────────────────────┐
              │              AI Agent（导演/大脑）              │
              │  读 AGENT_GUIDE → 读流水线YAML → 读导演技能MD    │
              │  → 调工具 → 自我审查 → 写检查点 → 请求审批       │
              └──────┬──────────────────────────────┬─────────┘
                     │ 调用                          │ 读写
        ┌────────────▼───────────┐      ┌───────────▼────────────┐
        │  tools/（57+ 工具）      │      │  projects/<id>/         │
        │  BaseTool 契约          │      │  artifacts/ assets/     │
        │  registry 自动发现       │      │  checkpoint_*.json      │
        │  selector 多供应商路由    │      │  renders/final.mp4      │
        └────────────────────────┘      └───────────┬────────────┘
                                                     │ watchfiles 监视
                                        ┌────────────▼────────────┐
                                        │  Backlot 看板（只读）     │
                                        │  SSE 实时推送 → 浏览器    │
                                        └─────────────────────────┘
```

记住这三句话，你就抓住了这个项目的灵魂：

1. **Agent 是大脑，Python 只是手脚和档案柜**——智能在文档里，不在代码里。
2. **一切走流水线**（Rule Zero）：读清单 → 读导演技能 → 调工具 → 自审 → 写检查点 → 等审批。
3. **磁盘是唯一事实源**：项目的状态、进度、看板，全都从 `projects/<id>/` 里的文件推导出来。

> 完整、权威的细节请以 `AGENT_GUIDE.md`、`PROJECT_CONTEXT.md`、`docs/ARCHITECTURE.md` 为准；本文只是它们的新手向导读。