"""Studio agent tests — sessions, harness wiring, tool safety.

Uses MODEL_ID=mock (scripted fake model in harness.MockClient) so the whole
chain — post_message -> thread -> agent loop -> bash tool -> events ->
persistence -> reload — is verified without an API key or network.
"""

from __future__ import annotations

import threading
import time

import pytest

from backlot.agent import harness, sessions, tools


@pytest.fixture
def studio_env(tmp_path, monkeypatch):
    """Isolated sessions dir + mock model; returns a fresh SessionManager."""
    sessions_dir = tmp_path / "studio-sessions"
    monkeypatch.setattr(sessions, "SESSIONS_DIR", sessions_dir)
    # load_dotenv never overrides existing vars, so this wins over any .env.
    monkeypatch.setenv("MODEL_ID", "mock")
    return sessions.SessionManager()


def _wait_for(predicate, timeout=30.0, interval=0.05):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if predicate():
            return True
        time.sleep(interval)
    return False


def _wait_turn_done(session, timeout=30.0) -> bool:
    return _wait_for(
        lambda: any(e["type"] == "turn_done" for e in session.events),
        timeout=timeout)


# ---------------------------------------------------------------------------
# safe_path
# ---------------------------------------------------------------------------

def test_safe_path_accepts_repo_relative():
    assert tools.safe_path("AGENT_GUIDE.md").name == "AGENT_GUIDE.md"


def test_safe_path_rejects_parent_escape():
    with pytest.raises(ValueError):
        tools.safe_path("../outside.txt")


def test_safe_path_rejects_absolute_outside(tmp_path):
    with pytest.raises(ValueError):
        tools.safe_path(str(tmp_path / "elsewhere.txt"))


# ---------------------------------------------------------------------------
# todo normalization (s20 validation logic)
# ---------------------------------------------------------------------------

def test_normalize_todos_valid_list():
    todos, error = tools.normalize_todos(
        [{"content": "a", "status": "pending"},
         {"content": "b", "status": "completed"}])
    assert error is None
    assert len(todos) == 2


def test_normalize_todos_json_string():
    todos, error = tools.normalize_todos(
        '[{"content": "a", "status": "in_progress"}]')
    assert error is None
    assert todos[0]["status"] == "in_progress"


@pytest.mark.parametrize("bad", [
    "not json at all",
    {"content": "a", "status": "pending"},          # dict, not list
    [{"content": "a"}],                              # missing status
    [{"content": "a", "status": "doing"}],           # invalid status
    ["just a string"],                               # non-dict item
])
def test_normalize_todos_rejects(bad):
    todos, error = tools.normalize_todos(bad)
    assert todos is None
    assert error.startswith("Error:")


# ---------------------------------------------------------------------------
# mock end-to-end turn
# ---------------------------------------------------------------------------

def test_mock_turn_end_to_end(studio_env):
    manager = studio_env
    session = manager.create()
    session.post_message("hello studio")

    assert _wait_turn_done(session), f"turn never finished: {session.events}"

    types = [e["type"] for e in session.events]
    assert "user" in types
    assert "assistant" in types
    assert "tool_call" in types
    assert "tool_result" in types
    assert types.count("turn_done") == 1

    tool_result = next(e for e in session.events if e["type"] == "tool_result")
    assert "mock-harness-ok" in tool_result["data"]["output"]

    # history: user, assistant(tool_use), user(tool_result), assistant(final)
    roles = [m["role"] for m in session.messages]
    assert roles == ["user", "assistant", "user", "assistant"]
    assert session.summary()["status"] == "idle"


def test_event_replay_cursor(studio_env):
    session = studio_env.create()
    session.post_message("hi")
    assert _wait_turn_done(session)

    all_events = session.wait_events(after_seq=0, timeout=1)
    assert all_events[0]["seq"] == 1
    assert [e["seq"] for e in all_events] == sorted(e["seq"] for e in all_events)

    last = all_events[-1]["seq"]
    assert session.wait_events(after_seq=last, timeout=0.2) == []


def test_persistence_roundtrip(studio_env):
    manager = studio_env
    session = manager.create()
    session.post_message("persist me")
    assert _wait_turn_done(session)

    # Simulate a server restart: a brand-new manager loads from disk.
    reloaded_manager = sessions.SessionManager()
    reloaded = reloaded_manager.get(session.id)
    assert reloaded is not None
    assert reloaded.title == "persist me"
    assert [m["role"] for m in reloaded.messages] == \
        [m["role"] for m in session.messages]
    # Clean shutdown must NOT be flagged as a mid-turn restart.
    assert not any(e["type"] == "error" for e in reloaded.events)


def test_restart_mid_turn_flagged(studio_env):
    manager = studio_env
    session = manager.create()

    # Write records manually the way a killed server leaves them: a turn that
    # emitted a tool_call but never reached the finally-block markers.
    session._append_record({"t": "meta", "title": "x",
                            "permission_mode": "auto",
                            "created_at": session.created_at})
    session._append_record({"t": "msg", "m": {"role": "user", "content": "x"}})
    session._append_record({"t": "ev", "e": {"seq": 1, "ts": 0.0, "type": "user",
                                             "data": {"text": "x"}}})
    session._append_record({"t": "ev", "e": {"seq": 2, "ts": 0.0, "type": "tool_call",
                                             "data": {"id": "t1", "name": "bash",
                                                      "input": {}}}})

    reloaded = sessions.Session.load(session._path)
    assert reloaded is not None
    assert reloaded.events[-1]["type"] == "error"
    assert "restarted" in reloaded.events[-1]["data"]["text"]


def test_native_checkpoint_tools(tmp_path, monkeypatch):
    import lib.checkpoint as ckpt
    import lib.paths as libpaths
    monkeypatch.setattr(ckpt, "PROJECTS_DIR", tmp_path)
    monkeypatch.setattr(libpaths, "PROJECTS_DIR", tmp_path)

    out = tools.run_init_project("demo-native-01", title="Demo",
                                 pipeline_type="animated-explainer")
    assert not out.startswith("Error"), out
    assert (tmp_path / "demo-native-01" / "project.json").is_file()

    # completed without the canonical artifact bounces back as guidance text
    out = tools.run_write_checkpoint("demo-native-01", "research", "completed", {})
    assert out.startswith("Error") and "research_brief" in out

    # failed status skips artifact enforcement and actually writes the file
    out = tools.run_write_checkpoint("demo-native-01", "research", "failed", {},
                                     error="provider down")
    assert not out.startswith("Error"), out
    assert (tmp_path / "demo-native-01" / "checkpoint_research.json").is_file()

    # unknown stage is rejected with the valid-stage list
    out = tools.run_write_checkpoint("demo-native-01", "nonsense", "completed", {})
    assert out.startswith("Error")


def test_bash_returns_output_and_exit_code():
    out = tools.run_bash("echo hello")
    assert "hello" in out
    out = tools.run_bash("exit 3")
    assert out.startswith("[exit code")


def test_bash_cancel_kills_long_command():
    cancelled = threading.Event()
    result: list[str] = []

    def runner():
        result.append(tools.run_bash("Start-Sleep -Seconds 60" if __import__("os").name == "nt"
                                     else "sleep 60",
                                     cancel_check=cancelled.is_set))

    t = threading.Thread(target=runner, daemon=True)
    t.start()
    time.sleep(1.5)   # let PowerShell spin up and enter the sleep
    cancelled.set()
    t.join(15)        # must return long before the 60s command would
    assert not t.is_alive()
    assert result and "interrupted by user" in result[0]


def test_delete_session_removes_file(studio_env):
    manager = studio_env
    session = manager.create()
    session.post_message("bye")
    assert _wait_turn_done(session)

    path = session._path
    assert path.is_file()
    assert manager.delete(session.id) is True
    assert manager.get(session.id) is None
    assert not path.exists()
    assert manager.delete(session.id) is False  # already gone


def test_delete_busy_session_refused(studio_env, monkeypatch):
    manager = studio_env
    session = manager.create()
    release = threading.Event()
    monkeypatch.setattr(harness, "run_turn", lambda s: release.wait(10))
    session.post_message("busy")

    with pytest.raises(sessions.SessionBusyError):
        manager.delete(session.id)

    release.set()
    assert _wait_for(lambda: session.summary()["status"] == "idle")
    assert manager.delete(session.id) is True


def test_busy_session_rejects_second_message(studio_env, monkeypatch):
    manager = studio_env
    session = manager.create()
    release = threading.Event()
    monkeypatch.setattr(harness, "run_turn", lambda s: release.wait(10))

    session.post_message("first")
    with pytest.raises(sessions.SessionBusyError):
        session.post_message("second")
    release.set()
    assert _wait_for(lambda: session.summary()["status"] == "idle")


def test_interrupt_stops_turn(studio_env, monkeypatch):
    manager = studio_env
    session = manager.create()

    def slow_turn(s):
        while not s.interrupted():
            time.sleep(0.05)
        s.emit("status", {"text": "Interrupted by user."})

    monkeypatch.setattr(harness, "run_turn", slow_turn)
    session.post_message("work forever")
    time.sleep(0.2)
    session.interrupt()
    assert _wait_turn_done(session, timeout=5)
    assert session.summary()["status"] == "idle"


def test_confirm_mode_denial_flows_to_model(studio_env):
    """confirm mode: deny the mock's bash call; the loop must still finish."""
    manager = studio_env
    session = manager.create(permission_mode="confirm")

    denier_done = threading.Event()

    def deny_when_asked():
        deadline = time.time() + 20
        while time.time() < deadline:
            if any(e["type"] == "approval_request" for e in session.events):
                session.resolve_approval(False)
                denier_done.set()
                return
            time.sleep(0.05)

    threading.Thread(target=deny_when_asked, daemon=True).start()
    session.post_message("try something")
    assert _wait_turn_done(session)
    assert denier_done.is_set()

    denied = [e for e in session.events
              if e["type"] == "tool_result" and e["data"].get("denied")]
    assert denied, "denied tool_result event missing"
    assert session.summary()["status"] == "idle"
