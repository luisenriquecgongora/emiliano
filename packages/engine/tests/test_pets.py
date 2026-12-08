"""Tests for Emiliano Pets: PET.md manifests, readiness resolver, staged approval, and REST/SQLite integration (JEF-C287058C)."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from emiliano.core.pets import PetManager
from emiliano.core.skills import SkillManager
from emiliano.direct.hardware import FIT_GPU, GB, Hardware
from emiliano.history.store import HistoryStore
from emiliano.server.app import app

LAPTOP_4GB = Hardware(gpu_name="GTX 1650", vram_bytes=4 * GB, ram_bytes=16 * GB)
PRO_24GB = Hardware(gpu_name="RTX 4090", vram_bytes=24 * GB, ram_bytes=64 * GB)


class TestPetManager(unittest.TestCase):
    def test_discovers_builtin_pets_and_thesis_maker_skills(self):
        with tempfile.TemporaryDirectory() as tmp:
            pm = PetManager(user_home=Path(tmp))
            pets = pm.list_pets()
            ids = [p.id for p in pets]
            self.assertIn("thesis-maker", ids)
            self.assertIn("hospitality-cfo", ids)
            self.assertIn("code-architect", ids)
            self.assertEqual(ids[0], "thesis-maker")  # Flagship pet floats first

            thesis = pm.get_pet("thesis-maker")
            assert thesis is not None
            self.assertIn("literature-review-storm", thesis.skills)
            self.assertIn("citation-grounding-audit", thesis.skills)
            self.assertTrue(any(m.id == "arxiv" for m in thesis.mcp_servers))
            self.assertTrue(any(m.id == "openalex" for m in thesis.mcp_servers))
            self.assertTrue(thesis.starters)

            # Verify bundled skills under .agents/pets/thesis-maker/skills are discovered by SkillManager
            sm = SkillManager(workspace_root=pm.workspace_root)
            readiness = pm.resolve_readiness(
                thesis,
                installed_ollama_models=["qwen3:4b"],
                available_providers=[],
                hw=LAPTOP_4GB,
                skill_manager=sm,
            )
            skill_statuses = {s["id"]: s["status"] for s in readiness["skills"]}
            self.assertEqual(skill_statuses["literature-review-storm"], "active")
            self.assertEqual(skill_statuses["citation-grounding-audit"], "active")
            self.assertEqual(skill_statuses["latex-thesis-architect"], "active")
            self.assertEqual(skill_statuses["academic-stylometry-reviewer"], "active")
            self.assertEqual(readiness["status"], "ready")
            self.assertEqual(readiness["best_model"]["model"], "qwen3:4b")

            prompt = pm.build_system_prompt(thesis, skill_manager=sm)
            self.assertIn("Active Pet Companion: [Athena", prompt)
            self.assertIn("literature-review-storm", prompt)

    def test_readiness_picks_lightning_on_24gb_gpu(self):
        with tempfile.TemporaryDirectory() as tmp:
            pm = PetManager(user_home=Path(tmp))
            thesis = pm.get_pet("thesis-maker")
            assert thesis is not None
            readiness = pm.resolve_readiness(
                thesis,
                installed_ollama_models=["nemotron-3.5-lightning"],
                available_providers=[],
                hw=PRO_24GB,
            )
            self.assertEqual(readiness["best_model"]["model"], "nemotron-3.5-lightning")
            lightning = next(m for m in readiness["local_models"] if m["model"] == "nemotron-3.5-lightning")
            self.assertEqual(lightning["fit"], FIT_GPU)
            self.assertTrue(lightning["installed"])

    def test_staged_pet_quarantine_and_approval(self):
        with tempfile.TemporaryDirectory() as tmp:
            pm = PetManager(user_home=Path(tmp))
            staged = pm.create_pet(
                pet_id="community-sql",
                name="SQL Owl",
                short_label="SQL Owl",
                tagline="Custom staged pet",
                system_prompt="You inspect SQL schemas.",
                staged=True,
            )
            self.assertEqual(staged.trust_tier, "staged")
            readiness = pm.resolve_readiness(staged, hw=LAPTOP_4GB)
            self.assertEqual(readiness["status"], "approval_required")

            approved = pm.approve_pet("community-sql")
            self.assertIsNotNone(approved)
            assert approved is not None
            self.assertEqual(approved.trust_tier, "user")
            self.assertTrue((Path(tmp) / ".emiliano" / "pets" / "community-sql" / "PET.md").exists())


class TestPetHistoryAndApi(unittest.TestCase):
    def test_store_persists_and_filters_pet_id(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = HistoryStore(url=f"sqlite:///{Path(tmp) / 'history.db'}")
            try:
                c1 = store.create_chat(title="Ch. 2 Outline", pet_id="thesis-maker")
                c2 = store.create_chat(title="General chat")
                self.assertEqual(c1["pet_id"], "thesis-maker")
                self.assertIsNone(c2["pet_id"])

                only_thesis = store.list_chats(pet_id="thesis-maker")
                self.assertEqual(len(only_thesis), 1)
                self.assertEqual(only_thesis[0]["id"], c1["id"])

                detail = store.get_chat(c1["id"])
                assert detail is not None
                self.assertEqual(detail["pet_id"], "thesis-maker")
            finally:
                store.engine.dispose()

    def test_pets_rest_endpoints(self):
        client = TestClient(app, base_url="http://127.0.0.1")
        with patch("emiliano.history.api._pet_readiness_context", AsyncMock(return_value=({}, ["qwen3:4b"], []))):
            resp = client.get("/api/pets")
            self.assertEqual(resp.status_code, 200)
            pets = resp.json()["pets"]
            self.assertTrue(any(p["id"] == "thesis-maker" for p in pets))

            one = client.get("/api/pets/thesis-maker")
            self.assertEqual(one.status_code, 200)
            body = one.json()
            self.assertEqual(body["id"], "thesis-maker")
            self.assertIn("readiness", body)
            self.assertIn("starters", body)

            missing = client.get("/api/pets/does-not-exist")
            self.assertEqual(missing.status_code, 404)

    def test_tier2_pets_memory_and_thesis_citation_grounding_eval(self):
        from emiliano.evals.thesis_grounding import audit_thesis_citations, extract_bibtex_keys

        with tempfile.TemporaryDirectory() as tmp:
            pm = PetManager(user_home=Path(tmp))
            ids = {p.id for p in pm.list_pets()}
            for expected in ("infra-sentinel", "eu-fiscal", "hardware-audio", "oracliom-pm"):
                self.assertIn(expected, ids)

            # Persistent PET_MEMORY.md is hydrated into system prompt
            mem_dir = Path(tmp) / ".emiliano" / "pets" / "thesis-maker"
            mem_dir.mkdir(parents=True, exist_ok=True)
            (mem_dir / "PET_MEMORY.md").write_text("Citation style: IEEE. Advisor: Prof. Kowalski.", encoding="utf-8")
            thesis = pm.get_pet("thesis-maker")
            assert thesis is not None
            prompt = pm.build_system_prompt(thesis)
            self.assertIn("Citation style: IEEE", prompt)

        bib = "@article{smith2025mamba, title={Mamba-2}}\n@inproceedings{doe2026storm, title={STORM}}"
        bib_keys = extract_bibtex_keys(bib)
        self.assertEqual(bib_keys, {"smith2025mamba", "doe2026storm"})

        good = audit_thesis_citations(r"Prior work \cite{smith2025mamba, doe2026storm} shows gains.", bib_keys)
        self.assertTrue(good.passed)
        self.assertEqual(good.grounding_rate, 1.0)

        bad = audit_thesis_citations(
            r"See \cite{smith2025mamba} and \parencite{hallucinated2099} and \cite{retracted2021}.",
            bib_keys,
            retracted_keys={"retracted2021"},
        )
        self.assertFalse(bad.passed)
        self.assertEqual(bad.hallucinated_keys, ["hallucinated2099"])
        self.assertEqual(bad.retracted_keys, ["retracted2021"])


if __name__ == "__main__":
    unittest.main()
