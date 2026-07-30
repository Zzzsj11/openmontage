"""Backlot 前端 E2E 用户旅程测试（Playwright）。

按真实用户旅程分幕执行，每一幕：
  1. 截图关键 UI 节点（含状态变化前/后对比）；
  2. 通过 Playwright 网络钩子记录页面发出的每一个 API 请求/响应；
  3. 把「API URL → 后端处理函数（文件::方法）」映射写入追踪报告。

产出目录 scratch/e2e-report/：
  01-library/   素材库页截图
  02-board/     项目看板截图（整板 + 分区 + 抽屉/弹窗/主题切换）
  03-live/      实时更新演示（改磁盘 checkpoint → SSE → 页面自动刷新）
  04-preview/   合成预览页截图
  05-studio/    Studio 对话页截图（仅会话管理 API，不触发 LLM）
  api_trace.json  全程网络追踪 + 端点覆盖 + 后端调用链映射

运行：pytest tests/e2e/test_backlot_ui_journey.py -v
依赖：pip install playwright pytest-playwright && python -m playwright install chromium
"""

from __future__ import annotations

import json
import re
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import pytest

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    pytest.skip("playwright is not installed", allow_module_level=True)

REPO_ROOT = Path(__file__).resolve().parents[2]
REPORT_DIR = REPO_ROOT / "scratch" / "e2e-report"
PROJECTS_DIR = REPO_ROOT / "projects"

# 用真实项目做只读旅程；实时更新演示用一次性副本项目（测试后删除）。
BOARD_PROJECT = "blackhole-explainer-01"     # 有 script/assets checkpoint + HyperFrames 合成
RENDERS_PROJECT = "galaxy-explainer"         # 有最终渲染 mp4 → Renders 区
LIVE_PROJECT = "e2e-live-demo"               # 由本测试创建/销毁

VIEWPORT = {"width": 1600, "height": 1000}

# ---------------------------------------------------------------------------
# API → 后端调用链映射（静态走读结论，随 trace 一起落盘，供文档引用）
# ---------------------------------------------------------------------------

ENDPOINT_HANDLERS = [
    (r"^/api/health$",
     "backlot/server.py::health（直接返回 {'ok': True}）"),
    (r"^/api/projects$",
     "backlot/server.py::projects → _cached_summaries（缓存）→ backlot/state.py::summarize_project → load_board_state"),
    (r"^/api/project/[^/]+/state$",
     "backlot/server.py::project_state → _safe_project_dir → backlot/state.py::load_board_state"
     "（_collect_checkpoints/_collect_history/_collect_artifacts/_build_storyboard/_scan_media/lib.events.read_events）"),
    (r"^/api/project/[^/]+/compositions$",
     "backlot/server.py::project_compositions → _scan_compositions（扫描 */hyperframes.json + index.html）"),
    (r"^/api/project/[^/]+/events$",
     "backlot/server.py::project_events（SSE 长连接）← ChangeHub.publish ← _watch_projects（watchfiles.awatch）"),
    (r"^/api/library/events$",
     "backlot/server.py::library_events（SSE 长连接，订阅全部项目变化）"),
    (r"^/api/chat/sessions$",
     "GET: backlot/server.py::chat_sessions → agent/sessions.py::SessionManager.list；"
     "POST: server.py::chat_create → SessionManager.create"),
    (r"^/api/chat/[^/]+/events",
     "backlot/server.py::chat_events（SSE）→ agent/sessions.py::Session.wait_events（seq 游标重放+阻塞）"),
    (r"^/api/chat/[^/]+/message$",
     "backlot/server.py::chat_message → Session.post_message → 后台线程 harness.run_turn（Agent 循环）"),
    (r"^/api/chat/[^/]+/approve$",
     "backlot/server.py::chat_approve → Session.resolve_approval"),
    (r"^/api/chat/[^/]+/interrupt$",
     "backlot/server.py::chat_interrupt → Session.interrupt"),
    (r"^/api/chat/[^/]+$",
     "GET: server.py::chat_summary → Session.summary；DELETE: server.py::chat_delete → SessionManager.delete"),
    (r"^/thumb/",
     "backlot/server.py::thumb → _thumbnail_for（PIL 缩图 / ffmpeg 抽帧，缓存 .backlot/thumbs）"),
    (r"^/media/",
     "backlot/server.py::media → FileResponse（路径越界防护 _safe_project_dir + relative_to）"),
    (r"^/$",
     "backlot/server.py::library_page → _ui_html('index.html') + library.js"),
    (r"^/p/",
     "backlot/server.py::board_page → _ui_html('board.html') + board.js"),
    (r"^/preview/",
     "backlot/server.py::preview_page → _ui_html('preview.html') + preview.js"),
    (r"^/studio",
     "backlot/server.py::studio_page → _ui_html('studio.html') + studio.js"),
    (r"^/ui/",
     "FastAPI StaticFiles（backlot/ui/ 静态资源，no-cache 中间件强制协商缓存）"),
]


def handler_for(path: str) -> str:
    for pattern, handler in ENDPOINT_HANDLERS:
        if re.match(pattern, path):
            return handler
    return "(未映射)"


# ---------------------------------------------------------------------------
# fixtures：服务器、浏览器、网络追踪器
# ---------------------------------------------------------------------------

def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def backlot_url():
    """随机空闲端口启动 Backlot（uvicorn），避开可能正在运行的实例。"""
    port = _free_port()
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "backlot.server:app",
         "--host", "127.0.0.1", "--port", str(port), "--log-level", "warning"],
        cwd=str(REPO_ROOT),
    )
    url = f"http://127.0.0.1:{port}"
    deadline = time.time() + 30
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"{url}/api/health", timeout=1) as resp:
                if resp.status == 200:
                    break
        except Exception:
            time.sleep(0.3)
    else:
        proc.terminate()
        pytest.fail("Backlot 服务器 30 秒内未就绪")
    yield url
    proc.terminate()
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()


class Tracer:
    """记录浏览器发出的每个请求：方法、URL、状态、耗时、类型、后端处理链。"""

    def __init__(self):
        self.entries: list[dict] = []
        self._starts: dict = {}

    def attach(self, page, scene: str):
        page.on("request", lambda req: self._starts.setdefault(req, time.time()))
        page.on("response", lambda resp: self._record(resp, scene))
        page.on("requestfailed", lambda req: self.entries.append({
            "scene": scene, "method": req.method, "url": req.url,
            "status": None, "failure": req.failure,
            "resource_type": req.resource_type,
        }))

    def _record(self, resp, scene: str):
        req = resp.request
        started = self._starts.pop(req, None)
        path = re.sub(r"^https?://[^/]+", "", req.url)
        streaming = "text/event-stream" in (resp.headers.get("content-type") or "")
        self.entries.append({
            "scene": scene,
            "method": req.method,
            "path": path.split("?")[0],
            "query": path.split("?", 1)[1] if "?" in path else None,
            "status": resp.status,
            "resource_type": req.resource_type,
            "duration_ms": None if streaming else (
                round((time.time() - started) * 1000, 1) if started else None),
            "streaming": streaming or None,
            "handler": handler_for(path.split("?")[0]),
        })


@pytest.fixture(scope="module")
def tracer():
    return Tracer()


def _launch_browser(p):
    """优先用 Playwright 自带 Chromium；未安装则回退到系统 Chrome / Edge。"""
    for channel in (None, "chrome", "msedge"):
        try:
            return p.chromium.launch(channel=channel) if channel else p.chromium.launch()
        except Exception:
            continue
    pytest.fail("未找到可用的 Chromium/Chrome/Edge，请执行: python -m playwright install chromium")


@pytest.fixture(scope="module")
def browser_ctx(backlot_url, tracer):
    if REPORT_DIR.is_dir():
        shutil.rmtree(REPORT_DIR)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = _launch_browser(p)
        context = browser.new_context(viewport=VIEWPORT)
        yield context
        context.close()
        browser.close()
    _write_trace(backlot_url, tracer)


def _write_trace(backlot_url: str, tracer: Tracer):
    """落盘 api_trace.json：逐条请求 + 端点覆盖汇总 + API 响应样例。"""
    coverage: dict[str, dict] = {}
    for e in tracer.entries:
        key = f"{e['method']} {re.sub(r'/(e2e-live-demo|blackhole-explainer-01|galaxy-explainer|s-[0-9-]+)', '/{id}', e.get('path') or e.get('url', ''))}"
        slot = coverage.setdefault(key, {"count": 0, "handler": e.get("handler"), "statuses": set()})
        slot["count"] += 1
        if e.get("status") is not None:
            slot["statuses"].add(e["status"])
    for slot in coverage.values():
        slot["statuses"] = sorted(slot["statuses"])

    samples = {}
    for ep in ("/api/health", "/api/projects",
               f"/api/project/{BOARD_PROJECT}/state",
               f"/api/project/{BOARD_PROJECT}/compositions",
               "/api/chat/sessions"):
        try:
            with urllib.request.urlopen(backlot_url + ep, timeout=5) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            samples[ep] = _shape(data)
        except Exception as exc:  # pragma: no cover
            samples[ep] = f"(fetch failed: {exc})"

    (REPORT_DIR / "api_trace.json").write_text(json.dumps({
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "viewport": VIEWPORT,
        "endpoint_coverage": coverage,
        "response_shapes": samples,
        "requests": tracer.entries,
    }, ensure_ascii=False, indent=2), encoding="utf-8")


def _shape(value, depth=0):
    """JSON 响应的结构摘要（键 + 类型），避免把兆级 state 塞进报告。"""
    if depth >= 3:
        return type(value).__name__
    if isinstance(value, dict):
        return {k: _shape(v, depth + 1) for k, v in list(value.items())[:20]}
    if isinstance(value, list):
        return [f"list[{len(value)}]", _shape(value[0], depth + 1)] if value else "list[0]"
    if isinstance(value, str) and len(value) > 80:
        return value[:77] + "…"
    return value


# ---------------------------------------------------------------------------
# 截图助手
# ---------------------------------------------------------------------------

def shot(page, scene_dir: str, name: str, locator=None, full_page=False):
    out = REPORT_DIR / scene_dir
    out.mkdir(parents=True, exist_ok=True)
    target = out / f"{name}.png"
    if locator is not None:
        locator.screenshot(path=str(target))
    else:
        page.screenshot(path=str(target), full_page=full_page)
    assert target.is_file(), f"截图失败: {target}"


def shot_if(page, scene_dir: str, name: str, selector: str):
    loc = page.locator(selector).first
    if loc.count():
        loc.scroll_into_view_if_needed()
        page.wait_for_timeout(200)
        shot(page, scene_dir, name, locator=loc)
        return True
    return False


# ---------------------------------------------------------------------------
# 第 1 幕：素材库页 /
# ---------------------------------------------------------------------------

def test_01_library(browser_ctx, backlot_url, tracer):
    page = browser_ctx.new_page()
    tracer.attach(page, "01-library")
    page.goto(f"{backlot_url}/")
    page.wait_for_selector("#grid .lib-card", timeout=15000)
    page.wait_for_timeout(800)  # 等缩略图加载
    shot(page, "01-library", "01-library-full", full_page=True)
    shot(page, "01-library", "02-project-card", locator=page.locator(".lib-card").first)
    shot_if(page, "01-library", "03-mini-stage-rail", ".lib-card .mini-rail")
    # UI 状态变化：主题切换 暗 → 亮
    page.click(".theme-toggle")
    page.wait_for_timeout(300)
    shot(page, "01-library", "04-theme-light", full_page=True)
    page.click(".theme-toggle")  # 切回，避免 localStorage 影响后续截图
    assert page.locator(".lib-card").count() >= 2
    page.close()


# ---------------------------------------------------------------------------
# 第 2 幕：项目看板 /p/{id}
# ---------------------------------------------------------------------------

def test_02_board(browser_ctx, backlot_url, tracer):
    page = browser_ctx.new_page()
    tracer.attach(page, "02-board")
    page.goto(f"{backlot_url}/p/{BOARD_PROJECT}")
    page.wait_for_selector(".slate", timeout=15000)
    page.wait_for_timeout(1000)
    shot(page, "02-board", "01-board-full", full_page=True)
    shot(page, "02-board", "02-header-slate", locator=page.locator(".slate"))
    shot(page, "02-board", "03-stage-rail", locator=page.locator(".rail"))
    shot_if(page, "02-board", "04-script-card", ".script-card")
    shot_if(page, "02-board", "05-storyboard", ".strip-outer")
    shot_if(page, "02-board", "06-decisions-panel", ".panel")
    shot_if(page, "02-board", "07-composition-preview", ".comp-preview-card")

    # UI 变化：点击阶段节点 → 抽屉展开（checkpoint 工件明细）
    page.locator(".rail .stage").first.click()
    page.wait_for_selector(".drawer", timeout=5000)
    shot(page, "02-board", "08-stage-drawer-open", locator=page.locator(".drawer"))
    page.locator(".drawer .close").click()

    # UI 变化：点击剧本卡 → 全文弹窗
    if page.locator(".script-card").count():
        page.locator(".script-card").first.click()
        page.wait_for_selector("#modal.open", timeout=5000)
        shot(page, "02-board", "09-script-modal")
        page.keyboard.press("Escape")
        page.wait_for_timeout(300)

    # UI 变化：REPLAY 回放整个生产过程
    if page.locator(".rp-btn").count():
        page.locator(".rp-btn").first.click()
        page.wait_for_timeout(1500)
        shot(page, "02-board", "10-replay-scrubbing", full_page=True)
        page.locator(".rp-btn", has_text="LIVE").click()
    page.close()

    # 有最终渲染的项目 → Renders 播放器
    page2 = browser_ctx.new_page()
    tracer.attach(page2, "02-board")
    page2.goto(f"{backlot_url}/p/{RENDERS_PROJECT}")
    page2.wait_for_selector(".slate", timeout=15000)
    page2.wait_for_timeout(1000)
    shot(page2, "02-board", "11-renders-board-full", full_page=True)
    shot_if(page2, "02-board", "12-render-player", ".render-hero")
    page2.close()


# ---------------------------------------------------------------------------
# 第 3 幕：实时更新（磁盘写 checkpoint → watchfiles → SSE → 自动刷新）
# ---------------------------------------------------------------------------

@pytest.fixture()
def live_project():
    """一次性副本项目：只放 project.json + 一个已完成 checkpoint。"""
    src = PROJECTS_DIR / BOARD_PROJECT
    dst = PROJECTS_DIR / LIVE_PROJECT
    if dst.exists():
        shutil.rmtree(dst)
    dst.mkdir(parents=True)
    marker = json.loads((src / "project.json").read_text(encoding="utf-8"))
    marker["project_id"] = LIVE_PROJECT
    marker["title"] = "E2E 实时演示"
    (dst / "project.json").write_text(json.dumps(marker, ensure_ascii=False, indent=2), encoding="utf-8")
    shutil.copy2(src / "checkpoint_research.json", dst / "checkpoint_research.json")
    yield dst
    shutil.rmtree(dst, ignore_errors=True)


def _write_checkpoint(project_dir: Path, stage: str, status: str, artifacts=None):
    cp = {
        "version": "1.0", "project_id": project_dir.name,
        "pipeline_type": "animated-explainer", "stage": stage, "status": status,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "artifacts": artifacts or {},
    }
    (project_dir / f"checkpoint_{stage}.json").write_text(
        json.dumps(cp, ensure_ascii=False, indent=2), encoding="utf-8")


def test_03_live_update(browser_ctx, backlot_url, tracer, live_project):
    page = browser_ctx.new_page()
    tracer.attach(page, "03-live")
    page.goto(f"{backlot_url}/p/{LIVE_PROJECT}")
    page.wait_for_selector(".rail", timeout=15000)
    page.wait_for_timeout(500)
    shot(page, "03-live", "01-before-idle", full_page=True)
    assert page.locator(".stage.active").count() == 0

    # 磁盘写入 in_progress checkpoint —— 不碰浏览器，页面应自己刷新
    _write_checkpoint(live_project, "script", "in_progress")
    page.wait_for_selector(".stage.active", timeout=20000)
    page.wait_for_timeout(500)
    shot(page, "03-live", "02-after-script-in-progress", full_page=True)
    shot(page, "03-live", "03-stage-rail-active", locator=page.locator(".rail"))

    # 再推进：awaiting_human + 内嵌 script 工件 → 审批门 UI 出现
    _write_checkpoint(live_project, "script", "awaiting_human", artifacts={
        "script": {
            "version": "1.0", "title": "E2E 演示剧本", "total_duration_seconds": 30,
            "sections": [{"id": "hook", "label": "Hook", "text": "这是实时更新演示的剧本片段。",
                          "start_seconds": 0, "end_seconds": 10}],
        },
    })
    page.wait_for_selector(".approval-review", timeout=20000)
    page.wait_for_timeout(500)
    shot(page, "03-live", "04-after-awaiting-human", full_page=True)
    shot(page, "03-live", "05-approval-gate", locator=page.locator(".approval-review"))
    assert "AWAITING" in page.locator(".slate .live").inner_text().upper()
    page.close()


# ---------------------------------------------------------------------------
# 第 4 幕：合成预览 /preview/{id}
# ---------------------------------------------------------------------------

def test_04_preview(browser_ctx, backlot_url, tracer):
    page = browser_ctx.new_page()
    tracer.attach(page, "04-preview")
    page.goto(f"{backlot_url}/preview/{BOARD_PROJECT}")
    page.wait_for_selector("#compFrame", timeout=15000)
    try:  # GSAP 时间轴被预览器接管后 Play 才可用
        page.wait_for_selector("#playBtn:not([disabled])", timeout=15000)
    except Exception:
        pass
    page.wait_for_timeout(1000)
    shot(page, "04-preview", "01-preview-loaded")
    if page.locator("#playBtn:not([disabled])").count():
        page.click("#playBtn")
        page.wait_for_timeout(2000)
        shot(page, "04-preview", "02-playing-t2s")
        page.click("#playBtn")  # 暂停
        shot(page, "04-preview", "03-paused", locator=page.locator(".pv-bar"))
    page.close()


# ---------------------------------------------------------------------------
# 第 5 幕：Studio 对话页（只测会话管理 API，不触发 LLM）
# ---------------------------------------------------------------------------

def test_05_studio(browser_ctx, backlot_url, tracer):
    page = browser_ctx.new_page()
    tracer.attach(page, "05-studio")
    page.goto(f"{backlot_url}/studio")
    page.wait_for_selector("#input", timeout=15000)
    page.wait_for_timeout(800)
    shot(page, "05-studio", "01-studio-empty", full_page=True)

    # 通过 API 建会话（无 LLM 消耗），刷新后应出现在会话列表
    api = browser_ctx.request
    created = api.post(f"{backlot_url}/api/chat/sessions",
                       data={"permission_mode": "confirm"}).json()
    session_id = created["id"]
    assert created["permission_mode"] == "confirm"

    page.reload()
    page.wait_for_selector("#input", timeout=15000)
    page.wait_for_timeout(1000)
    shot(page, "05-studio", "02-session-in-list", full_page=True)
    shot_if(page, "05-studio", "03-session-item", ".st-session-item")

    # 点击会话 → 附着 SSE 事件流（/api/chat/{id}/events）
    if page.locator(".st-session-item").count():
        page.locator(".st-session-item").first.click()
        page.wait_for_timeout(1000)
        shot(page, "05-studio", "04-session-attached", full_page=True)

    # summary / delete / 404 校验
    assert api.get(f"{backlot_url}/api/chat/{session_id}").json()["id"] == session_id
    assert api.delete(f"{backlot_url}/api/chat/{session_id}").json() == {"ok": True}
    assert api.get(f"{backlot_url}/api/chat/{session_id}").status == 404
    page.close()


# ---------------------------------------------------------------------------
# 第 6 幕：追踪完整性断言（在 browser_ctx 关闭前校验已抓到关键端点）
# ---------------------------------------------------------------------------

def test_06_trace_coverage(browser_ctx, backlot_url, tracer):
    paths = {e.get("path") for e in tracer.entries if e.get("path")}
    must_hit = [
        "/api/projects",
        f"/api/project/{BOARD_PROJECT}/state",
        f"/api/project/{BOARD_PROJECT}/compositions",
        f"/api/project/{BOARD_PROJECT}/events",
        "/api/library/events",
        f"/api/project/{LIVE_PROJECT}/state",
        "/api/chat/sessions",
    ]
    missing = [p for p in must_hit if p not in paths]
    assert not missing, f"trace 缺少端点: {missing}"
    assert any(p.startswith("/thumb/") for p in paths), "未记录到缩略图请求"
    assert any(p.startswith("/media/") for p in paths), "未记录到媒体请求"
