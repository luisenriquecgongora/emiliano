"""Tests for NVIDIA Nemotron 3.5 & task-specialized model catalog, VRAM fit, and SpecialistModelClient (JEF-6AF80E6A)."""

import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from emiliano.core.config import EmilianoConfig
from emiliano.direct.hardware import (
    FIT_GPU,
    GB,
    Hardware,
    recommend_for_role,
    suggest_downloads,
)
from emiliano.direct.ollama import OllamaManager
from emiliano.direct.specialists import SpecialistModelClient

LAPTOP_4GB = Hardware(gpu_name="GTX 1650", vram_bytes=4 * GB, ram_bytes=16 * GB)
MID_12GB = Hardware(gpu_name="RTX 4070", vram_bytes=12 * GB, ram_bytes=32 * GB)
PRO_24GB = Hardware(gpu_name="RTX 4090", vram_bytes=24 * GB, ram_bytes=64 * GB)


class TestSpecialistCatalogAndHardwareFit(unittest.TestCase):
    def test_lightning_recommended_on_24gb_with_coresidency_note(self):
        suggestions = suggest_downloads([], PRO_24GB)
        lightning = next((s for s in suggestions if s["name"] == "nemotron-3.5-lightning"), None)
        self.assertIsNotNone(lightning)
        self.assertEqual(lightning["fit"], FIT_GPU)
        self.assertTrue(lightning["isMoe"])
        self.assertEqual(lightning["activeParamsB"], 3.0)
        self.assertIn("coResidencyNote", lightning)

    def test_lightning_excluded_as_too_big_on_4gb_laptop(self):
        suggestions = suggest_downloads([], LAPTOP_4GB)
        names = [s["name"] for s in suggestions]
        self.assertNotIn("nemotron-3.5-lightning", names)
        self.assertIn("qwen3:4b", names)

    def test_recommend_for_role_embed_and_parse(self):
        embeds = recommend_for_role("embed", MID_12GB, installed=["bge-m3"])
        self.assertTrue(embeds)
        # Installed model floats to top
        self.assertEqual(embeds[0]["name"], "bge-m3")
        self.assertTrue(embeds[0]["installed"])
        names = [e["name"] for e in embeds]
        self.assertIn("qwen3-embedding:4b", names)
        self.assertIn("nvidia/nemotron-3.5-embed-8b", names)

        # Exclude NIM when offline-only requested
        offline_embeds = recommend_for_role("embed", LAPTOP_4GB, include_nim=False)
        self.assertTrue(all(e["runtime"] == "ollama" for e in offline_embeds))

        parsers = recommend_for_role("parse_ocr", LAPTOP_4GB)
        parser_names = [p["name"] for p in parsers]
        self.assertIn("glm-ocr", parser_names)
        self.assertIn("nvidia/nemotron-3.5-parse", parser_names)

    def test_dynamic_num_ctx_resolution(self):
        self.assertEqual(
            OllamaManager.resolve_num_ctx("nemotron-3.5-lightning", default_num_ctx=8192, vram_bytes=24 * GB),
            32768,
        )
        self.assertEqual(
            OllamaManager.resolve_num_ctx("nemotron-3.5-lightning", default_num_ctx=8192, vram_bytes=8 * GB),
            8192,
        )
        self.assertEqual(
            OllamaManager.resolve_num_ctx(
                "nemotron-3.5-lightning",
                default_num_ctx=8192,
                overrides={"nemotron-3.5-lightning": 65536},
                vram_bytes=24 * GB,
            ),
            65536,
        )

    def test_config_roles_defaults_backwards_compatible(self):
        cfg = EmilianoConfig()
        self.assertEqual(cfg.models.ollama_num_ctx, 8192)
        self.assertEqual(cfg.models.model_num_ctx, {})
        self.assertIsNone(cfg.models.roles.embed)
        self.assertTrue(cfg.models.nvidia_nim_base_url.startswith("https://"))


class TestSpecialistModelClient(unittest.IsolatedAsyncioTestCase):
    async def test_ollama_embed_mock(self):
        mgr = OllamaManager(base_url="http://localhost:11434")
        fake_res = MagicMock()
        fake_res.raise_for_status = MagicMock()
        fake_res.json.return_value = {"embeddings": [[0.1, 0.9], [0.9, 0.1]]}

        fake_client = AsyncMock()
        fake_client.post = AsyncMock(return_value=fake_res)
        fake_client.__aenter__ = AsyncMock(return_value=fake_client)
        fake_client.__aexit__ = AsyncMock(return_value=None)

        with patch("emiliano.direct.ollama.httpx.AsyncClient", return_value=fake_client):
            client = SpecialistModelClient(ollama_mgr=mgr)
            vecs = await client.embed(["hello", "world"], model="ollama/qwen3-embedding:0.6b", dimensions=2)

        self.assertEqual(vecs, [[0.1, 0.9], [0.9, 0.1]])
        called_payload = fake_client.post.call_args.kwargs["json"]
        self.assertEqual(called_payload["model"], "qwen3-embedding:0.6b")
        self.assertEqual(called_payload["dimensions"], 2)

    async def test_nim_embed_and_rerank_mock(self):
        embed_res = MagicMock()
        embed_res.raise_for_status = MagicMock()
        embed_res.json.return_value = {
            "data": [
                {"index": 1, "embedding": [0.0, 1.0]},
                {"index": 0, "embedding": [1.0, 0.0]},
            ]
        }

        rerank_res = MagicMock()
        rerank_res.raise_for_status = MagicMock()
        rerank_res.json.return_value = {
            "rankings": [
                {"index": 1, "logit": 4.2},
                {"index": 0, "logit": -0.5},
            ]
        }

        fake_client = AsyncMock()
        fake_client.post = AsyncMock(side_effect=[embed_res, rerank_res])
        fake_client.__aenter__ = AsyncMock(return_value=fake_client)
        fake_client.__aexit__ = AsyncMock(return_value=None)

        with patch("emiliano.direct.specialists.httpx.AsyncClient", return_value=fake_client):
            client = SpecialistModelClient(nim_base_url="http://mock-nim.local/v1", nim_api_key="test-key")
            vecs = await client.embed(["a", "b"], model="nim/nvidia/nemotron-3.5-embed-8b")
            ranked = await client.rerank("citation audit", ["menu pricing", "bibtex doi verification"],
                                         model="nim/nvidia/nemotron-3.5-rerank-8b", top_n=1)

        self.assertEqual(vecs, [[1.0, 0.0], [0.0, 1.0]])
        self.assertEqual(len(ranked), 1)
        self.assertEqual(ranked[0]["index"], 1)
        self.assertEqual(ranked[0]["text"], "bibtex doi verification")

    async def test_rerank_lexical_fallback_without_nim(self):
        client = SpecialistModelClient()
        ranked = await client.rerank(
            "latex bibtex citations",
            ["cocktail pour cost margins", "verify latex bibtex citations in thesis"],
            model=None,
            top_n=2,
        )
        self.assertEqual(ranked[0]["index"], 1)
        self.assertGreater(ranked[0]["score"], ranked[1]["score"])


if __name__ == "__main__":
    unittest.main()
