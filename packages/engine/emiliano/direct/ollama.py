"""
Ollama service and model discovery manager.
Handles local executable detection, service readiness polling, auto-start,
and dynamic model selection from installed models.
"""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, AsyncGenerator, Dict, List, Optional, Tuple, Union

import httpx
try:
    from loguru import logger
except ImportError:
    import logging
    logger = logging.getLogger("emiliano")


class OllamaManager:
    """Manages Ollama executable discovery, lifecycle, and model querying."""

    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        auto_start: bool = False,
        timeout: float = 3.0,
        gateway: Optional[Any] = None,
    ):
        self.base_url = base_url.rstrip("/")
        self.auto_start = auto_start
        self.timeout = timeout
        # A BrainitoGateway: when Brainito is running, loading, unloading and downloading go through it
        self.gateway = gateway

    async def _via_brainito(self) -> bool:
        return self.gateway is not None and await self.gateway.is_available()

    async def _endpoint(self) -> Tuple[str, Dict[str, str]]:
        """Where Ollama's API is: Brainito's pass-through when it runs and has one, else Ollama itself."""
        self._transport = None
        if await self._via_brainito() and await self.gateway.has_passthrough():
            self._transport = self.gateway.transport  # tests fake Brainito; None in real use
            return self.gateway.ollama_url, self.gateway.headers()
        return self.base_url, {}

    def _client(self, timeout) -> httpx.AsyncClient:
        return httpx.AsyncClient(timeout=timeout, transport=getattr(self, "_transport", None))

    @staticmethod
    def find_executable() -> Optional[str]:
        """Locates the ollama binary on PATH or standard platform installation paths."""
        found = shutil.which("ollama")
        if found:
            return found

        # Standard installation directories
        candidates = []
        if sys.platform == "win32":
            local_appdata = os.environ.get("LOCALAPPDATA", "")
            program_files = os.environ.get("ProgramFiles", "")
            if local_appdata:
                candidates.append(Path(local_appdata) / "Programs" / "Ollama" / "ollama.exe")
            if program_files:
                candidates.append(Path(program_files) / "Ollama" / "ollama.exe")
        else:
            candidates.extend([
                Path("/usr/local/bin/ollama"),
                Path("/usr/bin/ollama"),
                Path.home() / ".local" / "bin" / "ollama",
            ])

        for c in candidates:
            if c.is_file():
                return str(c)

        return None

    async def is_service_ready(self) -> bool:
        """Checks if the Ollama HTTP API is responding."""
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                res = await client.get(f"{self.base_url}/api/tags")
                return res.status_code == 200
        except Exception:
            return False

    async def ensure_service_running(self) -> bool:
        """
        Ensures Ollama service is running. If not running and auto_start is True,
        attempts to start 'ollama serve' without spawning duplicate instances.
        """
        if await self.is_service_ready():
            return True

        if not self.auto_start:
            return False

        exe = self.find_executable()
        if not exe:
            logger.debug("[Ollama] Cannot auto-start: ollama executable not found.")
            return False

        logger.info(f"[Ollama] Starting Ollama daemon ({exe} serve)...")
        try:
            # Spawn background process
            subprocess.Popen(
                [exe, "serve"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                stdin=subprocess.DEVNULL,
                start_new_session=True if sys.platform != "win32" else False,
            )
        except Exception as e:
            logger.warning(f"[Ollama] Failed to spawn Ollama daemon: {e}")
            return False

        # Poll readiness with bounded retries
        for attempt in range(8):
            await asyncio.sleep(1.0)
            if await self.is_service_ready():
                logger.info("[Ollama] Service successfully started and ready.")
                return True

        logger.warning("[Ollama] Timed out waiting for Ollama service to become ready.")
        return False

    async def preload(self, model: str, num_ctx: Optional[int] = None, timeout: float = 180.0,
                      keep_alive: Optional[Union[int, str]] = None) -> bool:
        """Has Ollama load the model into memory now: an empty prompt only loads it. Uses the same context
        window as later calls ask for, since a different num_ctx would make Ollama load the model again.
        keep_alive sets how long it stays loaded (-1 = until unloaded); None keeps Ollama's default.
        Through Brainito, which loads with its own context window setting (BRAINITO_NUM_CTX, default 8192)."""
        if await self._via_brainito():
            return await self.gateway.load(model, keep_alive=keep_alive, timeout=timeout)
        payload: dict = {"model": model, "prompt": ""}
        if num_ctx:
            payload["options"] = {"num_ctx": num_ctx}
        if keep_alive is not None:
            payload["keep_alive"] = keep_alive
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                res = await client.post(f"{self.base_url}/api/generate", json=payload)
                return res.status_code == 200
        except Exception as e:
            logger.debug(f"[Ollama] Preloading {model} failed: {e}")
            return False

    async def unload(self, model: str) -> bool:
        """Frees the memory (VRAM and RAM) a loaded model holds; it loads again on next use."""
        if await self._via_brainito():
            return await self.gateway.unload(model)
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                res = await client.post(f"{self.base_url}/api/generate", json={"model": model, "keep_alive": 0})
                return res.status_code == 200
        except Exception as e:
            logger.debug(f"[Ollama] Unloading {model} failed: {e}")
            return False

    async def unload_all(self) -> List[str]:
        """Frees memory for all loaded models. Returns list of unloaded model names."""
        loaded = await self.list_loaded()
        unloaded: List[str] = []
        for name in loaded.keys():
            if await self.unload(name):
                unloaded.append(name)
        return unloaded

    async def pull_model_stream(self, model: str) -> AsyncGenerator[Dict, None]:
        """Streams download progress dictionaries from Ollama's /api/pull (through Brainito when it runs)."""
        if await self._via_brainito():
            async for progress in self.gateway.pull_stream(model):
                yield progress
            return
        url = f"{self.base_url}/api/pull"
        async with httpx.AsyncClient(timeout=None) as client:
            async with client.stream("POST", url, json={"model": model, "stream": True}) as response:
                if response.status_code != 200:
                    err = await response.aread()
                    raise RuntimeError(f"Ollama pull failed ({response.status_code}): {err.decode(errors='replace')}")
                async for line in response.aiter_lines():
                    if line.strip():
                        try:
                            yield json.loads(line)
                        except json.JSONDecodeError:
                            continue

    async def delete_model(self, model: str) -> bool:
        """Deletes an installed model from local storage (through Brainito when it runs)."""
        if await self._via_brainito():
            return await self.gateway.delete(model)
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                res = await client.request("DELETE", f"{self.base_url}/api/delete", json={"model": model})
                return res.status_code == 200
        except Exception as e:
            logger.debug(f"[Ollama] Deleting {model} failed: {e}")
            return False

    async def list_loaded(self) -> Dict[str, Dict]:
        """Models in memory now (/api/ps): name -> {sizeBytes, vramBytes, expiresAt}."""
        try:
            base, headers = await self._endpoint()
            async with self._client(self.timeout) as client:
                res = await client.get(f"{base}/api/ps", headers=headers)
                if res.status_code == 200:
                    return {m["name"]: {"sizeBytes": m.get("size", 0), "vramBytes": m.get("size_vram", 0),
                                        "expiresAt": m.get("expires_at")}
                            for m in res.json().get("models", []) if m.get("name")}
        except Exception as e:
            logger.debug(f"[Ollama] Error querying /api/ps: {e}")
        return {}

    async def list_model_details(self) -> List[Dict]:
        """Installed models with size and tool support: [{name, sizeBytes, tools}]. tools is None when this
        Ollama does not report capabilities (older than 0.6)."""
        try:
            base, headers = await self._endpoint()
            async with self._client(self.timeout) as client:
                res = await client.get(f"{base}/api/tags", headers=headers)
                if res.status_code == 200:
                    out = []
                    for m in res.json().get("models", []):
                        if not m.get("name"):
                            continue
                        caps = m.get("capabilities")
                        out.append({"name": m["name"], "sizeBytes": m.get("size", 0),
                                    "tools": ("tools" in caps) if isinstance(caps, list) else None})
                    return out
        except Exception as e:
            logger.debug(f"[Ollama] Error querying /api/tags: {e}")
        return []

    async def capabilities(self, model: str) -> List[str]:
        """What a model can do according to Ollama (/api/show): e.g. ["completion", "tools", "vision"].
        Empty when unknown (older Ollama, model not installed, service down)."""
        try:
            base, headers = await self._endpoint()
            async with self._client(self.timeout) as client:
                res = await client.post(f"{base}/api/show", json={"model": model.removeprefix("ollama/")},
                                        headers=headers)
                if res.status_code == 200:
                    caps = res.json().get("capabilities")
                    return [str(c) for c in caps] if isinstance(caps, list) else []
        except Exception as e:
            logger.debug(f"[Ollama] Error querying /api/show for {model}: {e}")
        return []

    async def list_installed_models(self) -> List[str]:
        """Queries /api/tags and returns installed model names."""
        try:
            base, headers = await self._endpoint()
            async with self._client(self.timeout) as client:
                res = await client.get(f"{base}/api/tags", headers=headers)
                if res.status_code == 200:
                    data = res.json()
                    models = [m.get("name") for m in data.get("models", []) if m.get("name")]
                    return models
        except Exception as e:
            logger.debug(f"[Ollama] Error querying /api/tags: {e}")
        return []

    @staticmethod
    def match_installed(installed_models: List[str], requested_model: str) -> Optional[str]:
        """
        Returns the installed model matching requested_model exactly, or by partial name
        (e.g. "qwen3.5" matches "qwen3.5:2b"). Returns None when nothing matches, so callers
        can tell a genuine local model apart from a remote model name.
        """
        req_clean = requested_model.lower().removeprefix("ollama/")
        for m in installed_models:
            if m.lower() == req_clean:
                return m
        for m in installed_models:
            if req_clean in m.lower():
                return m
        return None

    def select_best_model(self, installed_models: List[str], requested_model: Optional[str] = None) -> Optional[str]:
        """
        Selects an installed model:
        1. If requested_model matches or is a prefix/suffix of an installed model, returns it.
        2. Otherwise ranks installed models, preferring coding/instruction models.
        3. Returns the first installed model as fallback, or None if list is empty.
        """
        if not installed_models:
            return None

        if requested_model:
            matched = self.match_installed(installed_models, requested_model)
            if matched:
                return matched

        # Priority keywords for automatic selection (coding tasks first)
        keywords = ["coder", "code", "deepseek", "qwen", "llama", "mistral", "instruct"]
        for kw in keywords:
            for m in installed_models:
                if kw in m.lower():
                    return m

        return installed_models[0]

    async def embed(
        self,
        model: str,
        texts: Union[str, List[str]],
        dimensions: Optional[int] = None,
        timeout: Optional[float] = None,
    ) -> List[List[float]]:
        """
        Generates vector embeddings using Ollama's /api/embed endpoint (works with
        qwen3-embedding, bge-m3, snowflake-arctic-embed2, nomic-embed-text).
        """
        payload: Dict[str, object] = {
            "model": model.removeprefix("ollama/"),
            "input": texts,
        }
        if dimensions is not None:
            payload["dimensions"] = dimensions
        base, headers = await self._endpoint()
        async with self._client(timeout or max(self.timeout, 30.0)) as client:
            res = await client.post(f"{base}/api/embed", json=payload, headers=headers)
            res.raise_for_status()
            data = res.json()
            embeddings = data.get("embeddings")
            if isinstance(embeddings, list):
                return embeddings
            single = data.get("embedding")
            if isinstance(single, list):
                return [single]
            return []

    @staticmethod
    def resolve_num_ctx(
        model: str,
        default_num_ctx: int = 8192,
        overrides: Optional[Dict[str, int]] = None,
        vram_bytes: int = 0,
    ) -> int:
        """
        Resolves the context window for a local Ollama model.
        Hybrid Mamba-2 MoE models (e.g. nemotron-3.5-lightning) use much smaller KV caches
        than dense Transformers and safely scale to 32K on 24GB+ VRAM GPUs unless overridden.
        """
        clean = model.lower().removeprefix("ollama/")
        if overrides:
            for key, val in overrides.items():
                k_clean = key.lower().removeprefix("ollama/")
                if k_clean == clean or clean.startswith(f"{k_clean}:"):
                    return int(val)
        gb = 1024 * 1024 * 1024
        if "nemotron-3.5-lightning" in clean or "qwen3-coder:30b" in clean:
            if vram_bytes >= 22 * gb:
                return max(default_num_ctx, 32768)
        elif "nemotron-3-nano" in clean and vram_bytes >= 8 * gb:
            return max(default_num_ctx, 16384)
        return default_num_ctx
