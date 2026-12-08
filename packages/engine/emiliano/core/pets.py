"""
Emiliano Pets Manager (JEF-C287058C).
Discovers declarative PET.md companion manifests from:
  - .agents/pets/<id>/PET.md      (built-in / workspace pets)
  - ~/.emiliano/pets/<id>/PET.md  (user-created / approved pets)
  - ~/.emiliano/staged_pets/<id>/PET.md (third-party quarantined pets requiring approval)

Resolves live readiness for each Pet across:
  1. Preloaded SKILL.md skills (SkillManager)
  2. Scoped MCP servers (emiliano.yaml mcp_servers, OAuth/token credentials, CLI runtime availability)
  3. Multi-role recommended model stack rated against the user's GPU/VRAM (direct/hardware.py)
"""

from __future__ import annotations

import hashlib
import re
import shutil
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import yaml

try:
    from loguru import logger
except ImportError:
    import logging
    logger = logging.getLogger("emiliano.pets")

from ..direct.hardware import FIT_GPU, FIT_SLOW, FIT_TOO_BIG, GB, Hardware, detect_hardware, rate_fit
from .skills import SkillManager


@dataclass
class PetMcpSpec:
    id: str
    required: bool = False
    transport: str = "stdio"  # "stdio" | "http" | "builtin"
    command: Optional[str] = None
    args: List[str] = field(default_factory=list)
    url: Optional[str] = None
    description: str = ""
    tools: List[str] = field(default_factory=list)
    scope: Optional[str] = None


@dataclass
class PetStarter:
    title: str
    prompt: str


@dataclass
class PetDefinition:
    id: str
    name: str
    short_label: str
    tagline: str = ""
    category: str = "general"  # "research" | "coding" | "business" | "career" | "growth" | "ops" | "custom"
    avatar: str = "sparkles"
    accent_color: str = "cyan"
    version: str = "1.0.0"
    trust_tier: str = "builtin"  # "builtin" | "user" | "staged"
    skills: List[str] = field(default_factory=list)
    mcp_servers: List[PetMcpSpec] = field(default_factory=list)
    tools: Dict[str, Any] = field(default_factory=dict)
    recommended_models: Dict[str, Any] = field(default_factory=dict)
    starters: List[PetStarter] = field(default_factory=list)
    system_prompt: str = ""
    path: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "short_label": self.short_label,
            "tagline": self.tagline,
            "category": self.category,
            "avatar": self.avatar,
            "accent_color": self.accent_color,
            "version": self.version,
            "trust_tier": self.trust_tier,
            "skills": list(self.skills),
            "mcp_servers": [asdict(m) for m in self.mcp_servers],
            "tools": dict(self.tools),
            "recommended_models": dict(self.recommended_models),
            "starters": [asdict(s) for s in self.starters],
            "system_prompt": self.system_prompt,
            "path": str(self.path),
        }


def _default_workspace_root() -> Path:
    """Finds the repository root containing `.agents/pets` (falling back to cwd)."""
    cwd = Path.cwd().resolve()
    if (cwd / ".agents" / "pets").exists():
        return cwd
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / ".agents" / "pets").exists():
            return parent
    return cwd


class PetManager:
    """Discovers, validates, resolves readiness, and manages PET.md companion manifests."""

    _instance: Optional["PetManager"] = None

    def __init__(
        self,
        workspace_root: Optional[Path] = None,
        user_home: Optional[Path] = None,
    ):
        self.workspace_root = (workspace_root or _default_workspace_root()).resolve()
        self.user_home = (user_home or Path.home()).resolve()
        self.builtin_dir = self.workspace_root / ".agents" / "pets"
        self.user_dir = self.user_home / ".emiliano" / "pets"
        self.staged_dir = self.user_home / ".emiliano" / "staged_pets"
        self._pets: Dict[str, PetDefinition] = {}
        self.discover_all()

    @classmethod
    def get_instance(cls, workspace_root: Optional[Path] = None) -> "PetManager":
        if cls._instance is None:
            cls._instance = cls(workspace_root=workspace_root)
        return cls._instance

    def _search_dirs(self) -> List[Tuple[Path, str]]:
        dirs = [
            (self.builtin_dir, "builtin"),
            (self.user_dir, "user"),
            (self.staged_dir, "staged"),
        ]
        return [(p, tier) for p, tier in dirs if p.exists()]

    def discover_all(self) -> Dict[str, PetDefinition]:
        """Scans built-in, user, and staged Pet directories for PET.md manifests."""
        self._pets.clear()
        for search_dir, default_tier in self._search_dirs():
            try:
                for pet_md in sorted(search_dir.glob("**/PET.md")):
                    pet = self._parse_pet_md(pet_md, default_tier)
                    if pet:
                        self._pets[pet.id] = pet
            except Exception as e:
                logger.warning(f"[PetManager] Error scanning {search_dir}: {e}")
        return self._pets

    def _parse_pet_md(self, path: Path, default_tier: str) -> Optional[PetDefinition]:
        try:
            content = path.read_text(encoding="utf-8")
        except Exception as e:
            logger.warning(f"[PetManager] Could not read {path}: {e}")
            return None

        match = re.match(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", content, re.DOTALL)
        metadata: Dict[str, Any] = {}
        body = content.strip()
        if match:
            try:
                metadata = yaml.safe_load(match.group(1)) or {}
            except Exception as e:
                logger.warning(f"[PetManager] Invalid YAML frontmatter in {path}: {e}")
                return None
            body = match.group(2).strip()

        if not isinstance(metadata, dict):
            return None

        pet_id = str(metadata.get("id") or path.parent.name).strip()
        if not pet_id:
            return None

        # Verify optional integrity hash (mirroring SkillManager)
        integrity_file = path.parent / ".integrity.sha256"
        if integrity_file.exists():
            try:
                expected = integrity_file.read_text(encoding="utf-8").strip()
                actual = hashlib.sha256(content.encode("utf-8")).hexdigest()
                if expected and actual != expected:
                    logger.warning(f"[PetManager] Integrity mismatch for pet '{pet_id}' at {path}")
            except Exception:
                pass

        raw_mcps = metadata.get("mcp_servers") or []
        mcps: List[PetMcpSpec] = []
        if isinstance(raw_mcps, list):
            for item in raw_mcps:
                if isinstance(item, str):
                    mcps.append(PetMcpSpec(id=item))
                elif isinstance(item, dict) and item.get("id"):
                    mcps.append(PetMcpSpec(
                        id=str(item["id"]),
                        required=bool(item.get("required", False)),
                        transport=str(item.get("transport", "stdio")),
                        command=item.get("command"),
                        args=list(item.get("args") or []),
                        url=item.get("url"),
                        description=str(item.get("description") or ""),
                        tools=list(item.get("tools") or []),
                        scope=item.get("scope"),
                    ))

        raw_starters = metadata.get("starters") or []
        starters: List[PetStarter] = []
        if isinstance(raw_starters, list):
            for st in raw_starters:
                if isinstance(st, dict) and st.get("title") and st.get("prompt"):
                    starters.append(PetStarter(title=str(st["title"]), prompt=str(st["prompt"])))

        raw_skills = metadata.get("skills") or []
        if isinstance(raw_skills, str):
            raw_skills = [s.strip() for s in raw_skills.split(",") if s.strip()]

        # Staged directory ALWAYS forces staged trust tier until explicitly approved.
        trust_tier = "staged" if default_tier == "staged" else str(metadata.get("trust_tier") or default_tier)

        return PetDefinition(
            id=pet_id,
            name=str(metadata.get("name") or pet_id.replace("-", " ").title()),
            short_label=str(metadata.get("short_label") or metadata.get("name") or pet_id),
            tagline=str(metadata.get("tagline") or ""),
            category=str(metadata.get("category") or "general"),
            avatar=str(metadata.get("avatar") or "sparkles"),
            accent_color=str(metadata.get("accent_color") or "cyan"),
            version=str(metadata.get("version") or "1.0.0"),
            trust_tier=trust_tier,
            skills=[str(s) for s in raw_skills],
            mcp_servers=mcps,
            tools=metadata.get("tools") if isinstance(metadata.get("tools"), dict) else {},
            recommended_models=(
                metadata.get("recommended_models")
                if isinstance(metadata.get("recommended_models"), dict)
                else {}
            ),
            starters=starters,
            system_prompt=body,
            path=str(path),
        )

    def list_pets(self, include_staged: bool = True) -> List[PetDefinition]:
        pets = list(self._pets.values())
        if not include_staged:
            pets = [p for p in pets if p.trust_tier != "staged"]
        # Keep flagship thesis-maker first, then stable order by id
        pets.sort(key=lambda p: (p.trust_tier == "staged", p.id != "thesis-maker", p.name.lower()))
        return pets

    def get_pet(self, pet_id: str) -> Optional[PetDefinition]:
        return self._pets.get(pet_id)

    def create_pet(
        self,
        pet_id: str,
        name: str,
        short_label: str,
        tagline: str,
        system_prompt: str,
        category: str = "custom",
        avatar: str = "sparkles",
        accent_color: str = "cyan",
        skills: Optional[List[str]] = None,
        mcp_servers: Optional[List[Dict[str, Any]]] = None,
        tools: Optional[Dict[str, Any]] = None,
        recommended_models: Optional[Dict[str, Any]] = None,
        starters: Optional[List[Dict[str, str]]] = None,
        staged: bool = False,
    ) -> PetDefinition:
        clean_id = re.sub(r"[^a-z0-9_-]", "-", pet_id.lower().strip()).strip("-")
        if not clean_id:
            raise ValueError("Pet id must contain alphanumeric characters.")
        base = self.staged_dir if staged else self.user_dir
        dest_dir = base / clean_id
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest_file = dest_dir / "PET.md"

        frontmatter: Dict[str, Any] = {
            "id": clean_id,
            "name": name,
            "short_label": short_label or name,
            "tagline": tagline,
            "category": category,
            "avatar": avatar,
            "accent_color": accent_color,
            "version": "1.0.0",
            "trust_tier": "staged" if staged else "user",
            "skills": skills or [],
            "mcp_servers": mcp_servers or [],
            "tools": tools or {},
            "recommended_models": recommended_models or {},
            "starters": starters or [],
        }
        yaml_str = yaml.safe_dump(frontmatter, sort_keys=False, allow_unicode=True).strip()
        full_md = f"---\n{yaml_str}\n---\n\n{system_prompt.strip()}\n"
        dest_file.write_text(full_md, encoding="utf-8")

        parsed = self._parse_pet_md(dest_file, "staged" if staged else "user")
        assert parsed is not None
        self._pets[parsed.id] = parsed
        return parsed

    def approve_pet(self, pet_id: str) -> Optional[PetDefinition]:
        """Promotes a quarantined staged Pet to ~/.emiliano/pets/<id>/PET.md."""
        pet = self._pets.get(pet_id)
        if not pet or pet.trust_tier != "staged":
            return None
        src_file = Path(pet.path)
        if not src_file.exists():
            return None
        dest_dir = self.user_dir / pet_id
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest_file = dest_dir / "PET.md"
        content = src_file.read_text(encoding="utf-8")
        content = re.sub(r"(?m)^trust_tier:\s*staged\s*$", "trust_tier: user", content)
        dest_file.write_text(content, encoding="utf-8")
        try:
            shutil.rmtree(src_file.parent)
        except Exception:
            pass
        approved = self._parse_pet_md(dest_file, "user")
        if approved:
            self._pets[approved.id] = approved
        return approved

    def resolve_readiness(
        self,
        pet: PetDefinition,
        *,
        configured_mcps: Optional[Dict[str, Any]] = None,
        installed_ollama_models: Optional[List[str]] = None,
        available_providers: Optional[List[str]] = None,
        hw: Optional[Hardware] = None,
        skill_manager: Optional[SkillManager] = None,
    ) -> Dict[str, Any]:
        """
        Computes live readiness for a Pet:
        - skill statuses (active / missing)
        - MCP server statuses (connected / available_cli / missing_cli / optional)
        - hardware-rated recommended models + best ready model on this machine
        """
        sm = skill_manager or SkillManager.get_instance(self.workspace_root)
        skills_status = []
        for sid in pet.skills:
            found = sm.get_skill(sid)
            skills_status.append({
                "id": sid,
                "title": found.title if found else sid.replace("-", " ").title(),
                "status": found.status if found else "missing",
                "description": found.description if found else "",
            })

        cfg_mcps = configured_mcps or {}
        mcp_statuses = []
        missing_required_mcps = 0
        for m in pet.mcp_servers:
            is_configured = m.id in cfg_mcps
            cli_ready = bool(m.command and shutil.which(m.command))
            if is_configured or m.transport == "builtin":
                st = "connected"
            elif m.command and cli_ready:
                st = "installable"
            elif m.command and not cli_ready:
                st = "missing_runtime"
            else:
                st = "not_configured"
            if m.required and st in ("missing_runtime", "not_configured"):
                missing_required_mcps += 1
            mcp_statuses.append({
                "id": m.id,
                "required": m.required,
                "transport": m.transport,
                "command": m.command,
                "args": m.args,
                "description": m.description,
                "status": st,
            })

        hardware = hw or detect_hardware()
        installed_local = {n.split(":latest")[0].lower() for n in (installed_ollama_models or [])}
        ready_providers = {p.lower() for p in (available_providers or [])}

        local_candidates = []
        for item in pet.recommended_models.get("local_ollama", []) or []:
            if not isinstance(item, dict) or not item.get("model"):
                continue
            model_name = str(item["model"])
            size_gb = float(item.get("size_gb") or item.get("min_vram_gb") or 4.0)
            fit = rate_fit(int(size_gb * GB), hardware)
            is_inst = model_name.lower() in installed_local or any(
                inst.startswith(f"{model_name.lower()}:") for inst in installed_local
            )
            local_candidates.append({
                "provider": "ollama",
                "model": model_name,
                "min_vram_gb": item.get("min_vram_gb"),
                "why": item.get("why", ""),
                "fit": fit,
                "installed": is_inst,
            })

        cloud_candidates = []
        for item in pet.recommended_models.get("primary_cloud", []) or []:
            if not isinstance(item, dict) or not item.get("model"):
                continue
            prov = str(item.get("provider", "")).lower()
            cloud_candidates.append({
                "provider": prov,
                "model": str(item["model"]),
                "why": item.get("why", ""),
                "ready": prov in ready_providers,
            })

        # Pick best ready model on this exact machine (prefer ready cloud or GPU-fit installed local)
        best_model: Optional[Dict[str, Any]] = None
        for c in cloud_candidates:
            if c["ready"]:
                best_model = {"provider": c["provider"], "model": c["model"], "reason": "Cloud API ready"}
                break
        if best_model is None:
            for loc in local_candidates:
                if loc["installed"] and loc["fit"] == FIT_GPU:
                    best_model = {"provider": "ollama", "model": loc["model"], "reason": "Installed & fits GPU"}
                    break
        if best_model is None:
            for loc in local_candidates:
                if loc["installed"] and loc["fit"] != FIT_TOO_BIG:
                    best_model = {"provider": "ollama", "model": loc["model"], "reason": "Installed locally"}
                    break
        if best_model is None:
            for loc in local_candidates:
                if loc["fit"] in (FIT_GPU, FIT_SLOW):
                    best_model = {"provider": "ollama", "model": loc["model"], "reason": f"Recommended ({loc['fit']})", "needs_pull": True}
                    break

        if pet.trust_tier == "staged":
            overall = "approval_required"
        elif missing_required_mcps > 0:
            overall = "setup_needed"
        else:
            overall = "ready"

        return {
            "status": overall,
            "missing_required_mcps": missing_required_mcps,
            "skills": skills_status,
            "mcp_servers": mcp_statuses,
            "local_models": local_candidates,
            "cloud_models": cloud_candidates,
            "auxiliary_roles": pet.recommended_models.get("auxiliary_roles", {}),
            "min_context_tokens": pet.recommended_models.get("min_context_tokens"),
            "best_model": best_model,
        }

    def build_system_prompt(self, pet: PetDefinition, skill_manager: Optional[SkillManager] = None) -> str:
        """Assembles the Pet's system prompt + compact progressive-disclosure index of preloaded skills."""
        sm = skill_manager or SkillManager.get_instance(self.workspace_root)
        sections = [f"Active Pet Companion: [{pet.name}] ({pet.tagline})"]
        if pet.system_prompt:
            sections.append(pet.system_prompt)

        skill_lines = []
        for sid in pet.skills:
            sk = sm.get_skill(sid)
            if sk:
                skill_lines.append(f"- `{sk.id}` ({sk.title}): {sk.description}")
            else:
                skill_lines.append(f"- `{sid}`")
        if skill_lines:
            sections.append(
                "Preloaded Skills (apply these workflows and load full SKILL.md details on demand):\n"
                + "\n".join(skill_lines)
            )

        if pet.mcp_servers:
            mcp_lines = [
                f"- `{m.id}` ({'required' if m.required else 'optional'}): {m.description or m.transport}"
                for m in pet.mcp_servers
            ]
            sections.append("Scoped MCP Capabilities:\n" + "\n".join(mcp_lines))

        # Optional Pet-scoped persistent memory (~/.emiliano/pets/<id>/PET_MEMORY.md)
        memory_path = self.user_dir / pet.id / "PET_MEMORY.md"
        if memory_path.exists():
            try:
                mem_text = memory_path.read_text(encoding="utf-8").strip()
                if mem_text:
                    sections.append(f"Persistent Pet Memory ({pet.short_label}):\n{mem_text[:4000]}")
            except Exception as e:
                logger.debug(f"[PetManager] Could not read PET_MEMORY.md for {pet.id}: {e}")

        return "\n\n".join(sections)
