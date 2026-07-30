# Backlot 技术全景文档

> 面向工程师的完整技术参考：全部 API 端点、每个 API 的内部执行链
> （精确到 `文件::方法`）、SSE 实时推送机制、缓存与安全设计、前端架构。
>
> 文中的调用链均经过源码静态走读核实；请求/响应数据来自 Playwright E2E
> 实测追踪（`scratch/e2e-report/api_trace.json`，由
> `tests/e2e/test_backlot_ui_journey.py` 生成，共 88 条真实请求）。
> 非技术读者请阅读姊妹篇：[Backlot 用户旅程指南](./backlot-用户旅程指南.md)。

---

## 1. 架构总览

Backlot 是 OpenMontage 的观察面板：**文件系统是唯一事实源（single source of
truth）**，服务端不持有生产状态，所有 board 数据都在请求时从 `projects/`
目录只读派生。

```mermaid
flowchart LR
    subgraph 磁盘
        P[projects/&lt;id&gt;/<br/>checkpoint_*.json<br/>artifacts/ · assets/<br/>events.jsonl · renders/]
        S[.studio/sessions/*.jsonl]
    end
    subgraph "backlot/server.py (FastAPI)"
        W[watchfiles.awatch<br/>_watch_projects]
        HUB[ChangeHub<br/>publish/subscribe]
        REST[REST 路由<br/>/api/*  /thumb  /media]
        SSE[SSE 路由<br/>*/events]
    end
    subgraph "浏览器 (backlot/ui/)"
        LIB[library.js /]
        BRD[board.js /p/id]
        PRV[preview.js /preview/id]
        STU[studio.js /studio]
    end
    AGENT[agent/sessions.py<br/>agent/harness.py<br/>agent/tools.py]

    P -- 文件变更 --> W --> HUB --> SSE -- EventSource --> LIB & BRD
    P -- 只读派生 state.py --> REST -- fetch --> LIB & BRD & PRV
    S <--> AGENT <--> REST & SSE
    STU -- fetch/EventSource --> REST & SSE
```

核心模块：

| 模块 | 文件 | 职责 |
|---|---|---|
| Web 层 | `backlot/server.py` | FastAPI 应用、全部路由、SSE、缩略图、静态资源 |
| 状态派生 | `backlot/state.py` | 从磁盘只读派生 BoardState（never block, never break） |
| 会话管理 | `backlot/agent/sessions.py` | Studio 会话生命周期、事件流、JSONL 持久化 |
| Agent 循环 | `backlot/agent/harness.py` | Anthropic Agent 主循环、错误恢复、上下文压缩 |
| CLI | `backlot/__main__.py` | `python -m backlot open/serve/studio` |
| 前端 | `backlot/ui/*.js` | 无框架原生 ES Modules，4 个页面 |

---

## 2. API 端点全集

E2E 实测覆盖状态取自 `api_trace.json` 的 `endpoint_coverage`。

| # | 方法 | 路径 | 处理函数（server.py 内） | 实测 |
|---|---|---|---|---|
| 1 | GET | `/api/health` | `health` | ✅ 200 |
| 2 | GET | `/api/projects` | `projects` | ✅ 200 ×3 |
| 3 | GET | `/api/project/{id}/state` | `project_state` | ✅ 200 ×7 |
| 4 | GET | `/api/project/{id}/compositions` | `project_compositions` | ✅ 200 ×8 |
| 5 | GET | `/api/project/{id}/events` | `project_events`（SSE） | ✅ ×3 |
| 6 | GET | `/api/library/events` | `library_events`（SSE） | ✅ |
| 7 | GET | `/api/chat/sessions` | `chat_sessions` | ✅ 200 ×3 |
| 8 | POST | `/api/chat/sessions` | `chat_create` | ✅ 200 |
| 9 | GET | `/api/chat/{sid}` | `chat_summary` | ✅ 200/404 |
| 10 | DELETE | `/api/chat/{sid}` | `chat_delete` | ✅ 200 |
| 11 | POST | `/api/chat/{sid}/message` | `chat_message` | 静态走读 |
| 12 | POST | `/api/chat/{sid}/approve` | `chat_approve` | 静态走读 |
| 13 | POST | `/api/chat/{sid}/interrupt` | `chat_interrupt` | 静态走读 |
| 14 | GET | `/api/chat/{sid}/events?after=N` | `chat_events`（SSE） | ✅ |
| 15 | GET | `/thumb/{id}/{path}?w=640` | `thumb` | ✅ 404* |
| 16 | GET | `/media/{id}/{path}` | `media` | ✅ 200/206 |
| 17 | GET | `/` | `library_page` | ✅ 200 |
| 18 | GET | `/p/{id}` | `board_page` | ✅ 200 ×3 |
| 19 | GET | `/p/{path:path}` | `board_page_path` | 静态走读 |
| 20 | GET | `/preview/{id}` | `preview_page` | ✅ 200 |
| 21 | GET | `/studio` | `studio_page` | ✅ 200 ×2 |
| 22 | GET | `/studio/{sid}` | `studio_session_page` | 静态走读 |
| 23 | GET | `/ui/*` | `StaticFiles` 挂载 | ✅ 200/304 |

> \* 实测环境无 ffmpeg，`/thumb/galaxy-explainer/galaxy_explainer.mp4` 返回
> 404（`_thumbnail_for` 抽帧失败 → 视频类源**故意不回退原始字节**，见 §5.3），
> 前端 `onerror` 隐藏 `<img>` 显示占位——这是设计内的优雅降级。
> 11/12/13 需要真实 LLM 轮次，为零成本原则未在 E2E 中触发，但其调用链与
> 14 号共享同一 Session 对象，已静态核实。

---

## 3. 状态查询 API 内部执行链

### 3.1 `GET /api/projects` — 项目摘要列表（带缓存）

```mermaid
sequenceDiagram
    participant B as 浏览器 library.js
    participant R as server.py::projects
    participant C as _summary_cache (dict)
    participant ST as state.py

    B->>R: GET /api/projects
    R->>R: _cached_summaries()
    loop 每个 projects/ 子目录（跳过 _ . 前缀）
        R->>C: _summary_cache.get(id)
        alt 缓存命中
            C-->>R: 摘要 dict
        else 未命中
            R->>ST: summarize_project(dir)
            ST->>ST: load_board_state(dir) → 提取轻量字段
            ST-->>R: {project_id,title,active_stage,awaiting_human,...}
            R->>C: 写入缓存
        end
    end
    R-->>B: JSON list
```

- 缓存失效唯一入口：`_invalidate_summary(project_id)`，由文件监视器在项目
  有变更时调用（见 §4）。因此 `/api/projects` 在项目静止时是 O(1) 字典读取。
- `summarize_project` 内部完整跑一次 `load_board_state` 再裁剪，保证摘要与
  详情永远一致。
- 单项目摘要失败不会拖垮列表：异常被捕获，降级为
  `{project_id, title, error: true}` 条目。

实测响应结构（`api_trace.json > response_shapes`）：

```json
[{ "project_id": "…", "title": "…", "pipeline_type": "animated-explainer",
   "live": true, "active_stage": "script", "awaiting_human": true,
   "stage_states": ["list[8]"], "completed_count": 1,
   "render_count": 0, "scene_count": 0, "poster": null, "last_activity": 1785234007.47 }]
```

### 3.2 `GET /api/project/{id}/state` — 完整看板状态

```mermaid
sequenceDiagram
    participant B as 浏览器 board.js
    participant R as server.py::project_state
    participant ST as state.py::load_board_state

    B->>R: GET /api/project/{id}/state
    R->>R: _safe_project_dir(id)  合法性+存在性校验
    R->>ST: load_board_state(project_dir)
    ST->>ST: ① _read_json(project.json) 项目标记
    ST->>ST: ② _collect_checkpoints  glob checkpoint_*.json
    ST->>ST: ③ _collect_history  history/ 归档版本计数
    ST->>ST: ④ _load_pipeline_meta  流水线阶段定义
    ST->>ST: ⑤ _collect_artifacts  11 类工件文件 + checkpoint 内嵌回填
    ST->>ST: ⑥ _build_storyboard  scene_plan × script × asset_manifest 联接
    ST->>ST: ⑦ _scan_media  renders/ snapshots/ music 扫描
    ST->>ST: ⑧ lib.events.read_events  events.jsonl 尾部
    ST->>ST: ⑨ _find_poster / _last_activity / stall 检测(>10min)
    ST-->>R: BoardState dict（纯数据，无异常外泄）
    R-->>B: JSON
```

`load_board_state` 的契约是 **never raises**：任何单个文件损坏（JSON 解析
失败、编码错误）都被 `_read_json` 吞掉并跳过对应区块，页面照常渲染其余部分。

### 3.3 `GET /api/project/{id}/compositions` — HyperFrames 合成发现

`server.py::project_compositions → _scan_compositions(project_dir)`：

- 两级深度 glob：`*/hyperframes.json` + `*/*/hyperframes.json`
- 必须同目录存在 `index.html` 才算有效合成
- 解析 manifest 提取 `name/duration/fps/resolution`；`audio.src` 按
  manifest 相对路径解析后再校验 `is_relative_to(project_dir)`（防逃逸）
  并转成项目相对路径，供播放器直接走 `/media/`
- manifest 损坏不报错——条目仍返回（无元数据），预览器可兜底

实测：`blackhole-explainer-01` 返回
`[{path:"blackhole-composition", name:"blackhole-explainer", duration:28.5, fps:30, audio:"assets/narration_full.mp3"}]`。

---

## 4. SSE 实时推送机制（核心链路）

### 4.1 完整链路时序

```mermaid
sequenceDiagram
    participant FS as 磁盘 projects/
    participant W as _watch_projects<br/>(watchfiles.awatch, step=400ms)
    participant HUB as ChangeHub
    participant SSE as project_events / library_events
    participant ES as 浏览器 EventSource<br/>(lib.js::subscribe)
    participant UI as board.js::refresh

    Note over ES,SSE: 页面加载即建立长连接<br/>先收到 {"type":"hello"}
    FS->>W: checkpoint_script.json 写入
    W->>W: _project_of_change(path)<br/>归一化→项目id（噪声目录过滤）
    W->>W: _invalidate_summary(pid)  摘要缓存失效
    W->>HUB: hub.publish(pid)
    HUB->>SSE: 逐个订阅者 queue.put(pid)<br/>（按 project_id 过滤）
    SSE->>SSE: 排空队列合并突发（burst coalesce）
    SSE-->>ES: data: {"type":"change","project_id":…}
    ES->>ES: debounce 250ms（clearTimeout+setTimeout）
    ES->>UI: onChange()
    UI->>UI: 并发重拉 state + compositions → 全量重渲染
```

### 4.2 各环节实现细节

**文件监视 `server.py::_watch_projects`**
- `watchfiles.awatch(PROJECTS_DIR, recursive=True, step=400)`：400ms 一批
- watchfiles 未安装时静默返回——看板退化为手动刷新，不崩
- `_project_of_change`：`normcase/normpath` 归一化（Windows 大小写/分隔符），
  路径前缀必须在 projects 根下；`_IGNORE_PARTS`
  （`node_modules/.git/__pycache__/.cache`）任意一段命中即忽略；
  首段目录名即项目 id
- 一批变更去重成 `touched` 集合后，逐项目先 `_invalidate_summary` 再 `publish`

**扇出中心 `server.py::ChangeHub`**
- `subscribe(project_id=None)` 返回 `asyncio.Queue`；`None` 表示订阅全部
  项目（素材库页用）；`publish(pid)` 把 pid 投给匹配的订阅者
- 每个 SSE 连接一个队列，断开时 `finally: hub.unsubscribe(q)` 防泄漏

**SSE 生成器 `project_events` / `library_events` / `chat_events`**
- 消息格式 `_sse(payload)` = `data: {json}\n\n`；响应头
  `Cache-Control: no-cache` + `X-Accel-Buffering: no`（反向代理不缓冲）
- 队列 15 秒（`SSE_HEARTBEAT_SECONDS`）超时无消息则发
  `{"type":"heartbeat"}` 保活
- 取到一条 change 后先 `while not q.empty(): get_nowait()` 排空——
  同一突发只推一条 change（服务端合并 + 客户端 debounce 双重防抖）
- 每轮循环检查 `request.is_disconnected()`，客户端关闭即退出

**浏览器端 `ui/lib.js::subscribe(url, onChange)`**
- 只认 `type === "change"`（hello/heartbeat 直接丢弃）
- `clearTimeout + setTimeout(onChange, 250)`：一次突发内的多条 change
  合并为一次 refresh
- `source.onerror = () => {}`：**故意空实现**——EventSource 规范自带
  指数退避自动重连，服务器重启后连接自动恢复，无需手写重连

### 4.3 E2E 实测验证

`test_03_live_update` 全程不操作浏览器，仅向
`projects/e2e-live-demo/` 写 checkpoint 文件：

| 磁盘动作 | 页面自发变化（截图） |
|---|---|
| 写 `checkpoint_script.json` status=`in_progress` | `.stage.active` 出现，状态灯变 LIVE（`03-live/02-after-script-in-progress.png`） |
| 改写为 `awaiting_human` + 内嵌 script 工件 | `.approval-review` 审批门渲染，slate 显示 AWAITING（`03-live/04-after-awaiting-human.png`） |

两次变化均在 `wait_for_selector(timeout=20s)` 内到达，实际耗时约 1 秒
（watchfiles 400ms 批 + debounce 250ms + fetch/render）。

---

## 5. 媒体与安全

### 5.1 路径安全 `server.py::_safe_project_dir`

所有携带 `project_id` 的路由（state/compositions/events/thumb/media/preview）
共享此校验：

1. `project_id` 含 `/ \ :` 或为 `. ..` → **400**
   （`:` 专门拦 Windows 盘符相对路径 `C:`，`PROJECTS_DIR / "C:"` 会坍缩回
   PROJECTS_DIR 自身）
2. 目录不存在 → **404**

`thumb`/`media` 在此之上做**第二层**校验：
`(project_dir / file_path).resolve().relative_to(project_dir.resolve())`
失败 → **403 path escapes project**。双层设计确保 `../` 与符号链接均无法逃逸。

### 5.2 `GET /media/{id}/{path}` — 原始媒体

`server.py::media` → FastAPI `FileResponse`，原生支持 HTTP Range。
实测佐证：`galaxy_explainer.mp4` 与 `narration_full.mp3` 均返回 **206
Partial Content**（浏览器 `<video>/<audio>` 分段拉流）。

### 5.3 `GET /thumb/{id}/{path}?w=` — 缩略图（磁盘缓存）

```mermaid
flowchart TD
    A[thumb 请求 w=640] --> B[_safe_project_dir + relative_to 双重校验]
    B --> C["w 就近吸附到 THUMB_WIDTHS (320/640/960)<br/>防止任意 w 打爆缓存"]
    C --> D["缓存键 sha1(源路径|mtime_ns|size|width)[:20]<br/>.backlot/thumbs/{key}.jpg"]
    D -->|命中| E[FileResponse image/jpeg]
    D -->|未命中| F{源类型}
    F -->|图片 png/jpg/webp/gif| G[PIL thumbnail → JPEG q82]
    F -->|视频 mp4/webm/mov| H[ffmpeg -ss 1.5 抽 1 帧 scale=w:-2]
    G & H --> I[唯一临时文件 uuid → 原子 replace]
    I --> E
    H -->|ffmpeg 失败/缺失| J[404 no poster frame<br/>绝不回退原始视频字节给 img]
    G -->|PIL 失败且源是图片| K[FileResponse 原图]
```

- 缓存键含 `mtime_ns + size`：源文件更新自动生成新键，旧缓存自然失效
- 生成在 `asyncio.to_thread` 中执行，不阻塞事件循环
- 唯一临时文件 + `replace`：并发未命中同一源时互不覆写
- 实测正是 J 分支：无 ffmpeg 环境下视频缩略图 404，前端占位降级

### 5.4 页面路由与 `ui_no_cache` 中间件

页面路由统一走 `_ui_html(name, assets)`：读取 `backlot/ui/*.html`，为每个
关联资源计算带 mtime 的查询串注入（cache-busting）。

`ui_no_cache` 中间件对 `/`、`/ui*`、`/p/*`、`/studio*` 响应追加
`Cache-Control: no-cache`——强制浏览器每次**协商缓存**（ETag 304），UI 修复
在普通刷新即生效。实测可见 `/ui/board.css` 等出现 `[200, 304]` 双状态。
`/media`、`/thumb` 不受影响，保持正常强缓存。

---

## 6. Studio Chat API（嵌入式 Agent）

### 6.1 会话生命周期

| API | 调用链 |
|---|---|
| `POST /api/chat/sessions` | `chat_create` → `sessions.py::SessionManager.create(permission_mode)` → 新 `Session`（id 形如 `s-YYYYMMDD-HHMMSS-rand`）→ 首条记录写入 `.studio/sessions/{id}.jsonl` |
| `GET /api/chat/sessions` | `chat_sessions` → `SessionManager.list`（懒加载 `_ensure_loaded`：首次访问从 JSONL 目录恢复全部历史会话）→ 逐个 `Session.summary` |
| `GET /api/chat/{sid}` | `chat_summary` → `_session_or_404` → `Session.summary`（id/title/status/permission_mode/project_id/last_seq/todos） |
| `DELETE /api/chat/{sid}` | `chat_delete` → `SessionManager.delete`（内存移除 + JSONL 删除） |

实测：`test_05_studio` 通过 APIRequestContext 完成
create → list → summary → delete → 404 全链路断言（无 LLM 消耗——
创建会话不触发模型调用，`post_message` 才会）。

### 6.2 消息轮次与审批门

```mermaid
sequenceDiagram
    participant UI as studio.js
    participant R as server.py
    participant S as sessions.py::Session
    participant H as harness.py

    UI->>R: POST /api/chat/{sid}/message {text}
    R->>S: post_message(text)
    Note over S: status→running；忙碌时抛 SessionBusyError→409
    S->>S: 后台线程 _run_turn()
    S->>H: harness 主循环：组装上下文→调模型→执行 tool_use→循环
    H->>S: emit(event) 逐事件推送（text/tool_use/todo/…）
    S->>S: 每事件 seq 自增 + _append_record 落盘 JSONL

    alt 工具需人工批准（permission_mode=confirm）
        H->>S: request_approval(tool_use_id, name, input)
        S-->>UI: SSE event: approval_request
        Note over H: 线程阻塞等待
        UI->>R: POST /api/chat/{sid}/approve {approve}
        R->>S: resolve_approval(approve) → 线程解除阻塞
    end
    UI->>R: POST /api/chat/{sid}/interrupt
    R->>S: interrupt() → 置中断旗标，harness 在安全点收敛
```

`harness.py` 要点：`MODEL_ID=mock` 时换用 `MockClient`（脚本化两轮回复），
整条 web→loop→tools→SSE 链路可零 API key 验证；内建 s20 错误恢复
（429/529 退避、fallback 模型、max_tokens 升级续写、reactive compact），
上下文预算两层裁剪（旧 tool_result 修剪 → 模型摘要压缩）。

### 6.3 `GET /api/chat/{sid}/events?after=N` — 会话 SSE（seq 游标）

`chat_events` → `Session.wait_events(after_seq, timeout=25)`：

- 与 ChangeHub 通知式 SSE 不同，这是**游标重放**模式：客户端带上已见的
  最大 `seq`，服务端先补发缺口（断线重连/刷新不丢事件），再阻塞等新事件
- 25 秒无新事件返回空 → 生成器发 heartbeat 继续等
- 事件同时落盘 JSONL，重启服务后 `Session.load` 可完整重放历史

---

## 7. 前端架构（backlot/ui/）

无构建步骤、无框架：原生 ES Modules + `lib.js` 共享工具。

### 7.1 共享层 `lib.js`

| 导出 | 作用 |
|---|---|
| `getJSON(url)` | fetch + 非 2xx 抛错 |
| `el(tag, attrs, ...children)` | 极简 DOM 构造器（`on*` 转事件监听） |
| `subscribe(url, onChange)` | EventSource 封装：只认 change、250ms debounce、依赖原生自动重连（§4.2） |
| `mediaURL / thumbURL` | 逐段 `encodeURIComponent` 构造 `/media` `/thumb` URL |
| `fmtDuration/fmtMoney/fmtAgo/fmtClock/waveBars/STAGE_ICONS` | 展示格式化 |

### 7.2 页面数据获取模式

| 页面 | 初始拉取 | 实时订阅 | 关键渲染 |
|---|---|---|---|
| `library.js` `/` | `GET /api/projects` | `subscribe('/api/library/events')` → 重拉列表 | `.lib-card` 卡片墙 + `.mini-rail` 迷你进度 + 海报 `thumbURL` |
| `board.js` `/p/{id}` | `Promise.all`: state + compositions | `subscribe('/api/project/{id}/events')`；URL 带 `?static=1` 时**禁用订阅**（截屏/嵌入场景） | slate 状态灯 / `.rail` 阶段轨 / `.script-card` / `.strip-outer` 分镜 / `.approval-review` 审批门 / `.render-hero` 播放器 |
| `preview.js` `/preview/{id}` | `GET /api/project/{id}/compositions` → 选合成 → iframe 加载 `/media/{id}/{comp}/index.html` | 无 SSE | 重试读取 iframe 内合成注册的 `window.__timelines`（GSAP timeline），拿到后 `tl.pause()` 接管：play/scrub/时码由外壳控制，旁白音频作为时钟（这就是“活体动画”可任意 seek 的原理）；无可控 timeline 时降级 free-run 模式 |
| `studio.js` `/studio` | `GET /api/chat/sessions` + `GET /api/projects`（右侧迷你墙） | 选中会话后 `EventSource('/api/chat/{sid}/events?after=N')` 增量渲染 | `.st-session-item` 会话列表 / 事件流（text/tool_use/todos/approval） |

`board.js` 两处健壮性设计值得注意：

- `normalize(state)`：对后端每个字段做兜底（缺 stages/artifacts/media 均给
  空结构），坏数据不白屏
- **REPLAY 时间旅行**：`stateAt(t)` 用 checkpoint 时间戳把 BoardState 投影回
  任意历史时刻，纯前端实现回放（`02-board/10-replay-scrubbing.png`），
  不需要服务端任何支持

---

## 8. E2E 实测佐证（api_trace.json）

由 `tests/e2e/test_backlot_ui_journey.py` 生成，结构：

```json
{
  "generated_at": "…",
  "endpoint_coverage": { "GET /api/project/{id}/state": {"count": 7, "statuses": [200], "handler": "backlot/server.py::project_state → …"} },
  "response_shapes": { "…5 个核心端点的结构摘要（深度 3）…" },
  "requests": [ { "scene": "02-board", "method": "GET", "path": "…", "status": 200, "duration_ms": 12.3, "handler": "…" } ]
}
```

88 条请求中的关键实证：

- **缓存生效**：`/ui/board.css` 等静态资源出现 `304`（no-cache → 协商缓存
  → ETag 命中）
- **Range 流媒体**：mp4/mp3 均 `206`
- **SSE 标记**：三类 events 端点 `streaming: true`、无 duration
  （长连接在页面关闭时才结束）
- **降级路径**：视频缩略图 `404`（无 ffmpeg），页面正常渲染
- **调用链映射**：每条请求都带 `handler` 字段（脚本内
  `ENDPOINT_HANDLERS` 静态映射，与本文 §2-§6 一致）

### 运行方式

```bash
pip install -r requirements-dev.txt        # playwright + pytest-playwright
python -m playwright install chromium      # 或复用系统 Chrome/Edge（脚本自动回退）
pytest tests/e2e/test_backlot_ui_journey.py -v
# 产出：scratch/e2e-report/{01-library…05-studio}/*.png + api_trace.json
```

脚本设计要点：

- module 级 fixture 以**随机空闲端口**起 uvicorn 子进程（不干扰
  `BACKLOT_PORT=8765` 上的常驻实例），轮询 `/api/health` 就绪后开测
- `Tracer` 挂 `page.on("request"/"response"/"requestfailed")`，处理器内只读
  属性（Playwright sync API 在事件回调里调阻塞方法会 greenlet 重入）
- 实时更新用一次性副本项目 `projects/e2e-live-demo`（fixture 创建/销毁），
  不污染真实项目数据
- Studio 幕仅走会话管理 API + SSE 附着，零 LLM token 消耗

---

## 附录：磁盘布局速查

```
projects/<id>/
  project.json               项目标记（id/title/pipeline_type/created_at）
  checkpoint_<stage>.json    阶段进度章（status/timestamp/artifacts 可内嵌）
  history/                   checkpoint 历史版本归档
  artifacts/*.json           研究简报/剧本/分镜/资产清单等 11 类工件
  assets/                    图片/音频素材
  renders/*.mp4              成片
  events.jsonl               生产事件日志
  <comp>/hyperframes.json    HyperFrames 合成（+ index.html）
.backlot/thumbs/             缩略图 JPEG 缓存（sha1 键）
.studio/sessions/*.jsonl     Studio 会话持久化（逐事件追加）
.studio/server.log           `python -m backlot open` 后台服务日志
```
