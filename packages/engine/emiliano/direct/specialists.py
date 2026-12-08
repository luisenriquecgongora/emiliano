"""
Unified client for task-specialized auxiliary models (JEF-6AF80E6A):
- Embeddings: Local Ollama (/api/embed) or NVIDIA NIM / OpenAI-compatible (/embeddings)
- Reranking:  NVIDIA NIM / OpenAI-compatible (/rerank) with lightweight lexical fallback
- Document Parsing (OCR/PDF -> Markdown): NVIDIA NIM / Ollama (glm-ocr) with text fallback
"""

from __future__ import annotations

import math
import re
from typing import Any, Dict, List, Optional, Sequence

import httpx

from .ollama import OllamaManager

DEFAULT_NIM_BASE_URL = "https://integrate.api.nvidia.com/v1"


def _cosine_similarity(a: Sequence[float], b: Sequence[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


def _lexical_score(query: str, text: str) -> float:
    q_tokens = set(re.findall(r"[a-zA-Z0-9_]{2,}", query.lower()))
    if not q_tokens:
        return 0.0
    t_tokens = set(re.findall(r"[a-zA-Z0-9_]{2,}", text.lower()))
    return len(q_tokens & t_tokens) / len(q_tokens)


class SpecialistModelClient:
    """Routes embed, rerank, and document parse requests to Ollama or NVIDIA NIM."""

    def __init__(
        self,
        ollama_mgr: Optional[OllamaManager] = None,
        nim_base_url: str = DEFAULT_NIM_BASE_URL,
        nim_api_key: Optional[str] = None,
        timeout: float = 30.0,
    ):
        self.ollama_mgr = ollama_mgr or OllamaManager()
        self.nim_base_url = nim_base_url.rstrip("/")
        self.nim_api_key = nim_api_key
        self.timeout = timeout

    def _nim_headers(self) -> Dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.nim_api_key:
            headers["Authorization"] = f"Bearer {self.nim_api_key}"
        return headers

    async def embed(
        self,
        texts: List[str],
        model: str = "ollama/qwen3-embedding:0.6b",
        input_type: str = "query",
        dimensions: Optional[int] = None,
    ) -> List[List[float]]:
        """
        Computes embeddings via local Ollama ('ollama/...') or NVIDIA NIM ('nim/...').
        """
        if not texts:
            return []
        if model.startswith("nim/"):
            nim_model = model.removeprefix("nim/")
            payload: Dict[str, Any] = {
                "model": nim_model,
                "input": texts,
                "input_type": input_type,
                "encoding_format": "float",
            }
            if dimensions is not None:
                payload["dimensions"] = dimensions
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                res = await client.post(
                    f"{self.nim_base_url}/embeddings",
                    headers=self._nim_headers(),
                    json=payload,
                )
                res.raise_for_status()
                items = res.json().get("data", [])
                items.sort(key=lambda x: x.get("index", 0))
                return [item.get("embedding", []) for item in items]

        return await self.ollama_mgr.embed(
            model=model.removeprefix("ollama/"),
            texts=texts,
            dimensions=dimensions,
            timeout=self.timeout,
        )

    async def rerank(
        self,
        query: str,
        documents: List[str],
        model: Optional[str] = None,
        top_n: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """
        Scores and orders candidate documents for a query.
        Uses NVIDIA NIM /rerank when `model` starts with 'nim/' and a NIM key/local endpoint is available,
        otherwise falls back to fast deterministic lexical scoring (zero external dependency).
        Returns: [{"index": int, "score": float, "text": str}, ...] sorted descending by score.
        """
        if not documents:
            return []
        limit = top_n if top_n is not None else len(documents)

        if model and model.startswith("nim/"):
            nim_model = model.removeprefix("nim/")
            payload = {
                "model": nim_model,
                "query": {"text": query},
                "passages": [{"text": d} for d in documents],
                "truncate": "END",
            }
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                res = await client.post(
                    f"{self.nim_base_url}/rerank",
                    headers=self._nim_headers(),
                    json=payload,
                )
                res.raise_for_status()
                rankings = res.json().get("rankings", [])
                out = [
                    {
                        "index": int(r["index"]),
                        "score": float(r.get("logit", r.get("score", 0.0))),
                        "text": documents[int(r["index"])],
                    }
                    for r in rankings
                    if 0 <= int(r["index"]) < len(documents)
                ]
                out.sort(key=lambda x: x["score"], reverse=True)
                return out[:limit]

        scored = [
            {"index": i, "score": _lexical_score(query, doc), "text": doc}
            for i, doc in enumerate(documents)
        ]
        scored.sort(key=lambda x: x["score"], reverse=True)
        return scored[:limit]

    async def rank_by_embeddings(
        self,
        query: str,
        documents: List[str],
        model: str = "ollama/qwen3-embedding:0.6b",
        top_n: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """Convenience helper: embeds query + docs and returns top_n ranked by cosine similarity."""
        if not documents:
            return []
        vectors = await self.embed([query, *documents], model=model)
        if len(vectors) != len(documents) + 1:
            return await self.rerank(query, documents, model=None, top_n=top_n)
        q_vec, doc_vecs = vectors[0], vectors[1:]
        scored = [
            {"index": i, "score": _cosine_similarity(q_vec, vec), "text": documents[i]}
            for i, vec in enumerate(doc_vecs)
        ]
        scored.sort(key=lambda x: x["score"], reverse=True)
        return scored[: (top_n if top_n is not None else len(documents))]
