"""
Brainito gateway client.

Brainito (sibling project `brainito`) is the user's local model control panel: a desktop app with a loopback
FastAPI gateway in front of Ollama that records every run (history, live view) and manages models. When it is
running, Emiliano sends its local-model replies and model loading, unloading and downloading through it, so
Brainito sees and manages everything that runs on the local models.

Where things are:
- Gateway: http://127.0.0.1:<port>, the port from Brainito's settings.json (default 11436).
- Access key: <data dir>/api_token, created by the Brainito desktop app. Every request except /health needs it,
  in the X-Brainito-Token header. It is read when needed, sent only to the loopback gateway, and never logged.
- Data dir: %APPDATA%\\com.plaatoos.brainito on Windows (Tauri's app data folder), the platform equivalent
  elsewhere.

Brainito serves Ollama's own API under /ollama/api/* (its "pass-through"): requests and replies are exactly
Ollama's, so options such as num_ctx, think and keep_alive, images and native tool calls behave the same as with
Ollama directly, and Brainito records the run. Emiliano uses it for chat and read-only queries when it is there.
Older Brainito versions without it get chat through the OpenAI-compatible /v1/chat/completions instead.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Any, AsyncGenerator, Dict, List, Optional, Tuple, Union

import httpx

try:
    from loguru import logger
except ImportError:  # pragma: no cover
    import logging
    logger = logging.getLogger(__name__)

DEFAULT_PORT = 11436
APP_ID = "com.plaatoos.brainito"
# Same check as the Brainito desktop app applies to the file it writes
_TOKEN_RE = re.compile(r"^[0-9a-fA-F]{32,128}$")
# Health checks are cached so each reply does not pay for one
AVAILABILITY_TTL_S = 15.0


class BrainitoUnavailable(RuntimeError):
    """Brainito could not be reached (not running, or the connection dropped before any output)."""


def default_data_dir() -> Optional[Path]:
    """Brainito's data folder: Tauri's app data directory for its app id. None if the home folder is unknown."""
    try:
        return _default_data_dir()
    except RuntimeError:  # Path.home() with no HOME/USERPROFILE
        return None


def _default_data_dir() -> Path:
    if sys.platform == "win32":
        base = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
        return Path(base) / APP_ID
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / APP_ID
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share") / APP_ID


class BrainitoGateway:
    _shared: Dict[Tuple[Optional[str], str], "BrainitoGateway"] = {}

    def __init__(self, url: Optional[str] = None, data_dir: Optional[Union[str, Path]] = None,
                 transport: Optional[httpx.AsyncBaseTransport] = None):
        self._data_dir = Path(data_dir) if data_dir else None
        self._url = url.rstrip("/") if url else None
        self.transport = transport  # tests swap in a fake Brainito
        self._availability: Optional[Tuple[float, bool]] = None
        self._passthrough: Optional[bool] = None  # whether this Brainito serves /ollama/api/*
        self.last_usage: Optional[Dict[str, int]] = None

    @classmethod
    def from_config(cls, config: Any) -> Optional["BrainitoGateway"]:
        """The shared gateway for config.brainito, or None when Brainito is turned off."""
        section = getattr(config, "brainito", None)
        if section is None or not section.enabled:
            return None
        key = (section.url, str(section.data_dir or ""))
        if key not in cls._shared:
            cls._shared[key] = cls(url=section.url, data_dir=section.data_dir)
        return cls._shared[key]

    # --- location and access key -------------------------------------------------------------------

    @property
    def data_dir(self) -> Optional[Path]:
        """The configured folder, else Brainito's default one (looked up when needed)."""
        return self._data_dir or default_data_dir()

    @property
    def url(self) -> str:
        if self._url:
            return self._url
        port = DEFAULT_PORT
        try:
            if self.data_dir is None:
                raise OSError("no data folder")
            settings = json.loads((self.data_dir / "settings.json").read_text(encoding="utf-8"))
            value = int(settings.get("port") or DEFAULT_PORT)
            if 1 <= value <= 65535:
                port = value
        except (OSError, ValueError, TypeError, AttributeError):
            pass
        return f"http://127.0.0.1:{port}"

    def token(self) -> Optional[str]:
        """The access key from Brainito's api_token file, or None if it is missing or malformed."""
        if self.data_dir is None:
            return None
        try:
            value = (self.data_dir / "api_token").read_text(encoding="utf-8").strip()
        except OSError:
            return None
        return value if _TOKEN_RE.fullmatch(value) else None

    @property
    def ollama_url(self) -> str:
        """Base URL of Brainito's Ollama pass-through: Ollama's API paths go after it (/api/chat, ...)."""
        return f"{self.url}/ollama"

    def headers(self) -> Dict[str, str]:
        token = self.token()
        if not token:
            raise BrainitoUnavailable(f"Brainito's access key was not found in {self.data_dir}")
        return {"X-Brainito-Token": token}

    def _client(self, timeout: Union[float, httpx.Timeout]) -> httpx.AsyncClient:
        return httpx.AsyncClient(timeout=timeout, transport=self.transport)

    # --- availability ------------------------------------------------------------------------------

    async def is_available(self, force: bool = False) -> bool:
        """True when Brainito answers /health and its access key is present. Cached for a few seconds."""
        now = time.monotonic()
        if not force and self._availability and now - self._availability[0] < AVAILABILITY_TTL_S:
            return self._availability[1]
        ok = False
        if self.token():
            try:
                async with self._client(2.0) as client:
                    res = await client.get(f"{self.url}/health")
                    ok = res.status_code == 200 and (res.json() or {}).get("service") == "brainito"
            except (httpx.HTTPError, ValueError):
                ok = False
        self._availability = (now, ok)
        self._passthrough = None  # checked again for the Brainito that answered
        return ok

    async def has_passthrough(self) -> bool:
        """True when this Brainito serves Ollama's API under /ollama (checked once per availability check)."""
        if self._passthrough is None:
            try:
                async with self._client(3.0) as client:
                    res = await client.get(f"{self.ollama_url}/api/version", headers=self.headers())
                    self._passthrough = res.status_code == 200
            except (httpx.HTTPError, BrainitoUnavailable):
                self._passthrough = False
        return self._passthrough

    def mark_unavailable(self) -> None:
        self._availability = (time.monotonic(), False)

    # --- chat --------------------------------------------------------------------------------------

    async def stream_chat(self, model: str, messages: List[Dict[str, Any]], *, temperature: float,
                          options: Optional[Dict[str, Any]] = None, think: Optional[bool] = None,
                          tools: Optional[List[Dict[str, Any]]] = None,
                          timeout: float = 300.0) -> AsyncGenerator[Tuple[str, str], None]:
        """
        Streams (content, reasoning) pairs from Brainito's /v1/chat/completions. Native tool calls are
        returned as <tool_call>{"name", "arguments"}</tool_call> text, the same as the direct Ollama path, so
        the agent loop parses both alike. Sets last_usage when the stream reports token counts.
        """
        from .client import to_openai_messages  # client imports this module

        self.last_usage = None
        payload: Dict[str, Any] = {
            "model": model.removeprefix("ollama/"),
            "messages": to_openai_messages(messages),
            "stream": True,
            "stream_options": {"include_usage": True},
            "temperature": temperature,
        }
        if options:
            payload["options"] = options
        if tools:
            payload["tools"] = tools
        if think is False:
            payload["reasoning_effort"] = "none"  # Ollama's OpenAI API equivalent of think: false
        elif think is True:
            payload["reasoning_effort"] = "medium"

        try:
            async for pair in self._stream_chat_once(payload, timeout):
                yield pair
        except _ThinkingUnsupported:
            payload.pop("reasoning_effort", None)
            async for pair in self._stream_chat_once(payload, timeout):
                yield pair

    async def _stream_chat_once(self, payload: Dict[str, Any], timeout: float) -> AsyncGenerator[Tuple[str, str], None]:
        headers = self.headers()
        tool_calls: Dict[int, Dict[str, str]] = {}
        try:
            # The read timeout applies per streamed chunk, so a model that takes long to load is still waited for
            async with self._client(httpx.Timeout(timeout, connect=5.0)) as client:
                async with client.stream("POST", f"{self.url}/v1/chat/completions", json=payload,
                                         headers=headers) as res:
                    if res.status_code != 200:
                        body = (await res.aread()).decode("utf-8", errors="replace")
                        detail = _error_text(body)
                        if res.status_code == 502:
                            raise BrainitoUnavailable(f"Brainito could not reach Ollama: {detail[:300]}")
                        if "think" in detail.lower() or "reasoning" in detail.lower():
                            raise _ThinkingUnsupported(detail)
                        raise RuntimeError(f"Brainito returned HTTP {res.status_code}: {detail[:300]}")
                    async for line in res.aiter_lines():
                        line = line.strip()
                        if not line.startswith("data:"):
                            continue
                        data_text = line[5:].strip()
                        if data_text == "[DONE]":
                            break
                        try:
                            data = json.loads(data_text)
                        except ValueError:
                            continue
                        if data.get("error"):
                            raise RuntimeError(f"Brainito error: {_error_text(json.dumps(data))}")
                        usage = data.get("usage")
                        if isinstance(usage, dict) and isinstance(usage.get("completion_tokens"), int):
                            self.last_usage = {"prompt_tokens": int(usage.get("prompt_tokens") or 0),
                                               "completion_tokens": usage["completion_tokens"]}
                        for choice in data.get("choices") or []:
                            delta = choice.get("delta") or {}
                            _merge_tool_calls(tool_calls, delta.get("tool_calls"))
                            content = delta.get("content") or ""
                            reasoning = delta.get("reasoning") or delta.get("reasoning_content") or ""
                            if content or reasoning:
                                yield content, reasoning
        except httpx.ConnectError as e:
            self.mark_unavailable()
            raise BrainitoUnavailable(f"Brainito is not reachable at {self.url}: {e}") from e
        if tool_calls:
            yield "".join(_tool_call_block(tool_calls[i]) for i in sorted(tool_calls)), ""

    # --- model management --------------------------------------------------------------------------

    async def load(self, model: str, keep_alive: Optional[Union[int, str]] = None, timeout: float = 180.0) -> bool:
        body: Dict[str, Any] = {"name": model.removeprefix("ollama/")}
        if keep_alive is not None:
            body["keep_alive"] = keep_alive
        return await self._post_ok("/api/models/load", body, timeout)

    async def unload(self, model: str) -> bool:
        return await self._post_ok("/api/models/unload", {"name": model.removeprefix("ollama/")}, 30.0)

    async def delete(self, model: str) -> bool:
        try:
            async with self._client(30.0) as client:
                res = await client.request("DELETE", f"{self.url}/api/models/delete", headers=self.headers(),
                                           json={"name": model.removeprefix("ollama/")})
                return res.status_code == 200
        except (httpx.HTTPError, BrainitoUnavailable) as e:
            logger.debug(f"[Brainito] delete failed: {e}")
            return False

    async def pull_stream(self, model: str) -> AsyncGenerator[Dict[str, Any], None]:
        """Download progress, in Ollama's /api/pull format, which Brainito passes through."""
        async with self._client(None) as client:
            async with client.stream("POST", f"{self.url}/api/models/pull", headers=self.headers(),
                                     json={"name": model.removeprefix("ollama/")}) as res:
                if res.status_code != 200:
                    err = (await res.aread()).decode("utf-8", errors="replace")
                    raise RuntimeError(f"Brainito pull failed ({res.status_code}): {err[:300]}")
                async for line in res.aiter_lines():
                    if line.strip():
                        try:
                            yield json.loads(line)
                        except ValueError:
                            continue

    async def _post_ok(self, path: str, body: Dict[str, Any], timeout: float) -> bool:
        try:
            async with self._client(timeout) as client:
                res = await client.post(f"{self.url}{path}", json=body, headers=self.headers())
                return res.status_code == 200
        except (httpx.HTTPError, BrainitoUnavailable) as e:
            logger.debug(f"[Brainito] {path} failed: {e}")
            return False


class _ThinkingUnsupported(RuntimeError):
    """The model rejected the reasoning setting; the request is retried without it."""


def _error_text(body: str) -> str:
    try:
        data = json.loads(body)
    except ValueError:
        return body
    err = data.get("error") if isinstance(data, dict) else None
    if isinstance(err, dict):
        return str(err.get("message") or err)
    return str(err or body)


def _merge_tool_calls(acc: Dict[int, Dict[str, str]], deltas: Any) -> None:
    """OpenAI streams a tool call in pieces: name and arguments arrive split across chunks, keyed by index."""
    if not isinstance(deltas, list):
        return
    for raw in deltas:
        if not isinstance(raw, dict):
            continue
        entry = acc.setdefault(int(raw.get("index") or 0), {"name": "", "arguments": ""})
        fn = raw.get("function") or {}
        if fn.get("name"):
            entry["name"] += str(fn["name"])
        if fn.get("arguments"):
            args = fn["arguments"]
            entry["arguments"] += args if isinstance(args, str) else json.dumps(args)


def _tool_call_block(call: Dict[str, str]) -> str:
    if not call["name"]:
        return ""
    try:
        args = json.loads(call["arguments"]) if call["arguments"] else {}
    except ValueError:
        args = {"raw": call["arguments"]}
    return f"\n<tool_call>{json.dumps({'name': call['name'], 'arguments': args})}</tool_call>\n"
