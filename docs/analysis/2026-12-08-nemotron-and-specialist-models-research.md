# NVIDIA Nemotron 3.5 & Task-Specialized Open Models: Research & Integration Plan for Emiliano

- **Date:** 2026-12-08
- **Task:** `JEF-6AF80E6A` (cross-linked with `JEF-C287058C` — Emiliano Pets)
- **Status:** Proposal (Ready for Review & Phased Integration)
- **Scope:** Evaluation of **NVIDIA Nemotron 3.5 Lightning**, **Nemotron 3.5 Embed**, **Nemotron 3.5 Rerank**, **Nemotron 3.5 Parse**, **Nemotron SafetyGuard**, and best-in-class open-weight specialist models (Ollama + NIM/vLLM) mapped to Emiliano's task roles and hardware tiers.

---

## Executive Summary

Today Emiliano treats every local model as a single monolithic chat LLM: `packages/engine/emiliano/direct/hardware.py` lists 7 general/coding Ollama models (`qwen3:1.7b` through `qwen2.5-coder:14b`), `packages/engine/emiliano/core/frontier_router.py` routes only across OpenAI (`gpt-4o-mini` / `gpt-4o` / `o3-mini`), and `packages/engine/emiliano/direct/ollama.py` exposes no embedding, reranking, OCR/parsing, or safety-classifier primitives.

In 2026, the open-weights landscape shifted decisively toward **compound, task-specialized model stacks**—led by NVIDIA's **Nemotron 3 / 3.5 family** (hybrid Mamba-2 + Transformer MoE architecture under the commercial-friendly **OpenMDW-1.1** license) alongside specialized Ollama-native models (**Qwen3-Embedding**, **Qwen3-Coder MoE**, **Devstral**, **GLM-OCR**, **Gemma 4**, **BGE-M3**, **UI-TARS**).

Key strategic conclusions for Emiliano:
1. **`Nemotron 3.5 Lightning` (30B total / 3B active MoE)** is an ideal local **Agent Execution Engine** for 24GB+ VRAM machines (`ollama run nemotron-3.5-lightning`): 4× higher throughput on multi-step tool loops, native `<tool_call>` XML compatibility with Emiliano's `DirectAgentLoop`, 1M native context, and **51.56 SWE-bench Verified / 86.0% PinchBench**.
2. **`Nemotron 3.5 Embed` (1B / 8B)**, **`Nemotron 3.5 Rerank` (8B)**, and **`Nemotron 3.5 Parse` (631M)** form the #1 SOTA open-weight **Multimodal Document & RAG Stack** (dominating RTEB and ViDoRe v3/v3.1, cutting downstream agent token burn by ~14%). Because they target **NVIDIA NIM / vLLM / OpenAI-compatible APIs** rather than native Ollama tags, Emiliano should pair them with **zero-Docker Ollama local counterparts** (`qwen3-embedding`, `bge-m3`, `nomic-embed-text`, `glm-ocr`) so every user gets a working pipeline regardless of whether they run Ollama-only or NVIDIA NIM/API.
3. **`Nemotron SafetyGuard`** directly addresses Emiliano's cybersecurity gaps (`docs/cybersecurity-analysis-and-plan.md`), providing a zero-egress prompt-injection and policy judge for `packages/engine/emiliano/core/guardrails.py`.
4. **Pets Synergy (`JEF-C287058C`):** Upgrading Emiliano from "one model per chat" to a **Role-Based Model Stack** allows every Pet (e.g., **Thesis Maker**, **Code Architect**, **Desktop Cowork**) to pair its primary chat/tool model with dedicated Parse, Embed, Rerank, Vision/GUI, and Safety models matched automatically to the user's GPU VRAM.

---

## 1. Deep Dive: NVIDIA Nemotron 3 / 3.5 Ecosystem (2025–2026)

NVIDIA moved beyond Llama fine-tunes into natively pretrained **Hybrid Mamba-2 + Transformer Mixture-of-Experts (MoE)** architectures (`Nemotron-H` backbone) governed by the commercial-friendly **OpenMDW-1.1** license. Interleaving state-space (Mamba-2) layers with sparse attention drastically lowers KV-cache growth over long contexts (up to 1M tokens) while sparse MoE routing keeps active compute tiny per token.

### 1.1 Complete Nemotron Lineup & Technical Specs

| Model | Role | Total / Active Params | Context | Key 2026 Benchmarks | Local VRAM / Runtime | Deployment Path for Emiliano |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Nemotron 3.5 Lightning** | High-speed agent execution & tool loops | **30B / 3B active** (Mamba-2 + MoE) | Up to 1M (32K default @ 24GB) | MMLU-Pro **81.94**, GPQA Diamond **75.5**, SWE-bench Verified **51.56**, PinchBench **86.0%**, **4× throughput** | **~19–24 GB** (Q4 / NVFP4) · 60GB+ BF16 | **Native Ollama** (`ollama run nemotron-3.5-lightning`) + NIM / OpenRouter |
| **Nemotron 3 Nano / Nano Omni** | Compact edge agent & multimodal sub-agent | 4B / 9B / 30B-A3B | Up to 1M (RULER 87.5% @ 64K) | GPQA Diamond **73.04%**, SWE-bench **38.8%**; text+image+audio (Omni) | **~3–8 GB** (4B/9B Q4) · ~20GB (30B-A3B) | **Native Ollama** (quantized tags) + Hugging Face / NIM |
| **Nemotron 3 Super / Super VL** | Multi-agent enterprise workhorse & dense vision | **120B / 12B active** (MoE) | Up to 1M | High-throughput multi-agent synthesis & document/schematic VL | Workstation / multi-GPU or Cloud NIM | NVIDIA NIM / vLLM / OpenAI-compatible API |
| **Nemotron 3 Ultra** | Frontier deep reasoning & research | **550B / 55B active** (LatentMoE + MTP) | Up to 1M | Flagship math, code, deep reasoning (adjustable thinking budget) | Datacenter / Cloud NIM | NVIDIA NIM / Cloud API |
| **Nemotron 3.5 Embed (1B & 8B)** | Unified multimodal + multilingual embeddings | **1B** and **8B** | 32K | **#1 RTEB** dense retrieval; **#1 ViDoRe v3 / v3.1** (text + PDF page images in one vector space) | 1B: **~4–8 GB** · 8B: **~16–24 GB** (NVFP4/Q4) | **NVIDIA NIM / vLLM / DeepInfra / Baseten** (OpenAI-compat `/embeddings`) |
| **Nemotron 3.5 Rerank (8B)** | Cross-encoder evidence & tool reranker | **8B** | 32K | Cuts downstream agent token burn by **~14%** via higher top-k precision | ~16–24 GB (Q4/NVFP4) or NIM API | **NVIDIA NIM / vLLM / API** (`/rerank`) |
| **Nemotron 3.5 Parse** | Layout-aware PDF/document to Markdown parser | **631M** | 16K | Preserves reading order, bounding boxes, nested tables & math formulas | **~2–4 GB VRAM** (runs on almost any GPU!) | **Local Python / vLLM / NIM / Hugging Face** |
| **Nemotron SafetyGuard** | Multilingual jailbreak, PII & policy guardrail | Compact classifier | Short-mid | Trained on Nemotron Agentic Safety Dataset; blocks injection & drift | Low VRAM / NIM microservice | `GuardrailPipeline` plugin (NIM or local HF) |

### 1.2 Critical Compatibility Notes for Emiliano

1. **Direct XML Tool-Call Fit (`Nemotron 3.5 Lightning`):**
   - `DirectAgentLoop` (`packages/engine/emiliano/direct/agent.py`) already parses XML-style `<tool_call>` blocks. `nemotron-3.5-lightning` natively emits `<tool_call>` and exposes Ollama's thinking/reasoning toggle out of the box.
2. **Dynamic `num_ctx` Caveat on Ollama:**
   - Ollama defaults `nemotron-3.5-lightning` to **4K context** on GPUs under 24GB VRAM and **32K** on 24–48GB GPUs. Emiliano currently hard-codes `models.ollama_num_ctx: 8192` in `packages/engine/emiliano/core/config.py`. For hybrid Mamba-2 models (which have far smaller KV caches than pure Transformers), Emiliano should allow **per-model context overrides** (e.g., `32768` on 24GB VRAM for Lightning without spilling to CPU).
3. **Why NIM / OpenAI-Compatible Endpoints Matter for Embed, Rerank & Parse:**
   - Unlike `nemotron-3.5-lightning`, **Nemotron 3.5 Embed**, **Rerank**, and **Parse** are primarily packaged for **NVIDIA NIM / vLLM / Hugging Face / API** rather than `ollama pull`. Adding a single generic **`nvidia_nim` (or OpenAI-compatible microservice)** provider in `core/config.py` unlocks the entire Nemotron Retriever suite (both self-hosted Docker NIM and NVIDIA cloud API `integrate.api.nvidia.com/v1`) while keeping native Ollama fallbacks for zero-setup offline users.

---

## 2. Task-by-Task SOTA Model Comparison (Nemotron vs. Best Open Alternatives)

Each specialized role inside Emiliano maps to a clear **NVIDIA Nemotron option** and a **Native Ollama / Open-Weights counterpart**:

### Role 1: Fast Agent Execution & Multi-Step Tool Loops (`agent_exec`)
*Used by: `DirectAgentLoop`, MCP tool chains, Hospitality CFO, Outreach, general Pets.*

| Model | Architecture | Ollama Native? | Min VRAM (Q4) | Strengths | Best Fit in Emiliano |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`nemotron-3.5-lightning`** | 30B / 3B active Mamba-2 MoE | ✅ Yes | ~20–24 GB | 4× agent loop speed, 86% PinchBench, 51.56 SWE-bench, 1M native ctx | **#1 Local Agent Engine** on 24GB GPUs |
| **`qwen3:8b` / `qwen3:14b`** | Dense Transformer | ✅ Yes | 6 GB / 10 GB | Reliable JSON/XML tool calling, toggleable thinking | **Best 6–12GB VRAM** general tool caller |
| **`nemotron-3-nano`** (4B/9B) | Hybrid Mamba-2 | ✅ Yes | 3–7 GB | Long-context edge agent & fast sub-task routing | Low-VRAM laptops & background routines |
| **`qwen3:4b`** | Dense Transformer | ✅ Yes | 3–4 GB | Ultra-lightweight tool-capable floor | Entry-level 4GB VRAM fallback |

### Role 2: Software Engineering & Coding Agents (`coding`)
*Used by: `Code Architect Pet`, `Translator Pet`, `coding` mode, local repo refactoring.*

| Model | Architecture | Ollama Native? | Min VRAM (Q4) | Strengths | Best Fit in Emiliano |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`qwen3-coder:30b`** | 30B / ~3.3B active MoE | ✅ Yes | ~20–24 GB | 256K context window, fast MoE token rate, multi-file diffs | **#1 Local Coding MoE** on 24GB GPUs / 32GB Macs |
| **`devstral:24b`** | 24B Dense (Mistral + All Hands) | ✅ Yes | ~16–20 GB | **46.8% SWE-bench Verified**, specifically post-trained for agentic SWE loops | **#1 Pure SWE Agent** when stability > speed |
| **`nemotron-3.5-lightning`** | 30B / 3B active MoE | ✅ Yes | ~20–24 GB | **51.56 SWE-bench Verified** + general tool calling in one loaded model | Best **single-model rig** (avoids VRAM swaps) |
| **`qwen2.5-coder:7b` / `14b`** | Dense Transformer | ✅ Yes | 6 GB / 10 GB | Proven surgical `edit_file` accuracy | **Best 6–12GB VRAM** coding fallback |

### Role 3: Embeddings & Multimodal RAG (`embed`)
*Used by: **Thesis Maker Pet** (Zotero/PDF library), **Project Context Indexing**, **MCP Tool Search**, **Blackboard Semantic Memory**.*

| Model | Modalities | Ollama Native? | Size / VRAM | Context | Strengths & Trade-offs |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`Nemotron-3.5-Embed` (1B / 8B)** | **Text + PDF Page Images** (unified vector space) | ⚠️ NIM / vLLM / API | ~4–8 GB (1B) / ~16–24 GB (8B) | 32K | **#1 RTEB & ViDoRe v3/v3.1**. Embeds charts, tables & equations visually without breaking text indexes. |
| **`qwen3-embedding` (`0.6b`/`4b`/`8b`)** | Text + Code (100+ langs) | ✅ Yes (`/api/embed`) | 0.6 GB / 2.5 GB / 5 GB | 32K | **#1 Native Ollama Embedder** (~70.58 multilingual MTEB), Matryoshka adjustable dimensions, great for code + theses. |
| **`bge-m3`** | Text (Dense + Sparse + ColBERT) | ✅ Yes (`/api/embed`) | ~1.2 GB | 8K | **Best Hybrid Search** (exact DOI/keyword + semantic retrieval across Polish/Spanish/English). |
| **`snowflake-arctic-embed2`** | Multilingual Text | ✅ Yes (`/api/embed`) | ~1.2 GB | 8K | High BEIR precision for enterprise docs. |
| **`nomic-embed-text`** | English Text | ✅ Yes (`/api/embed`) | **274 MB** | 8K | **CPU-only / ultra-lightweight default**. |

### Role 4: Evidence & Tool Reranking (`rerank`)
*Used by: **Thesis Maker Pet** (PaperQA2/OpenScholar evidence filtering), **Scoped MCP Tool Search** (picking top-5 tools from 100+).*

| Model | Architecture | Deployment | Context | Strengths |
| :--- | :--- | :--- | :--- | :--- |
| **`Nemotron-3.5-Rerank` (8B)** | Cross-encoder (text + visual) | NIM / vLLM / API | 32K | **~14% token savings** on agent loops; pairs directly with Nemotron Embed. |
| **`bge-reranker-large`** (560M) | Cross-encoder | Local Python (`sentence-transformers` / ONNX) | 512–8K | Runs in < 1.5 GB RAM/VRAM on CPU or GPU; zero external server needed. |

### Role 5: Academic PDF & Document Parsing / OCR (`parse_ocr`)
*Used by: **Thesis Maker Pet** (ingesting multi-column scientific PDFs, math equations, tables), **Hospitality CFO Pet** (invoices, receipts, POS reports).*

| Model | Params / VRAM | Deployment | Strengths |
| :--- | :--- | :--- | :--- |
| **`Nemotron-3.5-Parse`** | **631M** (~2–4 GB VRAM) | Local HF / vLLM / NIM | Tiny footprint, 16K ctx, outputs structured Markdown with reading order, bounding boxes, tables, and LaTeX math. |
| **`glm-ocr`** | Compact VLM | **✅ Native Ollama** | Zero-setup Ollama option for layout-preserving Markdown extraction from dense PDFs & formulas. |

### Role 6: Vision & Desktop Cowork GUI Grounding (`vision_gui`)
*Used by: **Emiliano Cowork** (`packages/engine/emiliano/cowork/`), **Design Studio**, screen/HUD automation.*

| Model | Params / VRAM | Deployment | Strengths |
| :--- | :--- | :--- | :--- |
| **`UI-TARS`** | Specialized GUI Action VLM | Ollama / vLLM | Directly outputs screen coordinates & UI actions—unblocks Emiliano's P0 computer-use loop (`docs/analysis/2026-11-04-sota-gap-analysis.md`). |
| **`gemma4:12b`** | 12B Native Multimodal | **✅ Native Ollama** (~8–12 GB) | Native vision architecture (not bolted-on projector); strong at UI-to-code, charts, screenshots. |
| **`Nemotron 3 Nano Omni`** | Multimodal (Text+Img+Audio) | Ollama / NIM | Edge multimodal + voice companion potential. |

### Role 7: Deep Reasoning & Guardrails (`reasoning` & `guardrail`)
*Used by: Proof/methodology verification, security audits, `GuardrailPipeline`.*

| Model | Role | Deployment | Strengths & Constraints |
| :--- | :--- | :--- | :--- |
| **`deepseek-r1:14b` / `32b`** | Deep Reasoning | ✅ Native Ollama | Strong math/proof CoT; **no native JSON tool calling**—use strictly in reasoning/critique turns. |
| **`Nemotron SafetyGuard`** | Safety & Prompt-Injection Guardrail | NIM / Local HF | Multilingual jailbreak, indirect prompt-injection & topic-drift classifier for `core/guardrails.py`. |

---

## 3. Hardware-Tier Recommendations for Emiliano Users

Because Emiliano's `direct/hardware.py` already detects NVIDIA GPU VRAM and system RAM, Emiliano can auto-select the optimal **Compound Model Profile** per machine:

| Machine Profile | Agent Execution (`agent_exec`) | Coding (`coding`) | Embeddings (`embed`) | Parse / OCR (`parse_ocr`) | Vision / Cowork (`vision_gui`) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Tier A: Laptop / CPU / 4–6 GB VRAM** | `qwen3:4b` or `nemotron-3-nano` (4B) | `qwen2.5-coder:7b` (or `3b`) | `nomic-embed-text` (274MB) or `qwen3-embedding:0.6b` | `Nemotron-3.5-Parse` (631M) or `glm-ocr` | Cloud API / UIA-only |
| **Tier B: Mid-Range GPU (8–12 GB VRAM)** | `qwen3:8b` / `nemotron-3-nano` (9B) | `qwen2.5-coder:14b` (Q4) | `qwen3-embedding:4b` or `bge-m3` | `Nemotron-3.5-Parse` (631M) / `glm-ocr` | `gemma4:12b` (Q4) |
| **Tier C: Enthusiast GPU (24 GB VRAM — RTX 3090/4090/5090 / 32GB Mac)** | **`nemotron-3.5-lightning`** (30B-A3B, 32K ctx) | **`qwen3-coder:30b`** or **`devstral:24b`** (or Lightning) | **`qwen3-embedding:8b`** (Ollama) or **`Nemotron-3.5-Embed-1B`** | **`Nemotron-3.5-Parse`** (631M) | `gemma4:12b` + `UI-TARS` |
| **Tier D: Hybrid Local + NVIDIA NIM / Cloud Frontier** | `claude-sonnet-4-5` / `nemotron-3.5-lightning` | `claude-sonnet-4-5` / Harness (`claude`/`codex`) | **`Nemotron-3.5-Embed-8B`** + **`Nemotron-3.5-Rerank-8B`** (NIM) | **`Nemotron-3.5-Parse`** (NIM) | `gemini-2.5-pro` / `Nemotron 3 Super VL` |

> **VRAM Swapping Optimization (Important for Tier C 24GB GPUs):**
> `nemotron-3.5-lightning` Q4 occupies ~19–22GB VRAM. Running a heavy 8B embedder simultaneously on the same 24GB card will trigger Ollama LRU eviction (`models.auto_evict_lru: true` in `core/config.py`). Therefore, when `nemotron-3.5-lightning` is active on a 24GB card, pair it with **ultra-lightweight co-resident auxiliaries** (`qwen3-embedding:0.6b` ~0.6GB, `bge-m3` ~1.2GB, or `Nemotron-3.5-Parse` 631M ~2GB) OR offload `Nemotron-3.5-Embed-8B` / `Rerank-8B` to NVIDIA NIM API!

---

## 4. Proposed Multi-Role Specialist Routing Architecture

### 4.1 Color Legend (Matching `docs/ARCHITECTURE.md`)

| Color | Meaning |
| :--- | :--- |
| 🟦 Blue | Emiliano code: `RoleModelRouter`, `OllamaManager`, `GuardrailPipeline`, `Pets` |
| 🟪 Purple | Inputs: User prompt, attached PDFs/screenshots, active Pet `model_stack` |
| 🟨 Yellow | Decisions: Hardware VRAM check, MoE fit rating, SafetyGuard check, Role selection |
| 🟩 Green | Outputs: Structured Markdown, vector index, ranked evidence, grounded answer |
| ⬜ Grey | Model runtimes: Local Ollama, NVIDIA NIM / vLLM, Cloud APIs |
| 🟥 Red | Risky inputs: Untrusted PDFs / web DOM / Cowork actions |

### 4.2 Compound Specialist Model Flow (Example: Thesis Maker & Cowork Pets)

```mermaid
flowchart TD
    req["🟪 User Request + Active Pet<br/>(e.g. Thesis Maker + PDFs or Cowork Goal)"] --> guard_in

    guard_in{"🟨 Input Safety Gate<br/>GuardrailPipeline +<br/>optional Nemotron SafetyGuard"} -->|blocked| deny["🟥 Blocked / Sanitized Notice"]
    guard_in -->|allowed| router["🟦 RoleModelRouter<br/>(core/role_router.py + hardware.py)"]

    router -->|"Role: parse_ocr<br/>(PDFs, tables, math)"| parse["⬜ Nemotron-3.5-Parse (631M)<br/>or Ollama glm-ocr"]
    parse --> md["🟩 Clean Structured Markdown<br/>+ Bounding Boxes & LaTeX"]

    md -->|"Role: embed<br/>(Chunk + Page Image Vectors)"| embed["⬜ Nemotron-3.5-Embed (1B/8B NIM)<br/>or Ollama qwen3-embedding / bge-m3"]
    embed --> vec[("🟩 Local Vector Store<br/>Zotero / Project / Tool Index")]

    vec -->|"Role: rerank<br/>(Top-K Precision Filter)"| rerank["⬜ Nemotron-3.5-Rerank (8B NIM)<br/>or local bge-reranker-large"]
    rerank --> ctx["🟩 High-Signal Grounded Context<br/>(~14% fewer agent tokens)"]

    router -->|"Role: vision_gui<br/>(Cowork Screen Grounding)"| vgui["⬜ UI-TARS / gemma4:12b<br/>(local-only privacy default)"]
    vgui --> ctx

    ctx -->|"Role: agent_exec / coding / reasoning"| exec{"🟨 Hardware & Pet Affinity Match<br/>VRAM fit + Tool-Call capability"}
    exec -->|"24GB Local Fast Loop"| light["⬜ Ollama: nemotron-3.5-lightning<br/>or qwen3-coder:30b / devstral:24b"]
    exec -->|"6-12GB Local"| mid["⬜ Ollama: qwen3:8b / 14b<br/>or nemotron-3-nano"]
    exec -->|"Cloud / Frontier / Deep Proof"| cloud["⬜ Anthropic / Gemini /<br/>DeepSeek-R1 / NIM Super-Ultra"]

    light & mid & cloud --> out["🟩 Grounded Reply, Citations & Artifacts"]

    classDef input fill:#ede9fe,stroke:#7c3aed,color:#3b0764
    classDef ours fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef gate fill:#fef9c3,stroke:#ca8a04,color:#713f12
    classDef output fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef external fill:#f3f4f6,stroke:#6b7280,color:#374151
    classDef risk fill:#fee2e2,stroke:#dc2626,color:#7f1d1d

    class req input
    class router ours
    class guard_in,exec gate
    class md,vec,ctx,out output
    class parse,embed,rerank,vgui,light,mid,cloud external
    class deny risk
```

---

## 5. Concrete Integration Plan for Emiliano

### Phase A — Catalog, Hardware Fit & Knowledge Base Refresh (1–2 days, Zero Risk)
| Target File / Module | Nature of Change | Breaking / Invariant Impact |
| :--- | :--- | :--- |
| `packages/engine/emiliano/direct/hardware.py` | `[feat]` Add `role`, `active_params_b`, and `is_moe` metadata to `SUGGESTED_MODELS`; add `nemotron-3.5-lightning`, `nemotron-3-nano`, `qwen3-coder:30b`, `devstral:24b`, `qwen3-embedding:0.6b/4b/8b`, `bge-m3`, `glm-ocr`, `gemma4:12b`; respect MoE co-residency headroom in `rate_fit()` | Backwards compatible (extra optional fields) |
| `apps/desktop/src/renderer/modelsKnowledge.ts` | `[feat]` Add rich `ModelKnowledge` cards (strengths, considerations, VRAM, role tags, benchmarks) for Nemotron 3.5 Lightning, Nemotron 3 Nano, Nemotron 3.5 Embed/Rerank/Parse, Qwen3-Coder, Qwen3-Embedding, Devstral, GLM-OCR, Gemma 4, and UI-TARS | None |
| `packages/engine/emiliano/core/config.py` | `[feat]` Add optional `ModelRolesConfig` (`agent_exec`, `coding`, `embed`, `rerank`, `parse_ocr`, `vision_gui`, `guardrail`) and `nvidia_nim_api_key` / `nvidia_nim_base_url` (default `https://integrate.api.nvidia.com/v1`, key read via `CredentialManager`) | Backwards compatible defaults |

### Phase B — Local Embeddings, Reranking & NIM Provider Wiring (2–3 days)
| Target File / Module | Nature of Change | Breaking / Invariant Impact |
| :--- | :--- | :--- |
| `packages/engine/emiliano/direct/ollama.py` | `[feat]` Add `embed(model, texts)` calling Ollama `/api/embed` and per-model `num_ctx` resolution (so `nemotron-3.5-lightning` gets `32768` on 24GB GPUs instead of truncating at `8192`) | None |
| `packages/engine/emiliano/direct/specialists.py` | `[feat]` Thin unified client for `embed()`, `rerank()`, and `parse_document()` supporting **Local Ollama**, **NVIDIA NIM / OpenAI-compatible HTTP**, and graceful local fallbacks (`bge-reranker-large`, `pypdf` fallback) | New module |
| `packages/engine/emiliano/mcp/manager.py` | `[feat]` Optional embedding/rerank-accelerated **MCP Tool Search** (using `qwen3-embedding:0.6b` or `Nemotron-3.5-Embed`) when a Pet has > 25 tools | Falls back cleanly to lexical token scoring |
| `packages/engine/emiliano/core/guardrails.py` | `[feat]` Add optional `SafetyGuardrail` stage delegating untrusted PDF/web/Cowork content to `Nemotron SafetyGuard` (NIM or local endpoint) when enabled | Opt-in; regex guardrails remain always-on baseline |

### Phase C — Connect Specialist Model Stacks to **Emiliano Pets** (`JEF-C287058C`) (2 days)
- Extend `PET.md` `recommended_models` to declare role-specific preferences (`agent_exec`, `embed`, `rerank`, `parse_ocr`, `vision_gui`, `reasoning_specialist`) — already reflected in `docs/analysis/2026-12-08-pets-sota-analysis-and-plan.md`.
- In `PetsGalleryView` / `PetInspectorDrawer`, display each Pet's **Full Model Stack** with live hardware badges (`Fits GPU`, `MoE Fast`, `NIM API Ready`, `1-Click Pull`).
- Add unit tests in `packages/engine/tests/test_specialist_models.py` mocking Ollama `/api/embed`, NIM `/embeddings` + `/rerank`, and VRAM fit rating across 6GB / 12GB / 24GB hardware profiles.

---

## 6. Verification Checklist (When Implementing)
1. `python scripts/verify.py` (ruff, pytest including `test_specialist_models.py` & `test_hardware.py`, desktop `tsc`, secret scan).
2. Confirm no real NVIDIA/API keys or `.env` values exist in configs or tests (use mocked HTTP responses only).
3. Smoke-test `GET /api/models/recommendations` across mocked VRAM sizes (`6GB`, `12GB`, `24GB`) to verify `nemotron-3.5-lightning` is recommended on 24GB+ GPUs and gracefully hidden/marked `slow` on smaller GPUs.

---

## References
- **NVIDIA Nemotron 3.5 Lightning (30B-A3B):** Hybrid Mamba-2 + Transformer MoE, OpenMDW-1.1, Ollama (`nemotron-3.5-lightning`), Hugging Face (`nvidia/`)
- **NVIDIA Nemotron 3.5 Retriever Suite:** `Nemotron-3.5-Embed` (1B/8B, RTEB & ViDoRe v3/v3.1), `Nemotron-3.5-Rerank` (8B, 14% agent token savings), `Nemotron-3.5-Parse` (631M), `Nemotron SafetyGuard`
- **Ollama Open Specialist Ecosystem (2026):** `qwen3-coder:30b`, `devstral:24b`, `qwen3-embedding` (`0.6b`/`4b`/`8b`), `bge-m3`, `snowflake-arctic-embed2`, `nomic-embed-text`, `glm-ocr`, `gemma4:12b`, `UI-TARS`
- **Related Emiliano Analysis:** `docs/analysis/2026-12-08-pets-sota-analysis-and-plan.md`, `docs/analysis/2026-11-04-sota-gap-analysis.md`, `docs/cybersecurity-analysis-and-plan.md`
