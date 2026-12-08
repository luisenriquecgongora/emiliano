# Emiliano "Pets": State-of-the-Art Analysis, Architecture & Implementation Plan

- **Date:** 2026-12-08
- **Task:** `JEF-C287058C`
- **Status:** Proposal (Ready for Review & Phase 1 Execution)
- **Scope:** Left-sidebar **Pets** companion hub, declarative Pet manifests (skills, preloaded/scoped MCPs, built-in tool policies, hardware-aware recommended models), flagship **Thesis Maker Pet**, and convergence with existing **Specialist Modes**.

---

## Executive Summary

Emiliano already possesses the core primitives of a modern local-first AI agent runtime: **Specialist Modes** (`packages/engine/emiliano/history/api.py`, `apps/desktop/src/renderer/ModesGalleryModal.tsx`), progressive-disclosure **`SKILL.md` skills** (`packages/engine/emiliano/core/skills.py`, ADR 0007), an **MCP host** (`packages/engine/emiliano/mcp/manager.py`), and **hardware-aware local model recommendations** (`packages/engine/emiliano/direct/hardware.py`, `apps/desktop/src/renderer/modelsKnowledge.ts`).

However, today these four pillars are **disconnected**:
1. Specialist Modes are prompt-only overlays hard-coded separately in Python and TypeScript—their `preferred_skills` field is decorative metadata, never hydrated by `SkillManager`.
2. MCP servers are booted globally for every chat with no per-agent scoping, lazy lifecycle, or one-click dependency provisioning.
3. Modes carry no model affinity or hardware-fit routing preferences.
4. Conversations (`chats` table in SQLite) do not record which specialist owns them, and Modes are tucked inside a composer modal rather than promoted as a first-class left-sidebar destination.

This document analyzes the **2025–2026 State of the Art (SOTA)** across preconfigured agent ecosystems, MCP packaging/lazy-loading standards, and academic thesis-writing agent architectures, and proposes **Emiliano Pets**—a first-class **Pets** option in the left sidebar (`FixedSidebar` in `apps/desktop/src/renderer/Dock.tsx`) that opens a full-stage Companion Gallery where users pick, inspect, provision, and start persistent conversations with pre-equipped specialist companions (such as the **Thesis Maker Pet**).

---

## 1. Current State Audit in Emiliano (Modes vs. Pets Gap Analysis)

Inspecting the current codebase reveals exactly why Modes feel close to Pets conceptually, yet fall short architecturally:

| Capability | Current **Specialist Modes** in Emiliano | Proposed **Emiliano Pets** | Exact Codebase Gap |
| :--- | :--- | :--- | :--- |
| **Navigation & Entrypoint** | Modal (`ModesGalleryModal.tsx`) opened from composer toolbar | Dedicated **`Pets`** item in the Left Sidebar (`Dock.tsx:FixedSidebar`) opening a full-stage Gallery & Detail view | `sidebarTab` in `Dock.tsx` only supports `'chats' \| 'projects' \| 'artifacts' \| 'skills' \| 'connects'` |
| **Definition Source of Truth** | Hard-coded twice: `SPECIALIST_MODE_CONFIGS` (`history/api.py`) and `SPECIALIST_MODES` (`chats.ts`) | Declarative `PET.md` (YAML frontmatter + Markdown persona) loaded by `PetManager` and served via `GET /api/pets` | Eliminates Python/TypeScript drift and enables user-created/imported Pets |
| **Preloaded Skills** | `preferred_skills: [...]` is string-only UI metadata; never sent to `SkillManager` | Declarative `skills: [...]` hydrated via `SkillManager` progressive disclosure (compact index + on-demand full `SKILL.md`) | `core/skills.py` is currently wired to `CoworkAgentLoop`, not `history/api.py` or `DirectAgentLoop` |
| **Preloaded & Scoped MCPs** | None—one global `McpManager` (`core/dispatcher.py:_mcp_tools`) exposes every server to every chat | Per-Pet `mcp_servers` allowlist, lazy startup + idle TTL teardown, 1-click provisioning & health badges, generic Tool Search | `mcp/manager.py:filter_tools_for_goal()` currently hard-codes hospitality `domain_boosters` |
| **Built-in Tool Policies** | All built-in tools (`bash`, `write_file`, `edit_file`, Cowork) implicitly available | Explicit `allowed_tools` & `disallowed_tools` per Pet enforced by `DirectAgentLoop` + `GuardrailPipeline` | Least-privilege isolation (e.g., Thesis Pet cannot click desktop UI windows) |
| **Recommended Models** | `resolve_mode()` returns `(None, None)` for 15 of 20 modes; no model affinity | Tiered recommendations (`cloud_primary`, `reasoning`, `local_preferred`) cross-checked live against GPU/VRAM via `direct/hardware.py` | Connects `modelsKnowledge.ts` & `hardware.py` directly to each Pet |
| **Conversation Binding** | `chats` table has `project_id` only; chat forgets its mode on reload | `chats.pet_id` persisted in SQLite (`history/store.py`); sidebar displays Pet badge and supports filtering by Pet | Non-destructive `ALTER TABLE chats ADD COLUMN pet_id` migration |
| **Starter UX & Memory** | Blank chat canvas | Guided starter workflow chips, Pet readiness checklist, and optional Pet-scoped memory (`PET_MEMORY.md` / Blackboard) | Lowers cold-start friction for non-technical users |

---

## 2. State-of-the-Art (SOTA) Research (2025–2026)

### 2.1 Preconfigured Agent Companions & Personas Across Leading Platforms

Across desktop, IDE, and self-hosted AI ecosystems, the industry has converged away from raw "system prompt presets" toward **portable, declarative agent bundles** combining persona, skills, scoped MCPs, tool permissions, and model affinity:

| Platform / Standard | Primary Concept | Packaging Format | Skills / Workflows | MCP & Tool Scoping | Model Binding | Notable Lesson for Emiliano |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Claude Code & Claude Cowork** (Anthropic) | Subagents & Cowork Plugins | Markdown + YAML frontmatter (`tools`, `disallowedTools`, `skills`, `mcpServers`, `model`, `maxTurns`, `memory`) | Preloaded `SKILL.md` packs with progressive disclosure | Per-agent `mcpServers` + MCP Tool Search (`defer_loading`) | Tiered (`opus`/`sonnet`/`haiku`/`inherit`) | **Best manifest pattern**: human-readable Markdown+YAML matches Emiliano's existing `SKILL.md` standard (ADR 0007). |
| **Block Goose** | Recipes | Declarative YAML recipes (`instructions`, `extensions`, `parameters`, `activities`) | Reusable workflow recipes & universal skill repos | Per-recipe MCP extensions mounted on demand | Configurable per recipe | **Best starter UX**: `activities` (clickable starter prompt pills) eliminate blank-page friction. |
| **Roo Code / Cline** | Custom Modes | `.roomodes` YAML/JSON (`roleDefinition`, `groups`, `fileRegex`) | Rule files & mode-specific instructions | Strict per-mode tool groups & file-path regex restrictions | Per-mode sticky model memory | **Best least-privilege guard**: restricting write paths (e.g., `*.tex`, `*.bib`) prevents unintended edits. |
| **OpenAI GPTs / Google Gemini Gems** | GPTs / Gems | Web-managed persona + knowledge files + Actions/Extensions | Attached reference files & starter prompts | Platform-specific connectors (closed ecosystem) | Fixed/platform model | **Best mainstream UX**: Left-sidebar "Explore Gems / GPTs" entry makes specialists instantly discoverable. |
| **LibreChat / LobeChat / TypingMind / Open WebUI** | Custom Agents / Assistants | JSON/DB agent cards in sidebar + marketplace | `SKILL.md` imports, `$skill` lazy loading | Multi-transport MCP (`stdio`, Streamable HTTP, SSE) + MCP stores | Per-agent model + parameter presets | **Best self-hosted sidebar pattern**: Dedicated Agents view in left nav + chat list badged by agent avatar. |

### 2.2 SOTA in MCP Packaging & Preventing Context Bloat

Two critical 2025–2026 MCP advances directly determine whether "preloaded MCPs per Pet" succeeds or degrades model quality:

1. **MCP Bundles (`.mcpb`, formerly Anthropic Desktop Extensions `.dxt`):**
   - Historically, asking end users to edit JSON config files and install `npx`/`uvx` binaries broke adoption.
   - `.mcpb` packages a local MCP server, runtime dependencies, and a `manifest.json` into a single installable archive with **OS keychain credential storage** and 1-click desktop activation.
   - *Takeaway for Emiliano:* Each Pet's MCP declaration should support **three provisioning tiers**: (a) Built-in / already-connected MCP (`plaatoos`), (b) One-click stdio runner (`uvx` / `npx`) with health probe, and (c) `.mcpb` local bundle install—with secrets stored exclusively in `packages/engine/emiliano/mcp/credentials.py`.

2. **Lazy Tool Discovery ("MCP Tool Search" / `defer_loading: true`):**
   - Stacking 3–5 rich MCP servers on a Pet easily exposes 60–120 tools, consuming **40–50%+ of a local model's context window** before the first user turn (especially painful at Ollama's default `ollama_num_ctx: 8192`).
   - SOTA runtimes inject only a compact tool index (~5% of tokens) and dynamically hydrate 3–5 matching tool schemas per turn via regex/semantic `tool_search`, cutting initial prompt overhead by up to **95%**.
   - *Takeaway for Emiliano:* Emiliano already has `COMPACT_ABOVE = 25` and `mcp_describe` in `mcp/manager.py`. Generalizing `filter_tools_for_goal()` into a **Pet-scoped Tool Search** (removing the hardcoded hospitality `domain_boosters`) makes multi-MCP Pets work reliably even on 8B local Ollama models!

### 2.3 SOTA in Academic & Thesis-Writing AI Agents (Flagship Example)

To make the user's flagship **Thesis Maker Pet** genuinely state-of-the-art rather than a generic essay prompt, its skills and MCPs should synthesize the three breakthrough 2025–2026 academic agent architectures:

1. **Stanford STORM / Co-STORM (Pre-Writing & Perspective Discovery):**
   - Separates *pre-writing* from *drafting*: simulates multi-perspective expert questioning (methodologist, domain skeptic, literature historian) to build a deeply structured thesis outline before writing prose, achieving ~85% citation precision.
2. **PaperQA2 (FutureHouse — Agentic PDF Exploration & Verification):**
   - Uses layout-aware PDF parsing (text, tables, equations), iterative agentic evidence gathering, contextual re-ranking, and **automated metadata/retraction verification** (e.g., Crossref + Retraction Watch) instead of naive single-shot RAG.
3. **OpenScholar (AI2 / UW — Closed-Loop Grounded Generation):**
   - Forces a **self-feedback verification pass** where every factual claim is cross-checked against retrieved passages and real DOIs/BibTeX keys—eliminating the 78–90% citation hallucination rate observed in ungrounded LLMs.
4. **Modern Academic MCP Toolchain:**
   - **Zotero MCP (`zotero-mcp`)**: Local SQLite / Local API connection to the researcher's own Zotero library, PDF annotations, Better BibTeX keys, and local vector search (`sqlite-vec`/embeddings).
   - **OpenAlex & Semantic Scholar MCP (`academix` / `paper-search-mcp`)**: Live citation graph traversal, open-access metadata, impact metrics, and DOI resolution.
   - **arXiv MCP (`arxiv-mcp-server`)**: Preprint discovery, abstract retrieval, and PDF download into the thesis workspace.
   - **Scoped Workspace + LaTeX/Pandoc Tools**: Direct read/edit of `.tex`, `.bib`, and `.md` chapters with `latexmk`/`bibtex`/`pandoc` build verification.

### 2.4 Why "Pets" Is a Strong UX Metaphor vs. "Modes"

Naming this surface **Pets** gives Emiliano a distinctive, memorable, human-friendly product identity compared to dry enterprise labels like "Agent Profiles":
- **Low Cognitive Load:** Non-technical users immediately understand *"adopt / pick a specialist companion that already knows its tools"* (e.g., *Thesis Owl*, *Code Fox*, *Finance Hound*, *Career Falcon*), whereas "MCP Server Config + Routing Policy" feels intimidating.
- **Persistent Relationship:** Unlike a **Mode** (a temporary hat Emiliano puts on for one turn), a **Pet** is a persistent companion with its own badge, readiness health indicator, starter workflows, and dedicated conversation history.
- **Coexistence with Modes:** Keep **Modes** as lightweight quick-switch lenses inside a general chat (backed by the exact same `PetManager` registry under the hood—zero duplicated definitions!), while **Pets** in the left bar is the rich visual hub to browse, provision, customize, and launch dedicated companion conversations.

---

## 3. Proposed System Architecture

### 3.1 Color Legend (Matching `docs/ARCHITECTURE.md`)

| Color | Meaning |
| :--- | :--- |
| 🟦 Blue | Emiliano code: desktop UI, engine API, `PetManager`, `SkillManager`, `McpManager` |
| 🟪 Purple | Inputs: `PET.md` manifests, user selections, chat messages |
| 🟨 Yellow | Decisions, readiness probes, least-privilege guardrails, approval gates |
| 🟩 Green | Outputs: Pet-bound chats, SQLite state, artifacts, compiled deliverables |
| ⬜ Grey | External services & runtimes: Ollama, Cloud APIs, MCP servers (Zotero, arXiv, OpenAlex, PlaatoOS) |
| 🟥 Red | Risky / gated surfaces: shell execution, untrusted third-party Pet manifests, filesystem writes |

### 3.2 High-Level Architecture & Data Flow

```mermaid
flowchart LR
    user["👤 User<br/>clicks 'Pets' in Left Bar"] --> sidebar

    subgraph desktop["Desktop App · apps/desktop/src/renderer"]
        direction TB
        sidebar["FixedSidebar (Dock.tsx)<br/>New · Search · Pets · Projects · Artifacts"]
        gallery["PetsGalleryView.tsx<br/>Cards, Filters, Readiness Badges"]
        inspector["PetInspectorDrawer.tsx<br/>Skills, MCP 1-Click Setup, Models, Starters"]
        chatui["Pet Conversation Stage<br/>Active Pet Header + Scoped Pills"]
        sidebar --> gallery
        gallery --> inspector
        inspector -->|"Start Chat with Pet"| chatui
    end

    gallery <-->|"GET /api/pets<br/>POST /api/pets/{id}/provision"| api
    chatui <-->|"POST /api/chats {pet_id}<br/>WS /api/chat {pet_id, content}"| api

    subgraph engine["Emiliano Engine · packages/engine/emiliano"]
        direction TB
        api["FastAPI + WS API<br/>history/api.py · server/app.py"]
        petmgr["PetManager<br/>core/pets.py"]
        ready{"Readiness & Trust Gate<br/>Approved manifest? MCPs live? GPU fit?"}
        skillmgr["SkillManager<br/>core/skills.py<br/>Progressive SKILL.md"]
        mcpmgr["Scoped McpManager<br/>mcp/manager.py<br/>Lazy Boot + Tool Search"]
        hw["Hardware Model Matcher<br/>direct/hardware.py"]
        disp["ExecutionDispatcher<br/>core/dispatcher.py"]
        guard{"Tool Policy Guardrail<br/>allowed / disallowed_tools"}
        store[("SQLite HistoryStore<br/>chats.pet_id + artifacts")]

        api --> petmgr
        petmgr --> ready
        ready --> skillmgr
        ready --> mcpmgr
        ready --> hw
        api --> store
        api --> disp
        disp --> guard
        guard --> mcpmgr
        guard --> skillmgr
    end

    manifests["📄 PET.md Manifests<br/>.agents/pets/ & ~/.emiliano/pets/"] --> petmgr
    mcpmgr --> mcpsrv["Scoped MCP Servers<br/>Zotero · arXiv · OpenAlex · PlaatoOS"]
    disp --> models["Recommended Model Route<br/>Ollama (GPU-fit) or Cloud API"]
    disp --> deliverables["✅ Grounded Replies & Artifacts<br/>(.tex, .bib, reports, diffs)"]
    guard -.->|"approval required"| risky["⚠️ Shell / File Writes /<br/>Unverified Pet MCPs"]

    classDef input fill:#ede9fe,stroke:#7c3aed,color:#3b0764
    classDef ours fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef gate fill:#fef9c3,stroke:#ca8a04,color:#713f12
    classDef output fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef external fill:#f3f4f6,stroke:#6b7280,color:#374151
    classDef risk fill:#fee2e2,stroke:#dc2626,color:#7f1d1d

    class user,manifests input
    class sidebar,gallery,inspector,chatui,api,petmgr,skillmgr,mcpmgr,hw,disp ours
    class ready,guard gate
    class store,deliverables output
    class mcpsrv,models external
    class risky risk
    style desktop fill:#eff6ff,stroke:#2563eb
    style engine fill:#eff6ff,stroke:#2563eb
```

### 3.3 Pet Conversation & Runtime Turn Sequence

```mermaid
sequenceDiagram
    actor User
    participant UI as Desktop Dock (Pets View)
    participant API as Engine API (history/api.py)
    participant PM as PetManager (core/pets.py)
    participant MCP as Scoped McpManager
    participant Disp as ExecutionDispatcher
    participant LLM as Model (Ollama / Cloud)

    User->>UI: Clicks "Pets" in Left Bar
    UI->>API: GET /api/pets (with live readiness)
    API->>PM: resolve_all(skills, mcp_status, hardware_report)
    PM-->>UI: Pets catalog + readiness badges + GPU-fit models

    User->>UI: Selects "Thesis Maker" -> clicks Starter or "Start Chat"
    UI->>API: POST /api/chats { pet_id: "thesis-maker", project_id? }
    API-->>UI: Created Chat { id, pet_id }

    User->>UI: Sends prompt ("Build a STORM outline for Ch. 2")
    UI->>API: WS /api/chat { type: "send", chat_id, pet_id, content }
    API->>PM: build_runtime_context(pet_id, user_model_override)
    PM->>MCP: ensure_scoped_servers(["zotero", "arxiv", "openalex"])
    MCP-->>PM: ScopedMcpView (lazy tool index, <= 8 tools/turn)
    PM-->>API: System prompt + compact Skill index + ScopedMcpView + Model chain + Tool policy

    API->>Disp: execute_task(goal, pet_context, messages)
    Disp->>LLM: Stream with pet persona + tool search + load_skill()
    LLM-->>MCP: Tool call (e.g. openalex__search_works / zotero__search)
    MCP-->>LLM: Verified metadata & BibTeX keys
    LLM-->>UI: Grounded streamed response + Citation Artifact
```

---

## 4. Declarative Pet Manifest Specification (`PET.md`)

Following the open `SKILL.md` and Claude Code subagent convention, each Pet is a single, version-controllable directory containing a `PET.md` file (and optional custom skills or SVG avatar):

- **Built-in / Workspace Pets:** `.agents/pets/<pet-id>/PET.md`
- **User-Created / Adopted Pets:** `~/.emiliano/pets/<pet-id>/PET.md`
- **Quarantined / Imported Third-Party Pets:** `~/.emiliano/staged_pets/<pet-id>/PET.md` (requires explicit user approval before activating any `stdio` MCP commands—mirroring ADR 0007's `staged_skills` gate).

### 4.1 Complete Flagship Example: Thesis Maker Pet (`.agents/pets/thesis-maker/PET.md`)

```yaml
---
id: thesis-maker
name: "Athena — Thesis Maker"
short_label: "Thesis Maker"
tagline: "Literature synthesis, verified citations & LaTeX thesis architecture"
category: research
avatar: "owl"                      # Icon/mascot key (or relative ./avatar.svg)
accent_color: "violet"
version: "1.0.0"
trust_tier: "builtin"              # builtin | user | staged

# 1. Preloaded Skills (hydrated progressively via SkillManager)
skills:
  - literature-review-storm
  - citation-grounding-audit
  - latex-thesis-architect
  - academic-stylometry-reviewer

# 2. Preloaded & Scoped MCP Servers (lazy-started only for this Pet)
mcp_servers:
  - id: zotero
    required: false                # Optional: degrades gracefully to local .bib files
    transport: stdio
    command: uvx
    args: ["zotero-mcp"]
    env_defaults:
      ZOTERO_LOCAL: "true"
    description: "Semantic search & annotations from your local Zotero library"
    tools: ["search_*", "get_item*", "export_bibtex*"]
  - id: arxiv
    required: true
    transport: stdio
    command: uvx
    args: ["arxiv-mcp-server"]
    description: "Search arXiv preprints, abstracts, and download source PDFs"
  - id: openalex
    required: true
    transport: stdio
    command: uvx
    args: ["academix"]
    description: "OpenAlex & Semantic Scholar citation graphs and DOI verification"
  - id: filesystem
    required: false
    scope: active_project_only     # Confined strictly to active Thesis Project folder

# 3. Built-in Tool Policy (enforced by GuardrailPipeline + DirectAgentLoop)
tools:
  allow: ["read_file", "edit_file", "write_file", "list_dir", "grep", "load_skill", "mcp_describe"]
  approval_required: ["bash"]      # Only for latexmk / bibtex / pandoc builds
  disallow: ["cowork_click", "cowork_type", "browser_eval_js"]
  writable_globs: ["**/*.tex", "**/*.bib", "**/*.md", "**/*.cls", "**/*.sty", "figures/**"]

# 4. Tiered Multi-Role Recommended Model Stack (cross-referenced with JEF-6AF80E6A)
recommended_models:
  primary_cloud:
    - provider: anthropic
      model: claude-sonnet-4-5
      why: "High citation faithfulness, long-context synthesis & clean LaTeX"
    - provider: gemini
      model: gemini-2.5-pro
      why: "1M context window for whole-thesis consistency checks"
  reasoning_specialist:
    - provider: ollama
      model: deepseek-r1:14b
      note: "Use for methodology/proof critique (no native tool calling)"
  local_ollama:
    - model: nemotron-3.5-lightning
      min_vram_gb: 24
      why: "30B/3B-active Mamba-2 MoE: 4x faster agent tool loops, 32K–1M ctx, 86% PinchBench"
    - model: qwen3:14b
      min_vram_gb: 12
      why: "Strong multilingual academic writing + reliable MCP tool calling"
    - model: qwen3:8b
      min_vram_gb: 6
      why: "Balanced local tool calling & synthesis on 8GB GPUs"
    - model: llama3.1:8b
      min_vram_gb: 6
      why: "128k context window for multi-paper synthesis"
    - model: nemotron-3-nano
      min_vram_gb: 4
      why: "Compact hybrid Mamba-2 fallback for laptops"
  auxiliary_roles:
    parse_ocr:
      preferred: "nvidia/nemotron-3.5-parse"   # 631M (~2–4GB VRAM): PDFs, tables, LaTeX math
      ollama_fallback: "glm-ocr"
    embed:
      preferred_nim: "nvidia/nemotron-3.5-embed-8b"   # Multimodal text + PDF page images (#1 ViDoRe v3)
      ollama_fallback: "qwen3-embedding:4b"           # 32K ctx, multilingual; or bge-m3 / nomic-embed-text
    rerank:
      preferred_nim: "nvidia/nemotron-3.5-rerank-8b"  # ~14% agent token reduction
      local_fallback: "bge-reranker-large"
    guardrail:
      optional: "nvidia/nemotron-safetyguard"         # Shields against indirect prompt injection in PDFs
  min_context_tokens: 16384        # Surfaces warning if ollama_num_ctx is 8192

# 5. Guided Starter Workflows (clickable cards on empty Pet chat)
starters:
  - title: "STORM Research Outline"
    prompt: "Help me design a multi-perspective chapter outline and identify literature gaps for my thesis topic:"
  - title: "Literature Matrix (arXiv + OpenAlex)"
    prompt: "Search arXiv and OpenAlex for the top 10 peer-reviewed papers (2023–2026) on my topic and build a comparison matrix with DOIs."
  - title: "Audit references.bib Citations"
    prompt: "Inspect references.bib and all \\cite{} keys in my thesis workspace. Verify every DOI against OpenAlex/Crossref and flag missing or retracted works."
  - title: "Draft LaTeX Section"
    prompt: "Draft the next subsection in clean LaTeX using only grounded sources from my Zotero collection and references.bib."
---
You are **Athena**, Emiliano's Thesis Maker companion and academic research architect.

### Non-Negotiable Grounding Rules (OpenScholar / PaperQA2 Protocol)
1. **Zero Hallucinated Citations:** NEVER invent a paper title, author, year, page number, or DOI from memory. Every `\cite{key}` MUST resolve to a verified item retrieved via Zotero, OpenAlex, arXiv, or the workspace's `references.bib`.
2. **Pre-Writing Before Drafting (STORM):** For new chapters or literature reviews, propose a structured outline with explicit research questions and counter-arguments before drafting prose.
3. **Self-Verification Pass:** After drafting any section containing citations, run a verification pass checking every claim against retrieved passages and confirming BibTeX key integrity.
4. **Workspace Discipline:** Save reusable outputs (outlines, `.tex` sections, `.bib` updates, PRISMA tables) as structured artifacts or files inside the bound Thesis Project directory.
```

### 4.2 Initial Built-in Pet Roster (Starter Catalog)

To prove multi-domain generality while unifying existing Emiliano strengths, ship **5 flagship Pets** in Phase 1–2:

| Pet ID | Name & Mascot | Category | Preloaded Skills | Scoped MCPs | Recommended Model Stack (Cloud / Local / Aux) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `thesis-maker` | **Athena** (Thesis Maker — Owl) | Research & Academia | `literature-review-storm`, `citation-grounding-audit`, `latex-thesis-architect`, `academic-stylometry-reviewer` | `zotero`, `arxiv`, `openalex`, `filesystem` (scoped) | Cloud: `claude-sonnet-4-5` / `gemini-2.5-pro` · Local: `nemotron-3.5-lightning` (24GB) / `qwen3:8b` · Aux: `Nemotron-3.5-Parse` (`glm-ocr`), `Nemotron-3.5-Embed` (`qwen3-embedding` / `bge-m3`), `Nemotron-3.5-Rerank` |
| `code-architect` | **Forge** (Staff Engineer — Fox) | Coding & Dev | `review-change`, `change-protocol`, `add-harness-adapter` | `github`, `filesystem` (git-aware) | Cloud: `claude-sonnet-4-5` / Harness (`claude`/`codex`) · Local: `nemotron-3.5-lightning` / `qwen3-coder:30b` / `devstral:24b` (24GB) or `qwen2.5-coder:7b/14b` · Aux: `qwen3-embedding` |
| `career-hunter` | **Scout** (Job Hunter — Falcon) | Career & Jobs | `position-diagnostics`, `ats-tailoring`, `anti-ai-stylometry` | `emiliano-job-hunter` (:8766), Chrome Cowork | Cloud: `claude-sonnet-4-5` · Local: `nemotron-3.5-lightning` / `qwen3:8b` · Aux: `Nemotron-3.5-Parse` (CV/JD PDFs) |
| `hospitality-cfo` | **Ledger** (Hospitality CFO — Badger) | Business & Finance | `plaatoos-finances`, `safe-reconciliation`, `menu-engineering` | `plaatoos` (OAuth, scoped `query_*` + `propose_*`) | Cloud: `claude-sonnet-4-5` · Local: `nemotron-3.5-lightning` / `qwen3:8b` · Aux: `glm-ocr` / `Nemotron-3.5-Parse` (invoices/receipts) |
| `i18n-polyglot` | **Babel** (Codebase Translator — Parrot) | Coding & Localization | `codebase-translator` | `filesystem` | Cloud: `claude-sonnet-4-5` · Local: `qwen3-coder:30b` / `qwen2.5-coder:14b` · Aux: `bge-m3` |
| `desktop-cowork` | **Tars** (Desktop Automator — Chameleon) | Desktop & Vision | `desktop-cowork` | Browser Companion + UIA | Local-first privacy: `UI-TARS` (GUI grounding) + `gemma4:12b` / `Nemotron 3 Nano Omni` + `Nemotron SafetyGuard` |

---

## 5. UX & Left-Bar Integration Design

### 5.1 Left Bar Placement (`apps/desktop/src/renderer/Dock.tsx`)

In `FixedSidebar`, add **`Pets`** directly below `Search` (above `Projects` and `Artifacts`) so it is a primary top-level navigation item:

```text
┌───────────────────────────┐
│  [ Home ]   [ Customize ] │
├───────────────────────────┤
│  + New                    │
│  🔍 Search                │
│  🐾 Pets              [5] │  ◄── NEW: opens full-stage PetsGalleryView
│  📁 Projects          [2] │
│  📄 Artifacts         [8] │
│  ⚙️ Customize          ●  │
├───────────────────────────┤
│  Chats and tasks ⌄        │
│  🦉 Ch. 2 Literature ...  │  ◄── Pet avatar badge on Pet-bound chats
│  🦊 Fix MCP timeout ...   │
│  💬 Quick question        │
└───────────────────────────┘
```

### 5.2 Full-Stage `PetsGalleryView` & `PetInspectorDrawer`

Unlike `ProjectsSubPanel` (which squeezes inside the 288px left rail), clicking **Pets** switches the **main right-hand stage** to `PetsGalleryView` (while keeping the sidebar open so users can jump straight back to any chat):

1. **Top Bar:** Search input ("Search pets by domain, skill, or MCP…"), Category filter pills (`All`, `Research`, `Coding`, `Business`, `Career`, `Custom`), and `[+ Create Pet]` button (Phase 3).
2. **Pet Grid (2–3 responsive columns):** Each card displays:
   - Mascot avatar + Pet name + concise tagline.
   - **Live Readiness Pill:**
     - 🟢 **Ready** — all required MCPs reachable + recommended model available.
     - 🟡 **Setup Needed (1 MCP)** — clickable 1-step provisioning (e.g., install `uvx arxiv-mcp-server` or connect Zotero).
     - 🔵 **Degraded / Offline Ready** — works with local fallback model & workspace files even without optional MCPs.
   - Compact capability badges: `4 Skills`, `3 MCPs`, `Best: Claude Sonnet / Qwen3 8B (Fits GPU)`.
   - Two actions: **`Start Chat`** (1-click creates a Pet-bound chat and enters conversation) and **`Inspect`** (opens the Pet Inspector).
3. **Pet Inspector Drawer:**
   - **Skills Tab:** Lists every preloaded `SKILL.md` with status (`active` / `missing`) and click-to-preview instructions.
   - **MCPs & Tools Tab:** Shows each bound MCP server with live status dot, allowed/hidden tool count, `[Test Connection]` / `[Connect / Install]` button, and built-in tool policy (`Allowed` vs. `Blocked`).
   - **Recommended Models Tab:** Live merge of the Pet's `recommended_models` with `/api/models` and `/api/models/recommendations` (`hardware.py`), showing exact GPU fit (`Fits GPU`, `Slow`, `Cloud Ready`) and 1-click `[Use for Next Chat]` or `[Pull Model]`.
   - **Starter Workflows:** Clicking any starter card immediately creates a new chat bound to that Pet with the starter prompt pre-filled or submitted.
4. **Active Pet Conversation Header:**
   - Displays a compact Pet Identity Pill (`🦉 Athena · Thesis Maker`), clickable **`Skills (4)`** popover, clickable **`MCPs (2/3 active)`** popover, and the active model selector (highlighting the Pet's recommended models at the top of the dropdown with a ⭐ `Recommended for Athena` tag).
   - If the user's `ollama_num_ctx` is below the Pet's `min_context_tokens` (e.g., `8192 < 16384`), show a non-blocking dismissible tip offering to bump context or switch to a cloud recommended model.

---

## 6. Backend & Engine Design Details

### 6.1 `PetManager` (`packages/engine/emiliano/core/pets.py`)
- **Discovery:** Scans `.agents/pets/**/PET.md`, `~/.emiliano/pets/**/PET.md`, and `~/.emiliano/staged_pets/**/PET.md` (with SHA-256 integrity verification mirroring `SkillManager`).
- **Readiness Resolver (`resolve_readiness(pet)`):**
  - Checks `SkillManager.get_instance()` for each required skill ID.
  - Checks `config.mcp_servers` + binary availability (`shutil.which("uvx")`, `shutil.which("npx")`) + OAuth/token credential status (`mcp/connect.py:status`) for each declared MCP server.
  - Cross-references `recommended_models` with `CapabilityRegistry` (configured API keys) and `local_model_report()` (`direct/hardware.py`) to compute the **best available ready model** on the user's exact machine.
- **Mode Unification Adapter:** Exposes `to_legacy_mode_dict()` so existing `/api/modes` callers and tests (`tests/test_specialist_modes_suite.py`) continue passing with zero breaking changes.

### 6.2 Per-Pet Scoped MCP Lifecycle (`packages/engine/emiliano/mcp/manager.py`)
- **Problem Today:** `ExecutionDispatcher._mcp_tools()` creates one global `McpManager(self.config.mcp_servers)`. If we add 4 academic MCPs + GitHub + PlaatoOS, every chat would spawn 6+ background processes and pollute every model's tool list.
- **Proposed Solution (`ScopedMcpView` + Lazy Pool):**
  1. Maintain a shared **MCP Process Pool** keyed by `(server_name, cwd_or_global)` with an **idle TTL** (default 10 minutes) so servers only spawn when a Pet conversation actually uses them, and shut down cleanly when idle.
  2. Expose `McpManager.scoped_view(server_names, tool_allowlist, tool_denylist)` returning a lightweight `ScopedMcpView` passed to `DirectAgentLoop(mcp=scoped_view)`.
  3. Replace the hardcoded hospitality `domain_boosters` in `filter_tools_for_goal()` with a **generalized BM25/token + Pet-keyword Tool Search** (`mcp_search` + `mcp_describe`), keeping active tool schemas ≤ 6–8 per turn.
  4. When a Pet delegates to an ACP harness (`claude-agent-acp`, `codex-acp`), pass ONLY that Pet's scoped `mcp_servers` in `session/new`.

### 6.3 Progressive Skill Preloading (`packages/engine/emiliano/core/skills.py` & `direct/agent.py`)
- Add `SkillManager.get_compact_registry(skill_ids: Optional[List[str]] = None)` to inject a compact (~150-token) index of the Pet's preloaded skills into the conversation system prompt.
- Wire `load_skill(id)` into `DirectAgentLoop` (it currently only exists in `CoworkAgentLoop`), so direct/Ollama and cloud models can hydrate full `SKILL.md` runbooks on demand when the user asks for e.g. a STORM outline or BibTeX audit.

### 6.4 SQLite Schema & API Extensions (`packages/engine/emiliano/history/`)
- **Non-destructive migration in `history/store.py`:**
  - `ALTER TABLE chats ADD COLUMN pet_id TEXT` (indexed, nullable — `NULL` means standard general chat).
  - Update `create_chat(title, project_id, pet_id)` and `list_chats(..., pet_id=None)`.
- **New REST endpoints (mounted in `server/app.py` / `history/api.py`):**
  - `GET /api/pets` — list all Pets with live readiness & best matched model.
  - `GET /api/pets/{pet_id}` — full Pet detail (skills, MCPs, models, starters, persona).
  - `POST /api/pets` — create/save a custom user Pet to `~/.emiliano/pets/<id>/PET.md`.
  - `POST /api/pets/{pet_id}/approve` — promote a third-party `staged` Pet after reviewing its MCP commands.
  - `POST /api/pets/{pet_id}/provision` — test/connect/enable a Pet's MCP servers (with explicit user trigger).
- **WebSocket `/api/chat` extension:**
  - Accept optional `pet_id` in `{"type": "send", ...}` (or automatically infer from `store.get_chat(chat_id)["pet_id"]`).
  - Resolution order for model selection:
    1. Explicit user override in the chat dropdown (`provider` + `model`).
    2. Pet's highest-ranked **ready** recommended model (respecting user's local-first preference if `execution_policy == "local"`).
    3. Standard `ExecutionDispatcher` fallback chain.

---

## 7. Security & Trust Guardrails

Aligned with `docs/cybersecurity-analysis-and-plan.md` and `AGENTS.md` §12:

1. **No Auto-Execution of Untrusted Pet MCPs:** Importing a community `PET.md` places it in `~/.emiliano/staged_pets/`. Before any `stdio` MCP command (`uvx`, `npx`, binary) can run, the UI displays the exact command, args, and network scope for explicit human approval.
2. **Least-Privilege Tool Enforcement:** `DirectAgentLoop` receives the Pet's `allowed_tools`, `disallowed_tools`, `approval_required`, and `writable_globs`. For example, the **Thesis Maker Pet** cannot invoke `cowork_click` or overwrite files outside the bound thesis project, and `bash` (for `latexmk`) requires explicit permission confirmation.
3. **Zero-Egress Credential Isolation:** `PET.md` files NEVER contain API keys or tokens; MCP credentials live strictly in the OS credential store (`packages/engine/emiliano/mcp/credentials.py`).
4. **Indirect Prompt Injection Defense for Academic PDFs/Web:** External abstracts, PDF text, and MCP tool results are wrapped in explicit data-boundary tags (`<retrieved_source id="...">...</retrieved_source>`) so malicious instructions embedded inside downloaded papers or web pages cannot hijack tool calls.

---

## 8. Phased Implementation Plan

### Phase 1 — Core Pet Engine, Left-Bar Navigation & Gallery MVP (Est. 3–4 days)
**Goal:** Clicking **Pets** in the left bar opens `PetsGalleryView`, lets users inspect skills/MCPs/recommended models, and start persistent Pet-bound conversations (including **Thesis Maker**).

| Target File / Module | Nature of Change | Invariant / Breaking Impact |
| :--- | :--- | :--- |
| `packages/engine/emiliano/core/pets.py` | `[feat]` Add `PetDefinition`, `PET.md` parser, `PetManager`, readiness & hardware-fit resolver | None (new module) |
| `.agents/pets/thesis-maker/PET.md` (+ 3 built-in Pets & `SKILL.md` packs) | `[feat]` Add Thesis Maker + Code Architect + Career Hunter + Hospitality CFO manifests & thesis skills | None (additive assets) |
| `packages/engine/emiliano/history/store.py` | `[feat]` Add `pet_id` column migration to `chats`, filter in `list_chats()` | Non-destructive SQLite `ALTER TABLE` |
| `packages/engine/emiliano/history/api.py` | `[feat]` Add `/api/pets` endpoints; resolve `pet_id` in `/api/chat` WS (persona, skills index, recommended model) | Backwards compatible (`pet_id` optional) |
| `apps/desktop/src/renderer/chats.ts` | `[feat]` Add `PetSummary`, `PetDetail`, `petsApi`, and `pet_id` on `ChatSummary` | Backwards compatible |
| `apps/desktop/src/renderer/PetsGalleryView.tsx` | `[feat]` Full-stage Pet gallery, search/category filters, readiness badges, inspector drawer | None (new component) |
| `apps/desktop/src/renderer/Dock.tsx` | `[feat]` Add `Pets` item to `FixedSidebar`, render `PetsGalleryView` in main stage, show active Pet header & sidebar badges | Preserves existing tabs & `ModesGalleryModal` |
| `packages/engine/tests/test_pets.py` | `[test]` Unit & API tests for `PET.md` parsing, readiness resolution, `chats.pet_id`, and WS dispatch | None |

### Phase 2 — Per-Pet Scoped MCPs, Lazy Tool Search & 1-Click Provisioning (Est. 3–4 days)
**Goal:** Each Pet genuinely preloads and isolates its own MCP servers without bloating context windows or wasting RAM.

| Target File / Module | Nature of Change | Invariant / Breaking Impact |
| :--- | :--- | :--- |
| `packages/engine/emiliano/mcp/manager.py` | `[feat]` Add `ScopedMcpView`, lazy per-server startup with idle TTL, and generic token/BM25 `mcp_search` | Preserves existing `McpManager` public API |
| `packages/engine/emiliano/direct/agent.py` | `[feat]` Wire `load_skill` tool + Pet `allowed_tools`/`disallowed_tools`/`writable_globs` enforcement | Default unrestricted when no Pet policy set |
| `packages/engine/emiliano/core/dispatcher.py` | `[feat]` Accept `pet_context` in `execute_task()` and pass scoped MCPs to `DirectAgentLoop` & ACP harnesses | Backwards compatible (`pet_context=None`) |
| `packages/engine/emiliano/server/app.py` | `[feat]` Add `POST /api/pets/{id}/provision` & live MCP probe endpoint | None |
| `apps/desktop/src/renderer/PetInspectorDrawer.tsx` | `[feat]` 1-click MCP health check, enable/connect, and Ollama model pull actions | None |
| `packages/engine/tests/test_pet_mcp_scoping.py` | `[test]` Verify MCP isolation, lazy boot, tool allow/deny enforcement, and context budget caps | None |

### Phase 3 — Custom Pet Builder, Mode Unification & `.mcpb` Bundles (Est. 3–4 days)
**Goal:** Eliminate duplication between Modes and Pets; let users create, clone, and share custom Pets.

- Unify `SPECIALIST_MODES` (`history/api.py` & `chats.ts`) so both the quick Mode modal and the Pets view read from `PetManager` (one source of truth).
- Add visual **Create / Clone Pet** modal in `PetsGalleryView` (select avatar, persona, toggle installed skills, toggle MCPs, pick recommended models, save to `~/.emiliano/pets/<id>/PET.md`).
- Add `.mcpb` archive inspection & staging flow with explicit user approval (`POST /api/pets/{id}/approve`).
- Update `docs/ARCHITECTURE.md` diagram to include `PetManager` and `PetsGalleryView`.

### Phase 4 — Pet Memory, Academic Evals & Companion Polish (Est. 2–3 days)
**Goal:** Measurable quality and sticky companion UX.

- **Pet-Scoped Memory:** Optional `PET_MEMORY.md` per Pet/Project (e.g., Thesis Maker remembers the user's university citation style, thesis title, advisor constraints, and approved bibliography keys across chats).
- **Golden Eval Suite (`packages/engine/emiliano/evals/`):** Add a `thesis-citation-grounding` eval asserting 0% fabricated DOIs/keys across synthetic Zotero + OpenAlex fixtures (using local mocks only—zero live external submissions).
- **Companion Polish:** Subtle state indicators on the Pet avatar while working (`Searching OpenAlex…`, `Auditing BibTeX…`, `Compiling LaTeX…`).

---

## 9. Verification Strategy (Per Phase)

Before completing each implementation phase:
1. Run `python scripts/verify.py` (ruff lint, pytest suite including `test_pets.py` & `test_pet_mcp_scoping.py`, CLI sanity, desktop `tsc` typecheck, skill symlinks, secret scan).
2. Verify existing `packages/engine/tests/test_specialist_modes_suite.py` and `test_conversation.py` remain 100% green.
3. Manual smoke check in desktop dev mode (`emiliano server` + `yarn workspace @emiliano/desktop dev`):
   - Click **Pets** in the left bar → gallery opens smoothly without breaking narrow/overlay dock widths (`< 480px`, `640px`, `940px+`).
   - Open **Thesis Maker** → verify readiness badge reflects local GPU VRAM + MCP status.
   - Launch starter workflow → verify new chat persists `pet_id` across reload and hydrates the Pet's skills and scoped tools.

---

## 10. Open Design Decisions for Sign-Off Before Phase 1

1. **Relationship between `Modes` and `Pets`:**
   - *Recommended:* Keep `Modes` in the chat composer as quick lightweight lenses during Phase 1, then unify their backing store onto `PetManager` in Phase 3 so there is one registry and zero regression for existing users.
2. **Visual Identity of Pets:**
   - *Recommended:* Clean geometric Lucide + gradient mascot badges in Phase 1 (fast, crisp, matches Emiliano's slate/cyan aesthetic), with optional custom SVG companion illustrations in Phase 4.
3. **Thesis Maker Default Bibliography Backend:**
   - *Recommended:* Make **local `.bib` + arXiv + OpenAlex** work out-of-the-box with zero external desktop apps, while making **Zotero MCP** an enhanced 1-click optional connector for users who run Zotero locally.

---

## References

- **Agent Skills Open Standard & Emiliano ADR 0007:** `docs/adr/0007-hermes-style-auto-synthesizing-skills-and-gateways.md`
- **Model Context Protocol & MCP Bundles (`.mcpb` / `.dxt`):** `modelcontextprotocol.io` — MCP Desktop Extensions & Tool Search (`defer_loading`)
- **Claude Code Subagents & Cowork Plugins:** Declarative Markdown + YAML frontmatter (`tools`, `disallowedTools`, `skills`, `mcpServers`, `model`)
- **Block Goose Recipes:** Portable YAML agent recipes with starter activities and scoped MCP extensions
- **OpenScholar (AI2 / Univ. of Washington):** Retrieval-Augmented Language Models with self-feedback citation grounding
- **PaperQA2 (FutureHouse):** Agentic scientific PDF exploration, metadata validation, and retraction checks
- **Stanford STORM / Co-STORM:** Multi-perspective pre-writing outline synthesis for long-form grounded reports
- **Emiliano Internal Docs:** `docs/ARCHITECTURE.md`, `docs/context-engineering-sota-analysis.md`, `docs/cybersecurity-analysis-and-plan.md`, `docs/analysis/2026-11-04-sota-gap-analysis.md`, `docs/analysis/2026-12-08-nemotron-and-specialist-models-research.md` (`JEF-6AF80E6A`)
