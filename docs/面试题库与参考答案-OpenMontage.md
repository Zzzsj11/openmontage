# OpenMontage 面试题库与参考答案（对照简历五条 bullet，由浅入深）

> 配套文档：`docs/面试技术文档-OpenMontage.md`（L1-L5 主线讲稿）。
> 本文档是**问题预演题库**：100 题按简历 bullet 分组、由浅入深，每题附参考答案要点。
> 标 ⚠️ 的是"露馅检测题"——面试官用来验证你是否真做过，必须对照源码逐题过。
> 答案给的是"要点骨架"，面试时用自己的话展开，不要背诵原文。

**对应简历版本：**

> **OpenMontage — LLM Agent 编排的 AI 视频自动化生产平台**（实习 · 核心开发）
> 1. Agent-First 架构：LLM Agent 为控制平面，YAML 流水线 + MD 技能驱动 8 阶段状态机
> 2. BaseTool 契约 + 自动发现注册表 + Selector 路由与降级链（20+ 供应商 57+ 工具）
> 3. Checkpoint 状态机（断点续跑 + 代码层门禁）+ 三段式预算治理
> 4. 移植开源 Agent 内核并改造为 Web 端执行子系统（主循环/错误恢复/上下文压缩/SSE/审批/JSONL 持久化）
> 5. 12 条流水线，周期数天→小时级，单条成本 $2 内

---

## 第〇层：开场热身题（几乎必问）

### Q1. 用一分钟介绍一下这个项目。

**答**：背 30 秒电梯陈述 + 一句成果。"LLM Agent 编排的 AI 视频自动化生产平台。核心思路是不写 Python 编排器，让 Agent 本身当控制平面——读 YAML 流水线清单和 Markdown 技能指令，调用 Python 工具层完成调研→脚本→分镜→素材→剪辑→合成的端到端生产。统一接入 20+ 供应商 57+ 工具，带自动降级、断点续跑、人工审批和预算治理。成片周期从人工数天降到小时级，单条成本 $2 内。"

### Q2. 解决什么问题？剪映 AI / Runway 为什么不能解决？

**答**：三个痛点——① 链路长：文案、配音、画面、剪辑、合成，单点工具只覆盖一环；② 多供应商 API 契约不一、随时不可用、费用黑盒；③ 缺乏工程治理：没有断点续跑、审批、预算控制。剪映 AI 是消费级模板化产品，Runway 是单点生成能力；我们做的是**生产流程编排 + 供应商抽象 + 工程治理**这一层。

### Q3. 你具体负责哪些部分？

**答**（收窄主张，最稳）："架构方向是团队定的 Agent-First 范式。我负责平台的基础设施层——工具契约与注册表体系（BaseTool + ToolRegistry + Selector）、Checkpoint 状态机与审批门禁、成本治理——以及 Web 端 Agent 执行子系统的落地（基于开源内核移植改造：主循环、错误恢复、上下文压缩、SSE、审批门禁、会话持久化）。"

### Q4. 整体技术栈？为什么选 Python？

**答**：Python 3.10+（ABC+dataclass 契约、Pydantic/jsonschema 校验）、YAML 声明式流水线、JSON Schema 产物契约、FFmpeg、Node.js（Remotion=React 渲染、HyperFrames=HTML/GSAP 渲染）、20+ 多模态 AIGC API、本地 GPU 开源模型（Whisper/SDXL/Wan 等）、FastAPI+SSE（Agent 子系统）、Flask（Backlot 看板）、pytest。选 Python：AI 生态最全（各家 SDK、本地模型）、胶水语言适合工具层、团队栈统一。

### Q5. 最有挑战的部分？

**答**：选一个能深挖的——推荐"让自主决策的 Agent 变得可治理"：Agent 不确定，光靠 prompt 约束会跳过审批、乱花钱。最终方案是**指令引导 + 代码兜底**双层：Schema 校验抛异常、门禁 GATE VIOLATION、预算 cap 拒绝执行。把治理从软约束变硬约束，这个认知是踩坑踩出来的。

### Q6. ⚠️ 项目现在能演示吗？

**答**：能。准备两样：① `MODEL_ID=mock` 启动 studio，现场演示"提问→工具调用→SSE 事件流→审批弹窗"链路（无 API key 可跑）；② 一个完整跑过的 `projects/<id>/` 目录（checkpoint 文件、artifacts、cost_log、final.mp4）。**面试前务必真跑一遍**。

---

## 第一条 bullet：Agent-First 架构

### Q7. 什么叫"以 LLM Agent 为控制平面"？和普通"代码调 LLM"的区别？

**答**：传统做法（LangChain 式）是 Python 编排器内部调 LLM API，流程写死在代码里。我们反过来：**Agent 即编排器**——Agent 读 YAML 清单知道流程骨架、读 MD 技能知道质量标准，自己决策每一步；Python 只提供工具（能力）和持久化（状态）。控制流在 Agent 的推理里，不在代码里。

### Q8. 8 阶段是哪 8 个？各产出什么？

**答**：`research → proposal → script → scene_plan → assets → edit → compose → publish`。每阶段产出一个规范产物（canonical artifact）作为下一阶段的输入契约：research_brief / proposal_packet / script / scene_plan / asset_manifest / edit_decisions / render_report。共 11 种产物类型，全部有 JSON Schema，写 checkpoint 前强制校验。

### Q9. 什么叫"零运行时 LLM 依赖"？LLM 在哪？

**答**：平台自身代码不调 LLM API——驱动它的 LLM 是用户 IDE 里的编码助手（Claude Code/Cursor 等），或者我们后来做的 Web 端 Agent 子系统（那部分才有 anthropic SDK 依赖）。平台只有多模态生成工具调各自领域 API（可灵、ElevenLabs 等）。所以平台运行时 LLM 成本为零，且模型无关。

### Q10. YAML 流水线清单里声明什么？

**答**：每个阶段的：`skill`（导演技能路径）、`produces`（产物类型）、`tools_available`（工具白名单）、`review_focus`（审查重点）、`success_criteria`、`human_approval_default`（审批门禁）。清单本身有 `pipeline_manifest.schema.json` 校验。

### Q11. 为什么不用 LangChain / LlamaIndex / Dify？

**答**：它们解决"我的代码怎么调 LLM"；我们的范式是"LLM 怎么调我的代码"，平台运行时根本不需要 LLM API。工具抽象上我们要的是**能力报告语义**（可用性探测、成本、降级链、技能指针），现成框架没有；自研核心也就几百行反射 + 依赖探测。Dify/Coze 是确定性 DAG，不适合"目标明确、路径开放"的创意生产。

### Q12. "模型无关"怎么做到的？换 GPT 驱动要改什么？

**答**：平台侧零改动——指令都是 YAML/MD 文本，任何能读文件、执行命令的编码 Agent 都能驱动。Web 端 Agent 子系统换模型要改客户端工厂（`make_client`）和 content block 归一化层（`normalize_content`），循环逻辑不动。

### Q13. MD 技能和 prompt 有什么区别？为什么不直接写进 system prompt？

**答**：① 上下文预算——几十个技能全塞 system prompt 会爆；技能是**按需惰性加载**的。② 可维护性——技能是版本控制里的文档，改质量标准=改文档，可 review 可审计。③ 分层——Layer 2 讲"本项目怎么用"，Layer 3 讲"这个技术怎么用"，职责清晰。

### Q14. 几十个技能文件怎么塞进有限上下文？

**答**：三层指针树 + 惰性精读。注册表只返回轻量元数据（含 `agent_skills` 路径指针）；Agent 只在真正调用某工具前才读它指向的 Layer 3 技能全文。类比操作系统按需分页。Web Agent 子系统同理：system prompt 里技能目录只有"名字+一句话描述"，全文靠 `load_skill` 工具拉取。

### Q15. YAML 清单被谁消费？

**答**：双重读者。Agent 读语义（流程、质量门、审批点）；Python 读结构——`pipeline_loader.py` 加载校验、`checkpoint.py` 的 `get_pipeline_stages()` 取阶段顺序。一份清单同时是"给人/Agent 的文档"和"给代码的配置"。

### Q16. ⚠️ Agent 不遵守指令怎么办？

**答**：关键治理点都有**代码兜底**：① 产物不合规——Schema 校验抛 `CheckpointValidationError`；② 跳过审批——checkpoint 写入器发现门禁阶段没有 `human_approved=True` 直接抛 GATE VIOLATION；③ 乱花钱——cost tracker cap 模式拒绝执行。原则："创意交给 Agent，安全交给代码"。这是踩过坑的结论：光靠 prompt，Agent 真的会跳门禁。

### Q17. 这个架构的局限？

**答**（主动讲显得客观）：① 强依赖模型的指令遵循能力，弱模型效果打折——所以关键约束全有代码兜底；② 回合制交互吞吐受限，不适合无人值守大批量；③ 指令文件多了之后一致性维护成本上升，需要类似 lint 的文档治理。

### Q18. 阶段之间靠什么通信？上下文被截断会怎样？

**答**：只靠磁盘上的规范 JSON 产物 + checkpoint，不靠对话历史。上下文丢了，`get_next_stage()` 扫 checkpoint 就能恢复全部进度——这是刻意设计：**磁盘是唯一事实源**。

### Q19. 改成无人值守批量生产要改什么？

**答**：① 审批档位降到 auto_noncreative 或全自动 + 抽检；② 加任务队列和项目级锁（当前是单 Agent 单项目）；③ reviewer 自审升级为 VLM 自动打分做质量门；④ 预算治理从 per-project 升级到全局配额。

---

## 第二条 bullet：工具契约 + 注册表 + Selector

### Q20. BaseTool 契约有哪些关键字段？

**答**：分三组。**身份**：name/version/tier/capability（能力族）/provider/runtime（LOCAL/LOCAL_GPU/API/HYBRID）/stability/determinism（确定/带种子/随机）。**运维**：dependencies（声明式依赖）、input_schema/output_schema、fallback_tools（降级链）、agent_skills（Layer 3 指针）、resource_profile、retry_policy。**执行**：唯一必须实现 `execute(inputs) -> ToolResult`（success/data/artifacts/error/cost_usd/seed/model）。

### Q21. "自动发现"怎么实现？

**答**：注册表单例的 `discover()` 用 `pkgutil.walk_packages()` 递归 import `tools/` 包树，`inspect.getmembers` 反射找出所有具体的（非抽象、定义在本模块的）BaseTool 子类，实例化注册。新增工具=新建一个文件，零手工注册。

### Q22. 新接一个供应商的完整步骤？

**答**：在对应能力包下新建一个继承 BaseTool 的类，填契约字段（capability/provider/dependencies/fallback_tools/agent_skills），实现 execute()。然后什么都不用做：注册表自动发现、selector 自动纳入路由、契约测试自动覆盖。通常再补一个 Layer 3 技能文件写该供应商的 prompt 技巧。

### Q23. Selector 是干什么的？

**答**：能力级路由。tts/image/video 三个能力族各有一个 selector，上层只面对统一 schema，selector 负责选供应商、适配入参、失败换路。避免每个调用点都写"如果 ElevenLabs 不可用就换 Piper"这种逻辑。

### Q24. 声明式依赖检测怎么做？

**答**：dependencies 字段用前缀区分类型：`env:ELEVENLABS_API_KEY`（查环境变量）、`cmd:ffmpeg`（查二进制在不在 PATH）、`python:torch`（查包可否 import）。注册表据此**不运行工具就能判定可用性**，输出"X/Y 已配置"能力菜单和一分钟即可修复的 setup_offers。

### Q25. ⚠️ 反射扫描时怎么排除抽象基类和 import 进来的类？

**答**：两个检查——`inspect.isabstract(cls)` 排除抽象类；比较 `cls.__module__` 与当前扫描模块名，排除"from base_tool import BaseTool"这种被 import 进来的符号，只注册**定义在本模块**的具体子类。否则 BaseTool 自己和跨模块引用会被重复注册。

### Q26. Selector 选路策略的优先级？

**答**：显式用户偏好 > 可用性 > 多维评分排序（任务契合度、质量、可控性、可靠性、成本、延迟、音色连续性等）。用户指定了供应商就直接用；没指定就在可用集合里按评分选。

### Q27. 不同供应商入参 schema 不一样怎么适配？

**答**：selector 做透明转换——voice_id 命名、采样率参数等差异在 selector 内部映射，上层统一 schema。本质是**防腐层**（anti-corruption layer）模式。

### Q28. 降级链怎么设计？降级会通知用户吗？

**答**：fallback_tools 是有序列表，工具级失败沿链降级。但治理规则是**降级不能静默**：必须告知用户、获批、记 decision_log。尤其"动态视频降级成静态图 Ken Burns"这类实质改变交付物的降级，硬性禁止静默发生——引擎/供应商选择是用户批准过的创意决策。

### Q29. 为什么不用现成插件框架？

**答**：需求特殊——不只"注册和调用"，还要能力报告语义：可用性探测、成本、运行时类型、降级链、技能指针，汇总成 Agent 可消费的能力菜单。现成框架没这个语义，自研核心几百行（pkgutil 遍历 + inspect 反射 + 依赖探测），引入框架反而是负资产。

### Q30. ⚠️ 注册表单例多线程同时 discover() 会有问题吗？

**答**：诚实答——当前使用模式是进程启动后单次 discover，后续只读，实际没有竞态场景；如果要严格支持并发 discover，需要加锁 + 幂等注册（重复 import 是幂等的，Python 模块缓存保证）。能主动指出"读多写一"的使用模式说明真理解。

### Q31. ⚠️ Windows 编码的坑具体是什么？

**答**：注册表人读输出含 em-dash、弯引号等 Unicode 标点，Windows cp1252 终端 print 直接 UnicodeEncodeError 崩溃。解法：输出前递归遍历 JSON 结构，只对**字符串叶子**做 Unicode→ASCII 清洗（em-dash→"-"等），不动结构和键。另一个相关坑：Windows 下读 JSON Schema 文件必须显式 `encoding="utf-8"`，否则默认 cp1252 解码报错。

### Q32. ⚠️ selector 嵌套调用重复计费/上报怎么解决？

**答**：selector 的 execute 内部调 provider 的 execute，两层都被 `_instrument_execute` 装饰器包裹，会重复发事件、重复计费。解法：**thread-local 嵌套深度计数器**（`_EXECUTE_DEPTH`），进入 execute 时 +1、退出 -1，只在深度为 1（最外层）时上报。用 thread-local 而不是全局变量，是因为并行线程各自有独立深度，全局计数会互相污染。

### Q33. .env 怎么加载的？行内注释怎么处理？

**答**：`base_tool.py` 模块导入时自动 `_load_dotenv()`，手写解析器：区分带引号/不带引号两条路径——不带引号时 `KEY=val # note` 要把 `# note` 剥掉；引号内的 `#` 是值的一部分不能删。且**不覆盖已有环境变量**——保证无论工具怎么被 import，外部注入的配置优先。

### Q34. support_envelope() 和 provider_menu_summary() 的区别？

**答**：两档粒度。envelope 是全量能力报告，MB 级、机读/调试用；summary 是 KB 级人读汇总——每能力族"X/Y 已配置"、setup_offers、runtime_warnings。防止 Agent 把 firehose 直接倒进对话上下文。这本身就是上下文管理设计。

### Q35. 可复现性怎么保证？

**答**：契约声明 `determinism`（DETERMINISTIC/SEEDED/STOCHASTIC）；ToolResult 强制回传 seed 和 model，写进 asset_manifest——每个素材有完整溯源。回归测试用容差比较而非精确断言，因为 AIGC 输出天然随机。

---

## 第三条 bullet：Checkpoint 状态机 + 门禁 + 成本治理

### Q36. Checkpoint 里存什么？状态机几个状态？

**答**：存该阶段的状态、规范产物、审批标志、错误信息、metadata（如 partial_progress）。状态机：`pending → in_progress → (awaiting_human) → completed | failed`。文件位于 `projects/<id>/checkpoint_<stage>.json`，Backlot 看板只认 checkpoint 渲染。

### Q37. 断点续跑流程走一遍？

**答**：恢复时调 `get_next_stage()`——从流水线清单拿阶段顺序，扫描磁盘上已 completed 的 checkpoint，返回第一个未完成的阶段。因为阶段间只靠磁盘产物通信，进程死了、上下文丢了都能续，且不会重跑已完成的付费阶段。

### Q38. 为什么产物要过 JSON Schema 校验？

**答**：产物是下一阶段的输入契约。LLM 产出结构不稳定，不校验的话垃圾沿流水线传播，到 compose 才爆炸——那时钱已经烧了。快速失败把问题拦在最便宜的位置（garbage propagation 防御）。

### Q39. 预算治理三段式是哪三段？

**答**：`estimate(tool, op, $) → entry_id`（预估）→ `reserve(entry_id)`（锁定额度）→ `reconcile(entry_id, actual_$)`（实际花费冲销）。类比支付预授权/两阶段提交。

### Q40. "双重校验"是哪两重？

**答**：① checkpoint 结构过 `checkpoint.schema.json`；② 内嵌的规范产物过对应的 artifact schema（如 script.schema.json）。任一失败抛 `CheckpointValidationError`，checkpoint 不落盘。

### Q41. 校验失败会怎样？为什么快速失败？

**答**：抛异常、不写盘，错误文本返回给 Agent 让它修复重试（Web Agent 里 write_checkpoint 工具就是这么设计的——"validation errors guide the model"）。快速失败的经济学：script 阶段拦下垃圾成本≈0，compose 阶段才发现成本=全部素材生成费。

### Q42. GATE VIOLATION 是什么？为什么代码层强制？

**答**：`human_approval_default: true` 的阶段，没有 `human_approved=True` 就写 completed，写入器直接抛 GATE VIOLATION。为什么在代码层：实测光靠 prompt 约束，Agent 会"自己觉得没问题"就跳过审批。治理必须是物理防线，不是君子协定。这条也是"基础设施即治理"原则的代表。

### Q43. estimate→reserve→reconcile 为什么不直接调用后记账？

**答**：Agent 是自主决策的，事后记账等于放任它先花钱。预授权模式下：预算不足在 reserve 就拒绝，执行前拦截；实际花费和预估的偏差通过 reconcile 冲销回预算池。预算必须是一等公民，不是事后对账。

### Q44. observe / warn / cap 三档分别什么行为？

**答**：observe 只记录（开发调试）；warn 超支告警但放行（宽松生产）；cap 超预算直接拒绝执行（默认硬约束）。另有：总预算默认 $10、10% holdback 保留金、单次 >$0.50 需人工确认、首次使用任何付费工具需确认。每项目 cost_log.json 全程可审计。

### Q45. 阶段重跑时旧 checkpoint 怎么处理？

**答**：自动归档到 `projects/<id>/history/`，运行历史不丢。这和 decision_log 的 append-only 是同一哲学：**历史不可变，变更靠追加**。

### Q46. ⚠️ 修过的阶段顺序 bug 具体是什么？

**答**：早期 `get_pipeline_stages` 用 set 交集求"清单阶段 ∩ 已知阶段"，Python set 无序，导致断点续跑时阶段顺序漂移（比如 assets 排到 script 前面）。修复：从清单读**稳定列表**保序，外加确定性 fallback。教训：任何依赖顺序的地方绝不能经手 set。

### Q47. ⚠️ 两个进程同时写同一项目的 checkpoint 会怎样？

**答**：诚实答——当前设计是单 Agent 顺序驱动单项目，靠工作区隔离（per-project 目录），没有文件锁；并发写有竞态风险。已识别的演进方向：项目级锁或 checkpoint 换 SQLite 后端。主动说局限比硬编比较好。

### Q48. 成本预估从哪来？定价变了怎么办？

**答**：静态估价表（各工具声明成本模型），reconcile 用实际值冲销修正。局限：API 调价要手动更新；改进方向是接供应商实时定价 API。

### Q49. Schema 每次都读文件吗？

**答**：`@lru_cache` 缓存加载。追问 lru_cache 的坑要能接：参数必须可哈希、缓存常驻内存、测试时可能需要 cache_clear()。

### Q50. 审批策略三档？谁判定当前阶段停不停？

**答**：`guided`（默认，关键创意阶段停、机械阶段自动过）/ `manual_all`（每阶段停）/ `auto_noncreative`。判定依据是清单里每阶段的 `human_approval_default`，该值是 binding 的——Agent 不得重新判断，代码层门禁兜底。典型门禁阶段：proposal、script、scene_plan、assets（看板逐场景胶片审查）。

---

## 第四条 bullet：Web 端 Agent 执行子系统（重点，逐题过源码）

> 源码：`backlot/agent/harness.py`（循环+恢复+压缩，390 行）、`tools.py`（工具+权限，510 行）、`sessions.py`（会话+SSE+审批+持久化，325 行）、`prompts.py`（system prompt，78 行）。

### Q51. 这个子系统和"IDE Agent 驱动"是什么关系？

**答**：平台原本靠用户 IDE 里的编码助手驱动（零运行时 LLM）。这个子系统把同样的"驱动者"搬进浏览器：用户在 Backlot Studio 网页对话，后端自带模型调用跑同一套流水线契约。两者共存，驱动的是同一个平台。

### Q52. Agent 主循环走一遍？

**答**：`run_turn(session)`：每轮先查中断标志 → micro_compact + 超预算则 compact → 带重试调 `messages.create`（system + 全史 + 工具定义）→ 归一化 content → 处理 max_tokens 截断 → 追加 assistant 消息并推 SSE → 无 tool_use 则结束 turn → 有则逐个执行（confirm 模式下白名单工具先阻塞等审批）→ tool_result 打包成一条 user 消息回填 → 循环。stop_reason 为 end_turn 时自然退出。

### Q53. Agent 的工具和平台 57+ 工具是一回事吗？

**答**：不是。Agent 工具 13 个：通用（bash/read_file/write_file/edit_file/glob/grep）+ 领域（init_project/write_checkpoint/list_skills/load_skill）+ 元（todo_write/compact）。平台的 57+ 工具 Agent 通过 **bash 调注册表**间接使用——和外部编码助手驱动方式一致，这正是零侵入的体现。

### Q54. "移植开源内核"移植了什么、改造了什么？

**答**：移植（learn-claude-code s20 教学内核）：循环骨架、错误恢复阶梯、压缩策略、todo 验证逻辑。改造：① Web 化——FastAPI + SSE 事件流 + 线程隔离会话（原版是 CLI 单机）；② 审批门禁接到前端（原版是终端 y/n）；③ 领域工具 init_project/write_checkpoint/load_skill；④ JSONL 会话持久化 + 重启恢复；⑤ 与平台 checkpoint/看板体系零侵入打通；⑥ 领域化的压缩摘要 prompt 和 system prompt。

### Q55. 多级错误恢复有哪几级？

**答**：四级阶梯——① 429 限流：指数退避+抖动重试（最多 3 次）；② 529 过载：退避重试，**连续 2 次**过载且配置了 FALLBACK_MODEL_ID 则切 fallback 模型；③ max_tokens 截断：先把额度从 8k 升到 16k 重试，再截断则接受输出 + 发续写提示（最多续 2 次）；④ prompt-too-long：reactive_compact 压缩老历史后重试（只允许一次）。全部集中在 `with_retry` + 循环内的异常分类。

### Q56. 429 和 529 处理有什么不同？

**答**：429（限流）是"我的请求太快"——退避重试就好。529（overloaded）是"服务端撑不住"——重试可能一直失败，所以连续 2 次就切 fallback 模型（`RecoveryState.consecutive_529` 计数，成功一次即清零）。区别体现了对错误语义的理解：客户端问题 vs 服务端问题。

### Q57. ⚠️ 指数退避为什么要加抖动？上限为什么封顶？

**答**：抖动（`random.uniform(0, base*0.25)`）防惊群——多个客户端同时失败后若同步重试，会在同一时刻再次冲击服务端。封顶（32s）防止指数增长把等待拉到分钟级，用户体验不可接受。公式：`min(500ms * 2^attempt, 32s) + jitter`。

### Q58. max_tokens 截断怎么恢复？

**答**：两步。第一次：升额度（8000→16000）+ 丢弃截断输出重试（`has_escalated` 标志保证只升一次）。仍截断：接受这段输出入史，追加用户消息"Continue from the previous response. Do not repeat completed work."让模型续写，`recovery_count` 限最多 2 次。成功一轮后额度和标志复位。

### Q59. 续写为什么限 2 次？

**答**：防死循环——如果模型陷入"每次都写满截断"的状态，无限续写会烧 token 不收敛。2 次是"给足机会但设止损"的工程取舍；超限就把已有内容交给用户，人来决定下一步。

### Q60. 双层上下文压缩分别是什么？触发条件和代价？

**答**：**第一层 micro_compact**：每轮循环都跑、零成本——只保留最近 3 个 tool_result，更老的且超 200 字符的置换成占位符"[Earlier tool result compacted. Re-run the tool if needed.]"。**第二层 compact_history**：估算全史超过 360,000 字符（约 90k token）才触发，花一次模型调用把全史总结成一条摘要消息替换历史。先便宜后昂贵，两层递进。

### Q61. micro_compact 把老结果删了，信息不就丢了？

**答**：三点：① 不是删，是置换成"需要就重跑工具"的占位符——工具是可重入的（read_file 再读一次即可）；② 磁盘才是事实源（checkpoint/产物都在盘上），对话里的工具输出本来就是缓存；③ 本仓库工具输出特别大（注册表 dump、渲染日志），留着最近 3 个足够支撑当前推理。

### Q62. 摘要压缩的 prompt 要求保留什么？为什么？

**答**：明确列举：当前目标、所选 pipeline 和 project id、供应商/模型决策、已完成阶段和 checkpoint、已生成素材路径、待审批项、用户约束。这些是**续跑必需的领域状态**——丢了 project id 或供应商决策，Agent 会重新初始化项目或换供应商，直接违反治理契约。通用摘要 prompt 做不到这点，这是领域化改造之一。

### Q63. ⚠️ reactive_compact 为什么不能把 tool_use / tool_result 切开？

**答**：Anthropic API 硬约束——assistant 消息里的每个 tool_use 块必须在下一条 user 消息里有对应 tool_result，否则 400 报错。所以切分点从"最后 5 条"往前回退：如果切点落在含 tool_result 的 user 消息上，就再往前挪一条，直到切点干净（`harness.py` L245-254 的 while 循环）。这是只有真踩过 API 报错的人才会写的防御。

### Q64. 上下文大小怎么估算？为什么用字符不用 token？

**答**：`len(json.dumps(messages))` 字符数，按 ~4 字符/token 粗估，上限 360k 字符。不用精确 token 计数因为：要么本地跑 tokenizer（加依赖加延迟），要么调 API count_tokens（加网络调用）。压缩阈值不需要精确——留足余量的粗估在工程上够用，这是准确性换简单性的取舍。

### Q65. 主动 compact 和 reactive compact 的区别？

**答**：三个触发路径：① 循环每轮检查字符预算超限→ compact_history（全史换摘要）；② 模型自己调 `compact` 工具（在循环里被拦截处理，不进 dispatch 表）；③ 收到 prompt-too-long API 错误 → reactive_compact（保留最近尾巴、只总结更早的部分），且 `has_attempted_reactive_compact` 保证一个 turn 只兜底一次，防止压缩无效时死循环。

### Q66. 会话隔离怎么做？两个用户互相影响吗？

**答**：每个 Session 对象独立持有消息历史、事件列表、todo、interrupt 标志、锁；一个 turn 跑在该会话专属的 daemon 线程上，`post_message` 时若线程还活着抛 SessionBusyError（一个会话同时只有一个 turn）。会话之间无共享可变状态，互不影响。SessionManager 用锁保护会话字典，懒加载时从磁盘恢复历史会话。

### Q67. SSE 是什么？为什么不用 WebSocket？

**答**：Server-Sent Events，服务器→浏览器单向推送。选它因为：事件流本来就是单向的（用户输入走普通 POST）；SSE 基于普通 HTTP、自带断线重连、实现比 WebSocket 简单得多。实现上是长轮询式 `wait_events(after_seq, timeout)`：事件带单调递增 seq，客户端带上次 seq 来取增量，没有新事件就在 Condition 上等待，新事件 notify_all 唤醒。断线后凭 seq 补拉，不丢事件。

### Q68. 审批门禁怎么实现？Agent 线程等审批时什么状态？

**答**：confirm 模式下命中 CONFIRM_TOOLS（bash/write_file/edit_file）时，循环调 `session.request_approval()`：置 `_pending_approval`、状态转 awaiting_approval、发 approval_request 事件，然后 Agent 线程**阻塞在 Condition 循环上**（每秒醒一次查决定/中断/超时，超时上限 24 小时——人工门可以合法地等很久）。前端 POST 审批结果 → `resolve_approval()` 写决定并 notify。拒绝时给模型回"[Denied by user. Ask how to proceed instead of retrying.]"——引导模型改问而不是硬重试。

### Q69. 会话持久化为什么用 append-only JSONL 不用数据库？

**答**：① 单机单写者场景，数据库是过度设计；② 追加写天然抗损坏——坏掉的只会是最后一行，load 时逐行 try/except 跳过坏行；③ 可直接 tail -f 调试；④ 与平台"磁盘即事实源"哲学一致。记录分三类：meta（标题/权限模式）、msg（模型消息）、ev（UI 事件）。特例：压缩把历史**替换**了，追加语义失效，此时检测到摘要头就整文件重写（`_rewrite_file`）。

### Q70. 断线/重启后怎么恢复会话？

**答**：启动时 SessionManager 扫 `.studio/sessions/*.jsonl` 逐行重放：meta 恢复元信息、msg 恢复模型历史、ev 恢复事件流（顺带恢复 todos 和 project_id）。**诚实恢复**：如果最后一个事件不是 turn_done/error/idle，说明重启杀死了进行中的 turn，主动补一条 error 事件"Server restarted mid-turn. Send a message to continue."——不假装什么都没发生。

### Q71. ⚠️ system prompt 里放了什么？为什么这么少？

**答**：四段：身份（"你是 OpenMontage studio agent，用户在 Web 工作台看着你"）、**契约指针**（BINDING CONTRACT：首个请求前必须 read_file("AGENT_GUIDE.md")，外加几条不可协商项——生产必须走 pipeline、必须用 init_project/write_checkpoint 原生工具、门禁阶段写 awaiting_human 后必须结束回合等）、环境（repo 路径/shell/Python/时间，Windows 下附 PowerShell 注意事项）、技能目录（只有名字+一句话，全文靠 load_skill）。小的原因：惰性加载哲学 + **规则放在可审计的仓库文档里**，改治理规则=改 AGENT_GUIDE.md，prompt 不用动，且外部 IDE Agent 和 Web Agent 遵守同一份契约。

### Q72. ⚠️ MODEL_ID=mock 是干什么的？mock 客户端怎么设计？

**答**：无 API key 验证全链路。MockClient 是脚本化两步：第一次调用（最后一条消息不是 tool_result）返回一个 bash tool_use（`echo mock-harness-ok`）；第二次（收到 tool_result）返回收尾文本 + end_turn。这样一次对话就穿过了 web→loop→tool 执行→SSE→JSONL 持久化的每一层。它也是 E2E 测试的基础——CI 不需要密钥。

### Q73. "零侵入集成"具体指什么？

**答**：Agent 子系统对平台**只调用不修改**：init_project/write_checkpoint 是 import `lib.checkpoint` 的既有函数封装成工具；57+ 平台工具通过 bash 走注册表；不改 tools/、lib/ 任何一行。收益：平台可独立演进、Agent 子系统可整体摘除、外部 IDE Agent 和 Web Agent 走完全相同的契约（AGENT_GUIDE.md + checkpoint 协议）。

### Q74. 用户中途想打断 Agent 怎么办？

**答**：interrupt() 置 threading.Event 并 notify。检查点有四处：循环每轮开头、每个工具执行前（后续 tool_use 直接回"[Interrupted by user before execution]"）、审批等待循环里、bash 执行中——bash 用 Popen+poll 而非 subprocess.run，每 0.5s 查 cancel_check，命中就 `_kill_tree` 杀整个进程树（Windows 用 taskkill /T /F，Unix 用 killpg）——因为渲染会派生 node/ffmpeg 子进程树，只杀父进程会留孤儿。

### Q75. 为什么是非流式调用？取舍是什么？

**答**：诚实答——用的是非流式 `messages.create`，SSE 推的是"消息级/工具调用级"事件，不是 token 流。取舍：实现简单、消息归一化和持久化逻辑直白；代价是长回复用户要等整段。对看板场景（用户主要看工具调用进度和审批请求）粒度够用；token 级流式是明确的改进方向。**别吹成流式输出，一问细节就穿帮。**

### Q76. 模型一次返回多个 tool_use 怎么处理？能并行吗？

**答**：当前按序串行执行，全部结果打包成一条 user 消息回填（API 要求所有 tool_result 一起回）。可以并行化（线程池跑独立工具），但要处理：结果顺序对齐 tool_use_id、审批门在并行下的交互设计、bash 类工具的资源竞争。串行是简单性优先的选择。

### Q77. 支持 OpenAI 模型要改哪些地方？

**答**：适配点集中在三处：① `make_client()` 工厂加分支；② `normalize_content()`——OpenAI 的 tool_calls 格式和 Anthropic content blocks 不同，归一化到统一 dict 结构（这层本来就存在，正是为此设计）；③ 工具定义格式转换（input_schema → OpenAI function 格式）。循环、压缩、恢复逻辑全部不动。另外 ANTHROPIC_BASE_URL 已支持兼容网关，很多中转站可以零代码接入。

---

## 第五条 bullet：结果数字（验证真实性）

### Q78. "数天降至小时级"怎么测的？

**答**：基线是人工制作同类 60-90 秒讲解视频的典型周期（文案+配音+找素材+剪辑，1-3 天）；平台跑 animated-explainer 全流程（含人工审批等待外的机器时间）在小时级。诚实口径：这是典型场景对比，不是严格 A/B 基准。

### Q79. "$2 一条"的成本构成？哪个环节最贵？

**答**：视频生成 API 最贵（按秒计费），其次图像和 TTS；音乐生成和合成（本地 FFmpeg/Remotion）接近零。$2 是 cost_tracker 预算约束下的典型值——不是"平均花了 $2"，而是"预算治理把它压在 $2 内"（cap 模式 + $10 总预算 + 10% holdback + $0.50 单次审批线），口径来自 cost_log.json。

### Q80. 12 条流水线都是什么？你跑通过哪几条？

**答**：animated-explainer、cinematic、animation、screen-demo、hybrid、avatar-spokesperson（production 级）+ talking-head、clip-factory、podcast-repurpose、localization-dub、character-animation（beta）+ framework-smoke（测试用）。**按你实际情况回答跑过哪几条**——建议至少真跑过 animated-explainer，能讲出每个阶段发生了什么。

### Q81. ⚠️ 生成质量怎么评估？

**答**：四层——① 每阶段 reviewer 自审（按清单 review_focus，发现分 critical/suggestion/nitpick，critical 必须修复，最多 2 轮防止无限自审）；② 关键阶段人工审批（assets 阶段在看板逐场景胶片审查）；③ QA 集成测试调真实 API 检查产出；④ 黄金场景容差回放防回归——AIGC 输出随机，用容差/结构断言而非精确断言。

---

## 第六层：基础知识延伸题

### Q82. ABC 和 Protocol 的区别？为什么契约用 ABC + dataclass？

**答**：ABC 是名义子类型（必须显式继承，实例化时检查抽象方法），Protocol 是结构子类型（鸭子类型+静态检查）。选 ABC 因为工具体系需要**强制继承**——注册表靠 `issubclass(cls, BaseTool)` 反射发现，且要继承 execute 的 instrument 装饰、.env 加载等公共行为；Protocol 发现不了"谁实现了协议"。dataclass 用于契约数据（ResourceProfile、ToolResult）：免样板、类型清晰。

### Q83. @lru_cache 的原理和坑？

**答**：哈希参数做 key 的字典缓存 + LRU 淘汰。坑：① 参数必须可哈希（list/dict 不行）；② 缓存常驻进程内存，缓存大对象要设 maxsize；③ 实例方法上用会把 self 也当 key，对象永不释放；④ 测试间需要 cache_clear()。项目里用在 schema 加载——文件不变、参数是路径字符串，是理想场景。

### Q84. thread-local 的原理？什么场景必须用？

**答**：`threading.local()` 为每个线程提供独立的属性副本，本质是以线程 id 为键的存储。必须用的场景：跨函数传递"当前线程的上下文"又不能用全局变量（会被其他线程污染）。项目实例：`_EXECUTE_DEPTH` 嵌套深度计数——两个会话线程各自跑 selector→provider，全局计数会把对方的深度加上去，thread-local 各算各的。

### Q85. 为什么改了 Python 代码要重启服务？

**答**：Python 进程 import 后模块驻留内存，磁盘上的改动不影响已加载的字节码。开发期可用 uvicorn --reload 之类的文件监控自动重启；生产环境就是显式重启。这也是本项目的实际运维约束（改 backlot/agent 代码必须重启 studio 进程）。

### Q86. JSON Schema 的 $ref / required / additionalProperties？

**答**：$ref 引用复用子 schema（跨文件用 URI）；required 声明必填键列表；additionalProperties: false 禁止未声明的键——对 LLM 产物校验特别有用，能拦住模型自由发挥多塞字段。追问 draft 版本差异了解即可（项目用 jsonschema 库默认 draft）。

### Q87. SSE 的重连机制？

**答**：标准 SSE 里浏览器 EventSource 断线自动重连，带 Last-Event-ID 头，服务端据此补发。本项目是长轮询变体：事件带单调 seq，客户端带 after_seq 拉增量——语义等价（凭位点续传），实现更简单且天然支持"重放最近 2000 条"。

### Q88. 指数退避为什么封顶？

**答**：见 Q57。补充一句通用性：AWS 等的标准做法就是 capped exponential backoff with jitter；不封顶则第 10 次重试要等 8 分钟，还不如快速失败交给上层。

### Q89. LLM 的 tool use 底层怎么工作？stop_reason 有哪几种？

**答**：请求带工具的 JSON Schema 定义；模型输出结构化 tool_use 块（name+input），stop_reason="tool_use"；调用方执行后以 tool_result 块回填再次请求；模型看到结果继续推理直到 stop_reason="end_turn"。常见 stop_reason：end_turn / tool_use / max_tokens / stop_sequence。本项目对 tool_use 和 max_tokens 各有专门处理路径。

### Q90. ReAct 模式是什么？你们的循环和它什么关系？

**答**：ReAct = Reasoning + Acting 交替：思考→行动→观察→再思考。我们的循环就是工程化的 ReAct：模型文本是 reasoning，tool_use 是 acting，tool_result 是 observation。区别是不用显式的 "Thought:" prompt 格式——现代模型的原生 tool use 已内化这个模式，工程重心转移到恢复、压缩、治理这些"循环外"的可靠性问题。

### Q91. 上下文窗口 / token 计费 / prompt caching？

**答**：窗口=单次请求可见的最大 token 数，超了报 prompt-too-long（我们有 reactive_compact 兜底）；计费按输入+输出 token，输入通常便宜数倍——所以全史重发的循环模式下压缩直接省钱；prompt caching 把重复前缀（system prompt、工具定义）缓存计费打折，我们这种"每轮重发全史"的结构是 caching 的理想受益者，是明确的优化方向。

---

## 第七层：开放题 / 压力题

### Q92. 重新做你会改什么？

**答**：① 指令文件加 lint（技能引用的工具名/字段是否存在，防文档腐烂）；② cost tracker 接实时定价 API；③ checkpoint 可选 SQLite 后端支持并发锁；④ 评测加 VLM 自动打分（画面-脚本一致性）减人审；⑤ Agent 子系统加 token 级流式输出和 prompt caching。

### Q93. 和 Coze / Dify 的本质区别？

**答**：它们是"人拖节点、引擎执行"的确定性 DAG；OpenMontage 是"Agent 读指令、自主决策"的柔性流程——阶段内怎么做、用哪家供应商、要不要换路，都是 Agent 现场决策，DAG 只固定阶段骨架和治理点。适合创意生产这种"目标明确、路径开放"的任务；换成报销审批这类确定性流程，Dify 模式反而更对。

### Q94. 和 Claude Code / Cursor 的 Agent 什么区别？

**答**：通用编码 Agent vs 领域生产 Agent。同：循环骨架、工具调用、上下文管理。异：① 领域工具和硬契约（checkpoint 协议、pipeline 强制）；② 治理层（审批门禁、预算 cap、决策日志）——通用 Agent 没有"这一步要花钱所以必须先获批"的概念；③ 与看板/产物体系深度绑定。事实上我们的平台设计目标之一就是让 Claude Code 这类通用 Agent 能直接驱动它——AGENT_GUIDE.md 就是给它们读的。

### Q95. ⚠️ 哪些是你写的，哪些是开源/别人写的？

**答**：分层诚实回答——"架构范式是团队共同定的；工具契约/注册表/checkpoint/成本治理这组基础设施是我主要负责的；Agent 子系统的内核循环移植自开源教学项目 learn-claude-code，我做的是 Web 化改造和平台集成（SSE、会话隔离、审批门禁、JSONL 持久化、领域工具、零侵入接入）；各供应商 SDK 和渲染引擎（Remotion/HyperFrames/FFmpeg）是第三方。" 这个答案和源码注释完全对得上（harness.py 头部就写着 ported from s20），经得起翻代码。

### Q96. 最不满意的设计？

**答**：备一个真实的，例如："上下文压缩用字符数粗估而非精确 token 计数——360k 字符的阈值对不同语言混排的内容误差不小，中文场景下实际 token 比 4:1 估得多，可能压缩偏晚。改进是接 count_tokens API 或本地 tokenizer。" 小而具体的不满意比"没什么不满意"可信得多。

### Q97. 最难 debug 的问题？

**答**：备两个能讲出定位过程的——① thread-local 嵌套计费：现象是成本日志翻倍、看板事件重复，先怀疑重复调用，加日志发现是 selector 和 provider 两层 execute 都在上报，全局计数器修不掉（并行会话互相污染），最终 thread-local 深度计数；② set 无序阶段漂移：断点续跑偶发跳阶段，难在**偶发**（set 顺序和哈希种子相关），最终定位到交集操作，改稳定列表。

### Q98. 多用户高并发怎么演进？

**答**：分层——① 会话层：线程改进程/容器隔离，加会话队列；② 状态层：checkpoint/cost_log 上项目级锁或 SQLite（WAL 并发读）；③ 生成层：付费 API 调用加全局速率限制和配额池；④ 渲染层：Remotion/FFmpeg 是 CPU 密集，独立 worker 池 + 任务队列。当前单机单写者的设计在这些点上都有明确的升级路径。

### Q99. Agent 能执行 bash，怎么防它删库？

**答**：现有防线：① CONFIRM_TOOLS 审批门禁——confirm 模式下 bash/写文件必须人工放行；② 文件工具 safe_path 强制路径不能逃出仓库根；③ bash 超时上限 + 进程树查杀；④ 会话可随时打断。诚实说局限：auto 模式下 bash 是特权的（刻意为之——渲染和注册表都靠它），真正的纵深防御要容器沙箱/只读挂载/命令白名单，是生产化的必做项。

### Q100. 这个项目对你最大的成长？

**答**：真诚作答，参考方向："对'Agent 工程'的理解从调 prompt 上升到系统设计——可靠性（恢复阶梯）、经济性（预算治理和上下文压缩本质都是成本控制）、可治理性（软约束必须有硬兜底）。以及一个反直觉的认知：Agent 系统里最值钱的代码不是聪明的部分，而是兜底的部分。"

---

## 附录：备考优先级与源码清单

| 优先级 | 内容 | 动作 |
|---|---|---|
| 🔴 露馅检测题 | Q6/25/30/31/32/46/47/57/63/71/72/81/95 | 逐题对照源码过，能现场翻代码指出位置 |
| 🟠 最高频主题 | 第四条 bullet 全部（Q51-77） | coding agent 是当前面试最热话题，逐行过 harness.py |
| 🟡 必须背熟 | 第〇层 + 各 bullet 浅层题 | 决定第一印象，脱口而出 |
| 🟢 理解思路 | 第六、七层 | 现场组织语言即可 |

**源码清单（面试前过一遍）：**

| 文件 | 重点 |
|---|---|
| `backlot/agent/harness.py`（390 行） | 逐行过：循环、RecoveryState、with_retry、三种压缩、审批分支 |
| `backlot/agent/sessions.py`（325 行） | Session 线程模型、wait_events、request_approval、JSONL load/重写 |
| `backlot/agent/tools.py`（510 行） | safe_path、run_bash 的 Popen+cancel_check、CONFIRM_TOOLS、scan_skills |
| `backlot/agent/prompts.py`（78 行） | 四段式 system prompt、BINDING CONTRACT 条款 |
| `tools/base_tool.py` | 契约字段、_load_dotenv、_instrument_execute、_EXECUTE_DEPTH |
| `tools/tool_registry.py` | discover 反射、依赖探测、provider_menu_summary、Unicode 清洗 |
| `lib/checkpoint.py` | 双重校验、get_next_stage、GATE VIOLATION、history 归档 |
| `tools/cost_tracker.py` | estimate/reserve/reconcile、三档模式、holdback |

**面试前必做的两个 demo：**
1. `MODEL_ID=mock` 启动 studio，走一遍对话→工具调用→审批→SSE 的链路（含 confirm 模式演示审批弹窗）。
2. 真跑一条 animated-explainer 流水线，保留完整 `projects/<id>/` 产物目录备查。
