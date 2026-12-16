"""
Unified LLM Client supporting local models (Ollama, vLLM) and remote APIs (Anthropic, OpenAI, DeepSeek, Gemini).
Uses LiteLLM with streaming and dynamic fallback chains based on actual installed/configured capabilities.
"""

from __future__ import annotations

import asyncio
import json
import os
from typing import Any, AsyncGenerator, Callable, Dict, List, Optional, Tuple

import httpx

try:
    from loguru import logger
except ImportError:
    import logging
    logger = logging.getLogger("emiliano")

from ..core.config import EmilianoConfig
from .brainito import BrainitoGateway, BrainitoUnavailable
from .credentials import CredentialManager
from .ollama import OllamaManager

try:
    from ..core.reliability import CircuitBreaker, PromptCacheOptimizer, RetryPolicy, TokenBucketRateLimiter
except ImportError:
    try:
        from emiliano.core.reliability import CircuitBreaker, PromptCacheOptimizer, RetryPolicy, TokenBucketRateLimiter
    except ImportError:
        TokenBucketRateLimiter = None  # type: ignore
        RetryPolicy = None  # type: ignore
        CircuitBreaker = None  # type: ignore
        PromptCacheOptimizer = None  # type: ignore


os.environ["LITELLM_TELEMETRY"] = "False"
os.environ["LITELLM_DISABLE_REDACT_SECRETS"] = "true"


def load_litellm():
    """Imports and returns litellm. Imported lazily because it is slow, so it does not block CLI startup."""
    os.environ["LITELLM_TELEMETRY"] = "False"
    os.environ["LITELLM_DISABLE_REDACT_SECRETS"] = "true"
    # Use the bundled cost map instead of downloading it on every run
    os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
    try:
        import litellm
        litellm.telemetry = False
    except ImportError:
        raise RuntimeError("LiteLLM is not installed. Please install it with: uv pip install litellm")
    return litellm


def _sanitize_unicode(value: Any) -> Any:
    if isinstance(value, str):
        if value.isascii():
            return value
        return "".join(ch if not 0xD800 <= ord(ch) <= 0xDFFF else "\ufffd" for ch in value)
    if isinstance(value, list):
        return [_sanitize_unicode(item) for item in value]
    if isinstance(value, dict):
        return {key: _sanitize_unicode(item) for key, item in value.items()}
    return value


def to_openai_messages(messages: List[Dict]) -> List[Dict]:
    """
    Messages may carry screenshots as {"images": [base64 JPEG, ...]}, the format Ollama's /api/chat takes as-is.
    Cloud APIs (through litellm) want OpenAI-style content parts instead, so this converts those messages.
    """
    out = []
    for m in messages:
        images = m.get("images")
        if not images:
            out.append(m)
            continue
        parts = [{"type": "text", "text": m.get("content") or ""}]
        parts += [{"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}} for b64 in images]
        out.append({k: v for k, v in m.items() if k not in ("images", "content")} | {"content": parts})
    return out


class UnifiedLLMClient:
    _warned_direct = False  # "Brainito is not running" is logged once per process

    def __init__(
        self,
        ollama_base_url: str = "http://localhost:11434",
        fallback_chain: Optional[List[str]] = None,
        auto_start_ollama: bool = False,
        config: Optional[EmilianoConfig] = None,
        ollama_num_ctx: Optional[int] = None,
        rate_limiter: Optional[Any] = None,
        retry_policy: Optional[Any] = None,
        circuit_breaker: Optional[Any] = None,
    ):
        self.ollama_base_url = ollama_base_url.rstrip("/")
        self.fallback_chain = fallback_chain
        self.config = config
        self.idle_unload_timeout_seconds = (
            config.models.idle_unload_timeout_seconds if config and hasattr(config, "models") else None
        )
        # Explicit, so the window Ollama allocates matches the one context management budgets for
        self.ollama_num_ctx = ollama_num_ctx or (config.models.ollama_num_ctx if config else None)
        self.rate_limiter = rate_limiter
        self.retry_policy = retry_policy
        self.circuit_breaker = circuit_breaker
        # Set by stream_completion: the model that answered, and token counts when the provider reports them
        self.last_model: Optional[str] = None
        self.last_usage: Optional[Dict[str, int]] = None
        self._ollama_transport: Optional[httpx.AsyncBaseTransport] = None  # tests swap in a fake Ollama
        # Local-model replies and model management go through Brainito when it is running (config.brainito)
        self.brainito: Optional[BrainitoGateway] = BrainitoGateway.from_config(config) if config else None
        self.ollama_mgr = OllamaManager(
            base_url=self.ollama_base_url,
            auto_start=auto_start_ollama,
            gateway=self.brainito,
        )
        # Pass config so API keys stored in emiliano.yaml are found, not just env vars
        self.cred_mgr = CredentialManager(config=config)

    def _brainito_fallback(self) -> bool:
        section = getattr(self.config, "brainito", None)
        return True if section is None else bool(section.fallback_to_ollama)

    async def list_local_ollama_models(self) -> List[str]:
        """Queries local Ollama instance for installed models."""
        return await self.ollama_mgr.list_installed_models()

    async def get_viable_candidates(self, model_name: Optional[str] = None) -> List[Tuple[str, Optional[str]]]:
        """
        Determines viable (model_identifier, api_base) candidates.
        Skips remote providers that do not have credentials configured,
        and uses actual installed Ollama models instead of nonexistent hardcoded ones.
        """
        candidates: List[Tuple[str, Optional[str]]] = []

        # If user explicitly requested a model
        if model_name:
            target = model_name
            api_base = None
            if target.startswith("ollama/"):
                api_base = self.ollama_base_url
            elif "/" not in target:
                # Only treat a bare name as local when it really matches an installed model;
                # otherwise remote names like "gpt-4o" would be silently rerouted to Ollama.
                installed = await self.list_local_ollama_models()
                matched = self.ollama_mgr.match_installed(installed, target)
                if matched:
                    target = f"ollama/{matched}"
                    api_base = self.ollama_base_url
            candidates.append((target, api_base))
            return candidates

        # If explicit fallback chain was provided, filter it by viability
        if self.fallback_chain:
            installed = await self.list_local_ollama_models()
            for item in self.fallback_chain:
                if item.startswith("ollama/"):
                    model_part = item.removeprefix("ollama/")
                    # If this exact model is installed, or pick best installed
                    if model_part in installed:
                        candidates.append((item, self.ollama_base_url))
                    elif installed:
                        best = self.ollama_mgr.select_best_model(installed)
                        candidate_str = f"ollama/{best}"
                        if (candidate_str, self.ollama_base_url) not in candidates:
                            candidates.append((candidate_str, self.ollama_base_url))
                elif "deepseek" in item:
                    if self.cred_mgr.get_deepseek_key():
                        candidates.append((item, None))
                elif "anthropic" in item or "claude" in item:
                    if self.cred_mgr.get_anthropic_key():
                        candidates.append((item, None))
                elif "openai" in item or "gpt" in item:
                    if self.cred_mgr.get_openai_key():
                        candidates.append((item, None))
                elif "gemini" in item or "google" in item:
                    if self.cred_mgr.get_gemini_key():
                        candidates.append((item, None))

        # Dynamic fallback if candidates is still empty:
        if not candidates:
            # 1. Try local Ollama installed model
            installed = await self.list_local_ollama_models()
            if installed:
                best = self.ollama_mgr.select_best_model(installed)
                if best:
                    candidates.append((f"ollama/{best}", self.ollama_base_url))

            # 2. Check available API providers
            if self.cred_mgr.get_deepseek_key():
                candidates.append(("deepseek/deepseek-chat", None))
            if self.cred_mgr.get_anthropic_key():
                candidates.append(("anthropic/claude-opus-5-5", None))
            if self.cred_mgr.get_openai_key():
                candidates.append(("openai/gpt-4o", None))
            if self.cred_mgr.get_gemini_key():
                candidates.append(("gemini/gemini-2.5-pro", None))

        return candidates

    async def stream_completion(
        self,
        messages: List[Dict[str, str]],
        model_name: Optional[str] = None,
        temperature: float = 0.2,
        timeout: float = 120.0,
        on_reasoning: Optional[Callable[[str], None]] = None,
        think: Optional[bool] = None,
        tools: Optional[List[Dict[str, Any]]] = None,
    ) -> AsyncGenerator[str, None]:
        """
        Streams completion tokens, trying the requested model first or cascading down viable candidates.
        think=False turns off reasoning on local Ollama models (a greeting drops from ~45s to ~1s
        on a small thinking model); None leaves each model's default.
        tools allows passing OpenAI/Ollama compatible function calling schemas.
        """
        messages = _sanitize_unicode(messages)
        candidates = await self.get_viable_candidates(model_name=model_name)

        if not candidates:
            # Provide clear, actionable diagnostic
            installed_ollama = await self.list_local_ollama_models()
            ollama_ready = await self.ollama_mgr.is_service_ready()
            msg = (
                "No viable model providers available.\n"
                f"  • Ollama service status: {'Responding' if ollama_ready else 'Not responding at ' + self.ollama_base_url}\n"
                f"  • Ollama installed models: {installed_ollama if installed_ollama else 'None'}\n"
                "  • Remote API keys: None detected (set ANTHROPIC_API_KEY, OPENAI_API_KEY, DEEPSEEK_API_KEY, or GEMINI_API_KEY)\n"
                "To fix:\n"
                "  - Run: ollama pull qwen2.5-coder:7b (or any preferred local model)\n"
                "  - Or set an API key in your environment or emiliano.yaml"
            )
            raise RuntimeError(msg)

        last_error = None
        for target_model, api_base in candidates:
            logger.info(f"[LLM] Attempting completion with model: {target_model} (api_base={api_base})")
            try:
                self.last_model, self.last_usage = target_model, None
                if target_model.startswith("ollama/"):
                    deltas = self._stream_ollama(target_model, messages, api_base, temperature, think, timeout, tools=tools)
                else:
                    deltas = self._stream_litellm(target_model, messages, api_base, temperature, timeout)
                produced_content = False
                reasoning_chars = 0
                async for content, reasoning in deltas:
                    if reasoning:
                        reasoning_chars += len(reasoning)
                        if on_reasoning:
                            on_reasoning(reasoning)
                    if content:
                        produced_content = True
                        yield content
                if not produced_content:
                    # Thinking models (e.g. qwen3.5) can spend the whole run reasoning and never answer
                    detail = f" (it produced {reasoning_chars} chars of reasoning but no answer)" if reasoning_chars else ""
                    raise RuntimeError(f"Model {target_model} returned an empty response{detail}")
                return
            except (KeyboardInterrupt, asyncio.CancelledError):
                logger.info("[LLM] Completion cancelled by user.")
                raise
            except Exception as e:
                logger.warning(f"[LLM] Model {target_model} failed: {e}. Trying next viable candidate...")
                last_error = e

        if last_error:
            raise RuntimeError(f"All viable models failed. Last error: {last_error}")

    async def _stream_ollama(self, target_model: str, messages: List[Dict[str, str]], api_base: Optional[str],
                             temperature: float, think: Optional[bool],
                             timeout: float,
                             tools: Optional[List[Dict[str, Any]]] = None) -> AsyncGenerator[Tuple[str, str], None]:
        """Streams (content, reasoning) pairs from Ollama's /api/chat directly. Going through litellm would add
        its ~13 s import to the first local reply, and this HTTP API is all a local model needs."""
        options: Dict[str, object] = {
            "temperature": temperature,
            "repeat_penalty": 1.15,
            "repeat_last_n": 64,
        }
        if self.ollama_num_ctx:
            options["num_ctx"] = self.ollama_num_ctx
        payload: Dict[str, object] = {"model": target_model.removeprefix("ollama/"), "messages": messages,
                                      "stream": True, "options": options}
        if tools:
            payload["tools"] = tools
        if self.idle_unload_timeout_seconds is not None:
            payload["keep_alive"] = self.idle_unload_timeout_seconds
        if think is not None:
            payload["think"] = think

        try:
            from .lifecycle import ModelLifecycleGovernor
            ModelLifecycleGovernor.get_instance(config=self.config, ollama_mgr=self.ollama_mgr).touch(target_model)
        except Exception:
            pass

        # Through Brainito when it is running; directly to Ollama otherwise (or when a test fakes Ollama).
        # A Brainito with the Ollama pass-through gets this same request; an older one gets OpenAI-style chat.
        base_url, extra_headers, transport = (api_base or self.ollama_base_url), {}, self._ollama_transport
        if self.brainito is not None and self._ollama_transport is None:
            if await self.brainito.is_available() and await self.brainito.has_passthrough():
                base_url, extra_headers = self.brainito.ollama_url, self.brainito.headers()
                transport = self.brainito.transport
            elif await self.brainito.is_available():
                produced = False
                try:
                    async for content, reasoning in self.brainito.stream_chat(
                            target_model, messages, temperature=temperature, options=options, think=think,
                            tools=tools, timeout=timeout):
                        produced = True
                        yield content, reasoning
                    self.last_usage = self.brainito.last_usage or self.last_usage
                    return
                except BrainitoUnavailable as e:
                    if produced or not self._brainito_fallback():
                        raise
                    logger.warning(f"[LLM] {e}; answering through Ollama directly.")
            elif not self._brainito_fallback():
                raise RuntimeError(
                    "Brainito is not running, and brainito.fallback_to_ollama is off. Start Brainito "
                    "(brainito/Brainito-Desktop.bat) or set brainito.fallback_to_ollama: true.")
            elif not UnifiedLLMClient._warned_direct:
                UnifiedLLMClient._warned_direct = True
                logger.warning("[LLM] Brainito is not running; local models are used through Ollama directly, "
                               "so these runs will not appear in Brainito.")
        url = f"{base_url.rstrip('/')}/api/chat"
        # The read timeout applies per streamed line, so a model that takes long to load is still waited for
        async with httpx.AsyncClient(timeout=httpx.Timeout(timeout, connect=10.0),
                                     transport=transport) as client:
            async with client.stream("POST", url, json=payload, headers=extra_headers) as res:
                if res.status_code != 200:
                    body = (await res.aread()).decode("utf-8", errors="replace")
                    try:
                        body = json.loads(body).get("error", body)
                    except ValueError:
                        pass
                    if "does not support thinking" in str(body).lower():
                        logger.info(f"[LLM] Model {target_model} does not support thinking; retrying without 'think' parameter.")
                        payload.pop("think", None)
                        async with client.stream("POST", url, json=payload, headers=extra_headers) as res_retry:
                            if res_retry.status_code != 200:
                                retry_body = (await res_retry.aread()).decode("utf-8", errors="replace")
                                raise RuntimeError(f"Ollama returned HTTP {res_retry.status_code}: {str(retry_body)[:300]}")
                            async for line in res_retry.aiter_lines():
                                if not line.strip():
                                    continue
                                data = json.loads(line)
                                if data.get("error"):
                                    raise RuntimeError(f"Ollama error: {data['error']}")
                                message = data.get("message") or {}
                                content = message.get("content") or ""
                                thinking = message.get("thinking") or ""
                                tool_calls = message.get("tool_calls")
                                if tool_calls and isinstance(tool_calls, list):
                                    for tc in tool_calls:
                                        fn = tc.get("function") or {}
                                        fn_name = fn.get("name")
                                        fn_args = fn.get("arguments") or {}
                                        if fn_name:
                                            tool_block = f"\n<tool_call>{json.dumps({'name': fn_name, 'arguments': fn_args})}</tool_call>\n"
                                            content = (content + tool_block) if content else tool_block
                                yield content, thinking
                                if data.get("done"):
                                    if isinstance(data.get("eval_count"), int):
                                        self.last_usage = {"prompt_tokens": data.get("prompt_eval_count") or 0,
                                                           "completion_tokens": data["eval_count"]}
                                    return
                        return
                    raise RuntimeError(f"Ollama returned HTTP {res.status_code}: {str(body)[:300]}")
                async for line in res.aiter_lines():
                    if not line.strip():
                        continue
                    data = json.loads(line)
                    if data.get("error"):
                        raise RuntimeError(f"Ollama error: {data['error']}")
                    message = data.get("message") or {}
                    content = message.get("content") or ""
                    thinking = message.get("thinking") or ""

                    # Intercept native structured tool_calls from Ollama
                    tool_calls = message.get("tool_calls")
                    if tool_calls and isinstance(tool_calls, list):
                        for tc in tool_calls:
                            fn = tc.get("function") or {}
                            fn_name = fn.get("name")
                            fn_args = fn.get("arguments") or {}
                            if fn_name:
                                tool_block = f"\n<tool_call>{json.dumps({'name': fn_name, 'arguments': fn_args})}</tool_call>\n"
                                content = (content + tool_block) if content else tool_block

                    yield content, thinking
                    if data.get("done"):
                        if isinstance(data.get("eval_count"), int):
                            self.last_usage = {"prompt_tokens": data.get("prompt_eval_count") or 0,
                                               "completion_tokens": data["eval_count"]}
                        return

    async def _stream_litellm(self, target_model: str, messages: List[Dict[str, str]], api_base: Optional[str],
                              temperature: float, timeout: float) -> AsyncGenerator[Tuple[str, str], None]:
        """Streams (content, reasoning) pairs from a remote provider through litellm with rate limiting and circuit breakers."""
        if self.circuit_breaker and not self.circuit_breaker.is_available():
            raise RuntimeError(f"Circuit breaker for {target_model} is OPEN due to repeated failures.")

        if self.rate_limiter:
            await self.rate_limiter.acquire(estimated_tokens=800)

        litellm = load_litellm()
        # Current Claude models reject sampling parameters with a 400, so only
        # send temperature to other providers
        sampling = {} if self._is_anthropic_model(target_model) else {"temperature": temperature}

        async def _call_acompletion():
            return await litellm.acompletion(
                model=target_model,
                messages=to_openai_messages(messages),
                stream=True,
                api_base=api_base,
                api_key=self._provider_key(target_model),
                timeout=timeout,
                **sampling,
            )

        try:
            if self.retry_policy:
                response = await self.retry_policy.execute(_call_acompletion)
            else:
                response = await _call_acompletion()
        except Exception:
            if self.circuit_breaker:
                self.circuit_breaker.record_failure()
            raise

        try:
            async for chunk in response:
                if self.circuit_breaker:
                    self.circuit_breaker.record_success()
                usage = getattr(chunk, "usage", None)
                if usage is not None and isinstance(getattr(usage, "completion_tokens", None), int):
                    prompt = getattr(usage, "prompt_tokens", None)
                    details = getattr(usage, "prompt_tokens_details", None)
                    cached = getattr(details, "cached_tokens", 0) if details else 0
                    if not cached:
                        cached = getattr(usage, "cache_read_input_tokens", 0)
                    self.last_usage = {
                        "prompt_tokens": prompt if isinstance(prompt, int) else 0,
                        "completion_tokens": usage.completion_tokens,
                        "cached_tokens": cached or 0,
                    }
                if not chunk.choices:
                    continue
                delta = chunk.choices[0].delta
                yield delta.content or "", getattr(delta, "reasoning_content", None) or ""
        except Exception:
            if self.circuit_breaker:
                self.circuit_breaker.record_failure()
            raise

    @staticmethod
    def _is_anthropic_model(model_name: str) -> bool:
        m = model_name.lower()
        return not m.startswith("ollama/") and ("anthropic" in m or "claude" in m)

    def _provider_key(self, model_name: str) -> Optional[str]:
        """Returns the API key for the model's provider (env or config), or None for local models."""
        m = model_name.lower()
        if m.startswith("ollama/"):
            return None
        if "anthropic" in m or "claude" in m:
            return self.cred_mgr.get_anthropic_key()
        if "deepseek" in m:
            return self.cred_mgr.get_deepseek_key()
        if "openai" in m or "gpt" in m:
            return self.cred_mgr.get_openai_key()
        if "gemini" in m:
            return self.cred_mgr.get_gemini_key()
        return None
