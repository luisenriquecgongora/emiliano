"""
Local-first routing and the no-change gate.

- In "auto", the local Ollama model goes first, coding tasks included; harnesses and APIs are the fallback.
- A direct model asked to change files that changes none (it only *describes* edits) must not count as done:
  the dispatcher tries the next route and reports a NO_CHANGES notice.
- Antigravity receives its prompt in a temp file, so long prompts never hit the Windows command-line cap.
"""

import asyncio
import os
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from emiliano.core import dispatcher as dispatcher_module
from emiliano.core.capabilities import Capability, CapabilityStatus, ExecutionType
from emiliano.core.config import EmilianoConfig
from emiliano.core.dispatcher import ExecutionDispatcher, NoChangesError
from emiliano.core.routing import asks_for_changes
from emiliano.core.traces import TaskTrace
from emiliano.core.workspace import WorkspaceSnapshot
from emiliano.harnesses.base import AntigravityHarness

OLLAMA = Capability(name="ollama", display_name="Ollama (Local)", execution_type=ExecutionType.DIRECT_MODEL,
                    status=CapabilityStatus.READY, selected_model="qwen2.5-coder:3b", priority=10)
CODEX = Capability(name="codex", display_name="Codex", execution_type=ExecutionType.AGENT_HARNESS,
                   status=CapabilityStatus.READY, priority=16)
CLAUDE = Capability(name="claude_code", display_name="Claude Code", execution_type=ExecutionType.AGENT_HARNESS,
                    status=CapabilityStatus.READY, priority=15)
CAPS = {"ollama": OLLAMA, "claude_code": CLAUDE, "codex": CODEX}

EDIT_GOAL = "fix the overlap bug in src/factoryScene.tsx"


def _dispatcher(**config) -> ExecutionDispatcher:
    cfg = EmilianoConfig(traces=False, **config)
    cfg.context.enabled = False
    cfg.models.offload_on_harness_delegation = False
    return ExecutionDispatcher(config=cfg)


def _route(goal, **config):
    d = _dispatcher(**config)
    with patch.object(d.registry, "discover_all", new_callable=AsyncMock, return_value=CAPS):
        return [c.name for c in asyncio.run(d.route_task(goal, policy="auto"))]


# --- routing ---------------------------------------------------------------------------------------

def test_auto_routes_coding_tasks_to_local_model_first():
    assert _route(EDIT_GOAL) == ["ollama", "claude_code", "codex"]


def test_local_first_off_restores_harness_first():
    assert _route(EDIT_GOAL, local_first=False) == ["claude_code", "codex", "ollama"]


def test_conversation_stays_local_first_either_way():
    assert _route("Explain repo", local_first=False)[0] == "ollama"


@pytest.mark.parametrize("goal", [
    "fix the bug in app.py",
    "add a route to src/server.ts",
    "please update the version in package.json",
    "can you refactor this code",
    "arregla el error en main.py",
])
def test_asks_for_changes(goal):
    assert asks_for_changes(goal)


@pytest.mark.parametrize("goal", [
    "hi",
    "Explain repo",
    "what does app.py do?",
    "check our files in this folder and compile",
    "how do I add a route in app.py?",
    "write a python function to compute fibonacci",
])
def test_does_not_ask_for_changes(goal):
    assert not asks_for_changes(goal)


# --- no-change gate --------------------------------------------------------------------------------

class FakeAgent:
    """Stands in for DirectAgentLoop: replies with text and optionally 'writes' a file."""
    files_written: list = []

    def __init__(self, **kwargs):
        self.files_modified = set(FakeAgent.files_written)
        self.last_usage = {}

    async def run(self, **kwargs):
        return "### Explanation of Changes Made:\n1. Fixed the overlap in the screenshot frame."


def _run(snapshots, files_written=(), candidates=(OLLAMA, CODEX), goal=EDIT_GOAL):
    d = _dispatcher()
    FakeAgent.files_written = list(files_written)
    harness = MagicMock()
    harness.run_task.return_value = (0, "Edited src/factoryScene.tsx", "")
    notices = []
    snaps = list(snapshots)

    def snapshot(ws):  # the given snapshots in order, then the last one again (harness routes take more)
        return snaps.pop(0) if len(snaps) > 1 else (snaps[0] if snaps else None)

    with patch.object(d, "route_task", new_callable=AsyncMock, return_value=list(candidates)), \
            patch.object(d.registry, "get_harness_instances", return_value={"codex": harness}), \
            patch.object(d, "_mcp_tools", new_callable=AsyncMock, return_value=None), \
            patch.object(dispatcher_module, "DirectAgentLoop", FakeAgent), \
            patch.object(dispatcher_module, "workspace_snapshot", side_effect=snapshot):
        cap, out = asyncio.run(d._execute_with_fallback(
            TaskTrace(goal=goal, policy="auto"), goal, "auto", None, None, None, None,
            None, None, None, 60.0, None, workspace=".", on_notice=notices.append))
    return cap, out, notices, harness


SAME = WorkspaceSnapshot(head="abc", files={})
CHANGED = WorkspaceSnapshot(head="abc", files={"src/factoryScene.tsx": (1, 10)})


def test_local_model_that_only_describes_edits_falls_back_to_harness():
    cap, out, notices, harness = _run([SAME, SAME])
    assert cap.name == "codex"
    assert out == "Edited src/factoryScene.tsx"
    assert [n["code"] for n in notices] == ["NO_CHANGES"]
    harness.run_task.assert_called_once()


def test_local_model_that_edits_files_succeeds():
    cap, out, notices, harness = _run([SAME, CHANGED])
    assert cap.name == "ollama"
    assert "Changes Made" in out
    assert notices == []
    harness.run_task.assert_not_called()


def test_outside_git_uses_files_the_agent_wrote():
    cap, _, _, _ = _run([None, None], files_written=["src/factoryScene.tsx"])
    assert cap.name == "ollama"
    cap, _, notices, _ = _run([None, None])
    assert cap.name == "codex" and notices[0]["code"] == "NO_CHANGES"


def test_no_changes_on_last_route_fails_instead_of_succeeding():
    with pytest.raises(RuntimeError) as exc:
        _run([SAME, SAME], candidates=(OLLAMA,))
    assert "made no file changes" in str(exc.value)


def test_read_only_task_is_not_gated():
    cap, _, notices, _ = _run([], goal="check our files in this folder and compile")
    assert cap.name == "ollama" and notices == []


def test_no_changes_error_is_retryable():
    assert issubclass(NoChangesError, RuntimeError)


# --- Antigravity prompt ----------------------------------------------------------------------------

def test_antigravity_prompt_goes_in_temp_file_not_argv():
    prompt = "fix it " + "x" * 40000  # longer than the 32K Windows command-line cap
    agy = AntigravityHarness()
    with patch.object(agy, "resolve_executable", return_value="agy"):
        inv = agy.build_invocation(prompt)
    try:
        assert not any(prompt in a for a in inv.args)
        assert sum(len(a) for a in inv.args) < 1000
        (path,) = inv.temp_files
        with open(path, encoding="utf-8") as f:
            assert f.read() == prompt
        assert path in inv.args[-1]
        assert inv.args[inv.args.index("--add-dir") + 1] == os.path.dirname(path)
    finally:
        for p in inv.temp_files:
            os.remove(p)


# --- usage limits and the failure summary ----------------------------------------------------------

def _run_routes(harnesses, candidates=(OLLAMA, CLAUDE, CODEX)):
    """Ollama only describes edits; harnesses maps name -> run_task result; no git repo (snapshots None)."""
    d = _dispatcher()
    FakeAgent.files_written = []
    instances = {}
    for name, result in harnesses.items():
        h = MagicMock()
        h.run_task.return_value = result
        instances[name] = h
    with patch.object(d, "route_task", new_callable=AsyncMock, return_value=list(candidates)), \
            patch.object(d.registry, "get_harness_instances", return_value=instances), \
            patch.object(d, "_mcp_tools", new_callable=AsyncMock, return_value=None), \
            patch.object(dispatcher_module, "DirectAgentLoop", FakeAgent), \
            patch.object(dispatcher_module, "workspace_snapshot", return_value=None):
        return asyncio.run(d._execute_with_fallback(
            TaskTrace(goal=EDIT_GOAL, policy="auto"), EDIT_GOAL, "auto", None, None, None, None,
            None, None, None, 60.0, None, workspace="."))


@pytest.mark.parametrize("message", [
    "You've hit your 5-hour limit · resets 1:40pm (Europe/Warsaw)",
    "You've hit your weekly limit · resets 12am",
    "error: Individual quota reached. Please upgrade your subscription",
    "RESOURCE_EXHAUSTED (code 429)",
])
def test_usage_limit_moves_on_even_outside_git(message):
    cap, out = _run_routes({"claude_code": (1, "", message), "codex": (0, "Edited the file", "")})
    assert cap.name == "codex" and out == "Edited the file"


def test_all_routes_failing_lists_every_route_in_order():
    with pytest.raises(RuntimeError) as exc:
        _run_routes({"claude_code": (1, "", "You've hit your 5-hour limit"),
                     "codex": (1, "", "You've hit your usage limit")})
    msg = str(exc.value)
    assert "All execution routes failed" in msg
    assert msg.index("Ollama (Local)") < msg.index("Claude Code") < msg.index("Codex")


def test_abort_keeps_the_routes_tried_before():
    from emiliano.core.dispatcher import ExecutionAbortedError
    with pytest.raises(ExecutionAbortedError) as exc:
        _run_routes({"claude_code": (1, "", "segmentation fault")}, candidates=(OLLAMA, CLAUDE))
    msg = str(exc.value)
    assert "1. Ollama (Local)" in msg and "not a git repository" in msg
