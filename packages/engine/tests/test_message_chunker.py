from loguru import logger
from types import SimpleNamespace

from emiliano import cli
from emiliano.core import dispatcher as dispatcher_module
from emiliano.core.message_chunker import chunk_limit, labeled_chunks, split_message
from emiliano.history.api import _chat_chunks


def _word_tokens(text):
    return len(text.split())


def test_short_message_is_single_chunk():
    assert split_message("hello there", _word_tokens, 10) == ["hello there"]


def test_long_message_is_split_within_limit():
    text = " ".join(f"word{i}" for i in range(40))

    chunks = split_message(text, _word_tokens, 5)

    assert len(chunks) > 1
    assert all(_word_tokens(chunk) <= 5 for chunk in chunks)
    assert " ".join(chunks) == text


def test_oversized_word_is_hard_split():
    text = "prefix " + "x" * 25 + " suffix"

    chunks = split_message(text, len, 8)

    assert len(chunks) > 1
    assert all(len(chunk) <= 8 for chunk in chunks)
    assert "".join(chunks).replace(" ", "") == text.replace(" ", "")


def test_chunk_limit_uses_half_of_effective_window():
    assert chunk_limit(8192, 2000, 0.85) == 2481


def test_chat_ingests_long_message_as_parts(monkeypatch):
    class FakeContext:
        reserve_tokens = 200
        safety_margin = 0.85

        def get_model_context_limit(self, model_id):
            return 1000

        def count_tokens(self, text):
            return _word_tokens(text)

    class FakeDispatcher:
        def __init__(self):
            self.config = SimpleNamespace(execution_policy="auto")
            self.context_manager = FakeContext()
            self.goals = []
            self.policies = []

        async def warm_up(self, *args, **kwargs):
            return None

        async def execute_task(self, **kwargs):
            self.goals.append(kwargs["goal"])
            self.policies.append(kwargs.get("policy"))
            return SimpleNamespace(display_name="Fake", selected_model=None), "ok"

    fake = FakeDispatcher()
    message = "one two three four five six seven eight"
    answers = iter([message, "exit"])

    monkeypatch.setattr(cli, "PROMPT_TOOLKIT_AVAILABLE", False)
    monkeypatch.setattr(cli, "chunk_limit", lambda *args: 4)
    monkeypatch.setattr("builtins.input", lambda prompt: next(answers))
    monkeypatch.setattr(logger, "remove", lambda: None)
    monkeypatch.setattr(logger, "add", lambda *args, **kwargs: None)
    monkeypatch.setattr(dispatcher_module, "ExecutionDispatcher", lambda: fake)

    cli.chat.callback(policy=None, harness=None, provider=None, model=None, timeout=1.0)

    assert len(fake.goals) == 2
    assert all(goal.startswith("[Ingested part ") for goal in fake.goals)
    assert " ".join(goal.split("]\n", 1)[1] for goal in fake.goals) == message
    assert fake.policies == ["local", "local"]


def test_explicit_harness_is_kept_for_chunked_message(monkeypatch):
    class FakeContext:
        reserve_tokens = 200
        safety_margin = 0.85

        def get_model_context_limit(self, model_id):
            return 1000

        def count_tokens(self, text):
            return _word_tokens(text)

    class FakeDispatcher:
        def __init__(self):
            self.config = SimpleNamespace(execution_policy="auto")
            self.context_manager = FakeContext()
            self.routes = []

        async def warm_up(self, *args, **kwargs):
            return None

        async def execute_task(self, **kwargs):
            self.routes.append((kwargs.get("policy"), kwargs.get("harness_override")))
            return SimpleNamespace(display_name="Fake", selected_model=None), "ok"

    fake = FakeDispatcher()
    answers = iter(["one two three four five six seven eight", "exit"])

    monkeypatch.setattr(cli, "PROMPT_TOOLKIT_AVAILABLE", False)
    monkeypatch.setattr(cli, "chunk_limit", lambda *args: 4)
    monkeypatch.setattr("builtins.input", lambda prompt: next(answers))
    monkeypatch.setattr(logger, "remove", lambda: None)
    monkeypatch.setattr(logger, "add", lambda *args, **kwargs: None)
    monkeypatch.setattr(dispatcher_module, "ExecutionDispatcher", lambda: fake)

    cli.chat.callback(policy=None, harness="claude", provider=None, model=None, timeout=1.0)

    assert fake.routes == [("auto", "claude"), ("auto", "claude")]


def test_server_chat_chunks_long_message(monkeypatch):
    class FakeContext:
        reserve_tokens = 200
        safety_margin = 0.85

        def get_model_context_limit(self, model_id):
            return 1000

        def count_tokens(self, text):
            return _word_tokens(text)

    monkeypatch.setattr("emiliano.history.api.chunk_limit", lambda *args: 4)
    dispatcher = SimpleNamespace(context_manager=FakeContext())
    message = "one two three four five six seven eight"

    parts = _chat_chunks(message, dispatcher, "ollama", "qwen2.5-coder:3b")

    assert parts == labeled_chunks(message, _word_tokens, 4)
    assert len(parts) == 2
