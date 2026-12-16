"""
Local models through Brainito (direct/brainito.py): a fake Brainito gateway is served through httpx.MockTransport,
with a throwaway access key in a temporary data folder.
"""

import asyncio
import json
from unittest.mock import patch

import httpx
import pytest

from emiliano.core.config import EmilianoConfig
from emiliano.direct.brainito import BrainitoGateway, BrainitoUnavailable
from emiliano.direct.client import UnifiedLLMClient
from emiliano.direct.ollama import OllamaManager

TOKEN = "ab" * 16


@pytest.fixture
def data_dir(tmp_path):
    (tmp_path / "api_token").write_text(TOKEN + "\n", encoding="utf-8")
    (tmp_path / "settings.json").write_text(json.dumps({"port": 12345, "model": "x"}), encoding="utf-8")
    return tmp_path


def sse(*events):
    return "".join(f"data: {json.dumps(e)}\n\n" for e in events) + "data: [DONE]\n\n"


class FakeBrainito:
    """Answers /health, /v1/chat/completions (SSE) and the model-management routes; records requests."""

    def __init__(self, chat_events=None, chat_status=200, chat_body=None, healthy=True, passthrough=False):
        self.requests = []
        self.chat_events = chat_events or [{"choices": [{"delta": {"content": "ok"}}]}]
        self.chat_status = chat_status
        self.chat_body = chat_body
        self.healthy = healthy
        self.passthrough = passthrough  # newer Brainito: serves Ollama's own API under /ollama

    def __call__(self, request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content) if request.content else None
        self.requests.append({"method": request.method, "path": request.url.path, "url": str(request.url),
                              "token": request.headers.get("x-brainito-token"), "body": body})
        path = request.url.path
        if path == "/health":
            if not self.healthy:
                raise httpx.ConnectError("refused")
            return httpx.Response(200, json={"status": "ok", "service": "brainito"})
        if path == "/v1/chat/completions":
            status = self.chat_status if callable(self.chat_status) is False else self.chat_status(body)
            if status != 200:
                return httpx.Response(status, text=self.chat_body or "error")
            return httpx.Response(200, text=sse(*self.chat_events), headers={"content-type": "text/event-stream"})
        if path.startswith("/ollama/"):
            if not self.passthrough:
                return httpx.Response(404)
            api = path.removeprefix("/ollama")
            if api == "/api/version":
                return httpx.Response(200, json={"version": "0.40.22"})
            if api == "/api/chat":
                lines = [{"message": {"content": "native "}, "done": False},
                         {"message": {"content": "reply"}, "done": True, "prompt_eval_count": 7, "eval_count": 2}]
                return httpx.Response(200, text="\n".join(json.dumps(x) for x in lines))
            if api == "/api/ps":
                return httpx.Response(200, json={"models": [{"name": "qwen2.5-coder:7b", "size": 5, "size_vram": 4}]})
            if api == "/api/show":
                return httpx.Response(200, json={"capabilities": ["completion", "tools"]})
            if api == "/api/tags":
                return httpx.Response(200, json={"models": [{"name": "qwen2.5-coder:7b"}]})
            return httpx.Response(404)
        if path == "/api/models/pull":
            return httpx.Response(200, text='{"status":"pulling"}\n{"status":"success"}\n')
        if path in ("/api/models/load", "/api/models/unload", "/api/models/delete"):
            return httpx.Response(200, json={"ok": True})
        return httpx.Response(404)

    def chat_requests(self):
        return [r for r in self.requests if r["path"] == "/v1/chat/completions"]


def gateway(data_dir, fake):
    return BrainitoGateway(data_dir=data_dir, transport=httpx.MockTransport(fake))


async def drain(agen):
    return [x async for x in agen]


# --- location, access key, availability ------------------------------------------------------------

def test_url_comes_from_settings_port(data_dir):
    assert BrainitoGateway(data_dir=data_dir).url == "http://127.0.0.1:12345"


def test_url_defaults_and_explicit_url_wins(tmp_path):
    assert BrainitoGateway(data_dir=tmp_path).url == "http://127.0.0.1:11436"
    assert BrainitoGateway(url="http://127.0.0.1:9/", data_dir=tmp_path).url == "http://127.0.0.1:9"


def test_token_must_look_like_brainito_wrote_it(data_dir):
    assert BrainitoGateway(data_dir=data_dir).token() == TOKEN
    (data_dir / "api_token").write_text("not a token", encoding="utf-8")
    assert BrainitoGateway(data_dir=data_dir).token() is None


def test_unavailable_without_token_and_no_request_made(tmp_path):
    fake = FakeBrainito()
    assert asyncio.run(gateway(tmp_path, fake).is_available()) is False
    assert fake.requests == []


def test_available_when_health_answers_and_result_is_cached(data_dir):
    fake = FakeBrainito()
    gw = gateway(data_dir, fake)
    assert asyncio.run(gw.is_available()) is True
    assert asyncio.run(gw.is_available()) is True
    assert len(fake.requests) == 1  # second check came from the cache
    assert fake.requests[0]["url"] == "http://127.0.0.1:12345/health"


def test_not_running_is_unavailable(data_dir):
    assert asyncio.run(gateway(data_dir, FakeBrainito(healthy=False)).is_available()) is False


# --- chat ------------------------------------------------------------------------------------------

def test_stream_chat_yields_content_reasoning_tool_calls_and_usage(data_dir):
    fake = FakeBrainito(chat_events=[
        {"choices": [{"delta": {"reasoning": "thinking..."}}]},
        {"choices": [{"delta": {"content": "Hel"}}]},
        {"choices": [{"delta": {"content": "lo"}}]},
        {"choices": [{"delta": {"tool_calls": [{"index": 0, "function": {"name": "read_", "arguments": '{"pa'}}]}}]},
        {"choices": [{"delta": {"tool_calls": [{"index": 0, "function": {"name": "file", "arguments": 'th": "a.py"}'}}]}}]},
        {"choices": [], "usage": {"prompt_tokens": 12, "completion_tokens": 3}},
    ])
    gw = gateway(data_dir, fake)
    out = asyncio.run(drain(gw.stream_chat(
        "ollama/qwen2.5-coder:7b", [{"role": "user", "content": "look", "images": ["QUJD"]}],
        temperature=0.2, options={"num_ctx": 8192}, think=False, tools=[{"type": "function"}])))

    assert out[:3] == [("", "thinking..."), ("Hel", ""), ("lo", "")]
    tool_text = out[3][0]
    assert json.loads(tool_text.strip().removeprefix("<tool_call>").removesuffix("</tool_call>")) == \
        {"name": "read_file", "arguments": {"path": "a.py"}}
    assert gw.last_usage == {"prompt_tokens": 12, "completion_tokens": 3}

    (req,) = fake.chat_requests()
    assert req["token"] == TOKEN
    body = req["body"]
    assert body["model"] == "qwen2.5-coder:7b" and body["stream"] is True
    assert body["options"] == {"num_ctx": 8192}
    assert body["reasoning_effort"] == "none"
    assert body["tools"] == [{"type": "function"}]
    parts = body["messages"][0]["content"]  # screenshots become OpenAI image parts
    assert parts[1]["image_url"]["url"] == "data:image/jpeg;base64,QUJD"


def test_model_without_thinking_is_retried_without_reasoning_setting(data_dir):
    fake = FakeBrainito(chat_status=lambda body: 400 if "reasoning_effort" in body else 200,
                        chat_body='{"error": {"message": "model does not support thinking"}}')
    out = asyncio.run(drain(gateway(data_dir, fake).stream_chat("m", [{"role": "user", "content": "hi"}],
                                                                 temperature=0.2, think=False)))
    assert out == [("ok", "")]
    assert ["reasoning_effort" in r["body"] for r in fake.chat_requests()] == [True, False]


def test_gateway_without_ollama_is_unavailable(data_dir):
    fake = FakeBrainito(chat_status=502, chat_body='{"error": {"message": "Local provider unreachable"}}')
    with pytest.raises(BrainitoUnavailable):
        asyncio.run(drain(gateway(data_dir, fake).stream_chat("m", [], temperature=0.2)))


# --- UnifiedLLMClient routing -----------------------------------------------------------------------

def _client(data_dir, fake, fallback=True):
    cfg = EmilianoConfig()
    cfg.brainito.data_dir = str(data_dir)
    cfg.brainito.fallback_to_ollama = fallback
    client = UnifiedLLMClient(config=cfg)
    client.brainito = gateway(data_dir, fake)
    return client


def _collect(client):
    async def run():
        return [c async for c in client.stream_completion([{"role": "user", "content": "hi"}],
                                                          model_name="ollama/qwen2.5-coder:3b")]
    return asyncio.run(run())


def test_client_answers_through_brainito_when_running(data_dir):
    fake = FakeBrainito(chat_events=[{"choices": [{"delta": {"content": "from brainito"}}]},
                                     {"choices": [], "usage": {"prompt_tokens": 5, "completion_tokens": 2}}])
    client = _client(data_dir, fake)
    with patch("emiliano.direct.client.load_litellm") as load_litellm:
        assert _collect(client) == ["from brainito"]
    load_litellm.assert_not_called()
    assert client.last_usage == {"prompt_tokens": 5, "completion_tokens": 2}
    assert fake.chat_requests()[0]["body"]["options"]["num_ctx"] == client.ollama_num_ctx


def test_client_falls_back_to_ollama_when_brainito_is_not_running(data_dir):
    client = _client(data_dir, FakeBrainito(healthy=False))
    ollama_requests = []

    def fake_ollama(request):
        ollama_requests.append(str(request.url))
        return httpx.Response(200, text=json.dumps({"message": {"content": "direct"}, "done": True}))

    real_client = httpx.AsyncClient
    with patch("emiliano.direct.client.httpx.AsyncClient",
               lambda **kw: real_client(**{**kw, "transport": httpx.MockTransport(fake_ollama)})):
        assert _collect(client) == ["direct"]
    assert ollama_requests[-1] == "http://localhost:11434/api/chat"


def test_client_refuses_direct_ollama_when_fallback_is_off(data_dir):
    client = _client(data_dir, FakeBrainito(healthy=False), fallback=False)
    with pytest.raises(RuntimeError) as exc:
        _collect(client)
    assert "Brainito is not running" in str(exc.value)


def test_brainito_can_be_turned_off():
    cfg = EmilianoConfig()
    cfg.brainito.enabled = False
    assert UnifiedLLMClient(config=cfg).brainito is None


# --- model management -------------------------------------------------------------------------------

def test_model_management_goes_through_brainito(data_dir):
    fake = FakeBrainito()
    mgr = OllamaManager(gateway=gateway(data_dir, fake))

    async def run():
        loaded = await mgr.preload("qwen2.5-coder:7b", num_ctx=8192, keep_alive="30m")
        unloaded = await mgr.unload("qwen2.5-coder:7b")
        deleted = await mgr.delete_model("old:1b")
        progress = [p async for p in mgr.pull_model_stream("qwen2.5-coder:7b")]
        return loaded, unloaded, deleted, progress

    loaded, unloaded, deleted, progress = asyncio.run(run())
    assert (loaded, unloaded, deleted) == (True, True, True)
    assert progress[-1] == {"status": "success"}
    calls = [(r["method"], r["path"], (r["body"] or {}).get("name")) for r in fake.requests if r["path"] != "/health"]
    assert calls == [("POST", "/api/models/load", "qwen2.5-coder:7b"), ("POST", "/api/models/unload", "qwen2.5-coder:7b"),
                     ("DELETE", "/api/models/delete", "old:1b"), ("POST", "/api/models/pull", "qwen2.5-coder:7b")]
    assert all(r["token"] == TOKEN for r in fake.requests if r["path"] != "/health")


# --- Ollama pass-through (newer Brainito) -----------------------------------------------------------

def test_has_passthrough_is_detected_and_cached(data_dir):
    old, new = FakeBrainito(), FakeBrainito(passthrough=True)
    assert asyncio.run(gateway(data_dir, old).has_passthrough()) is False
    gw = gateway(data_dir, new)
    assert asyncio.run(gw.has_passthrough()) is True
    asyncio.run(gw.has_passthrough())
    assert [r["path"] for r in new.requests] == ["/ollama/api/version"]
    assert new.requests[0]["token"] == TOKEN


def test_client_sends_its_native_ollama_request_through_the_passthrough(data_dir):
    fake = FakeBrainito(passthrough=True)
    client = _client(data_dir, fake)
    assert _collect(client) == ["native ", "reply"]
    assert client.last_usage == {"prompt_tokens": 7, "completion_tokens": 2}
    (chat,) = [r for r in fake.requests if r["path"] == "/ollama/api/chat"]
    assert chat["token"] == TOKEN
    body = chat["body"]  # exactly what Ollama itself would get
    assert body["model"] == "qwen2.5-coder:3b" and body["stream"] is True
    assert body["options"]["num_ctx"] == client.ollama_num_ctx
    assert fake.chat_requests() == []  # the OpenAI-style route is not used


def test_read_only_queries_go_through_the_passthrough(data_dir):
    fake = FakeBrainito(passthrough=True)
    mgr = OllamaManager(gateway=gateway(data_dir, fake))

    async def run():
        return (await mgr.list_loaded(), await mgr.capabilities("ollama/qwen2.5-coder:7b"),
                await mgr.list_installed_models())

    loaded, caps, installed = asyncio.run(run())
    assert "qwen2.5-coder:7b" in loaded
    assert caps == ["completion", "tools"]
    assert installed == ["qwen2.5-coder:7b"]
    paths = [r["path"] for r in fake.requests if r["path"].startswith("/ollama/api/") and r["path"] != "/ollama/api/version"]
    assert paths == ["/ollama/api/ps", "/ollama/api/show", "/ollama/api/tags"]
    assert all(r["token"] == TOKEN for r in fake.requests if r["path"] != "/health")
