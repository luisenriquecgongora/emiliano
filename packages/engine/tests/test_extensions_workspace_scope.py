import json

import pytest
from loguru import logger

from emiliano import cli
from emiliano.core import dispatcher as dispatcher_module
from emiliano.core.extensions import ExtensionManager


def _write_manifest(path, name):
    path.mkdir(parents=True, exist_ok=True)
    (path / "extension.json").write_text(
        json.dumps({"name": name, "title": name}), encoding="utf-8"
    )


def test_discovery_is_scoped_to_workspace(monkeypatch, tmp_path):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    _write_manifest(workspace / "extensions" / "inside", "inside-ext")
    _write_manifest(workspace / "stray", "stray-ext")
    _write_manifest(tmp_path / "sibling", "sibling-ext")
    _write_manifest(tmp_path, "parent-ext")

    monkeypatch.chdir(workspace)

    assert set(ExtensionManager().extensions) == {"inside-ext"}


def test_project_root_still_discovers_parent_extension(monkeypatch, tmp_path):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    (workspace / "pyproject.toml").write_text("[project]\n", encoding="utf-8")
    _write_manifest(tmp_path / "companion", "parent-ext")

    monkeypatch.chdir(workspace)

    assert "parent-ext" in ExtensionManager().extensions


def test_chat_silences_logs_before_dispatcher_construction(monkeypatch):
    events = []

    class Stop(Exception):
        pass

    class FakeDispatcher:
        def __init__(self):
            events.append("dispatcher")
            raise Stop

    monkeypatch.setattr(logger, "remove", lambda: events.append("remove"))
    monkeypatch.setattr(
        logger,
        "add",
        lambda sink, **kwargs: events.append(("add", kwargs.get("level"))),
    )
    monkeypatch.setattr(dispatcher_module, "ExecutionDispatcher", FakeDispatcher)

    with pytest.raises(Stop):
        cli.chat.callback(policy=None, harness=None, provider=None, model=None, timeout=1.0)

    assert events == ["remove", ("add", "WARNING"), "dispatcher"]
