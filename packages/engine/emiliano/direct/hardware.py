"""
Rates local models against this machine's hardware, so the dock can say which ones run well.

A model runs fast when it fits in GPU memory (VRAM). If it does not, Ollama keeps part of it in system RAM and
runs that part on the CPU: it still works, but replies come several times slower. Past what RAM can hold it does
not run at all. The rating is an estimate from the model's file size, not a benchmark.
"""

from __future__ import annotations

import ctypes
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from functools import lru_cache
from typing import Dict, List, Optional

FIT_GPU = "fits_gpu"   # fully in VRAM: fast
FIT_SLOW = "slow"      # split between VRAM and RAM (or CPU only): works, but slowly
FIT_TOO_BIG = "too_big"

MB = 1024 * 1024
GB = 1024 * MB

# Loading needs more than the file: the context window's KV cache and runtime buffers
_OVERHEAD_FACTOR = 1.15
_OVERHEAD_BYTES = 512 * MB
# Share of RAM a spilled model may use; the OS and other apps need the rest
_RAM_SHARE = 0.5

# Tool-capable models from the Ollama library worth suggesting, smallest first. Sizes are the default
# (4-bit) download, approximate.
SUGGESTED_MODELS = [
    ("qwen3:1.7b", 1.4, "Tiny and quick; fine for simple file lookups"),
    ("qwen2.5-coder:3b", 1.9, "Small coding model"),
    ("qwen3:4b", 2.5, "Best small all-rounder for tool use"),
    ("nemotron-3-nano", 3.5, "Compact hybrid Mamba-2 edge agent with long context"),
    ("qwen2.5-coder:7b", 4.7, "Stronger at code"),
    ("llama3.1:8b", 4.9, "Solid general model with tool support"),
    ("qwen3:8b", 5.2, "Noticeably better at using tools"),
    ("qwen2.5-coder:14b", 9.0, "Strong coder; needs a big GPU"),
    ("devstral:24b", 14.5, "SWE-bench agent specialist; fits 20-24GB VRAM"),
    ("nemotron-3.5-lightning", 19.5, "30B/3B-active Mamba-2 MoE: 4x faster agent loops on 24GB GPUs"),
    ("qwen3-coder:30b", 19.0, "30B/3.3B-active MoE coding model with 256K context"),
]

# Role-tagged specialist catalog (chat/agent execution, coding, embeddings, rerank, OCR/parse, vision/GUI).
# Used by Pets (JEF-C287058C) and /api/models/recommendations (JEF-6AF80E6A) to pick hardware-matched stacks.
SPECIALIST_CATALOG: List[Dict] = [
    {"name": "nemotron-3.5-lightning", "sizeGb": 19.5, "role": "agent_exec", "runtime": "ollama",
     "isMoe": True, "activeParamsB": 3.0, "totalParamsB": 30.0, "recommendedNumCtx": 32768,
     "note": "30B/3B-active Hybrid Mamba-2 MoE; 4x agent loop speed, 1M native ctx, XML tool calls"},
    {"name": "nemotron-3-nano", "sizeGb": 3.5, "role": "agent_exec", "runtime": "ollama",
     "isMoe": False, "activeParamsB": 4.0, "totalParamsB": 4.0, "recommendedNumCtx": 16384,
     "note": "Compact hybrid Mamba-2 edge agent for laptops and low-VRAM GPUs"},
    {"name": "qwen3:8b", "sizeGb": 5.2, "role": "agent_exec", "runtime": "ollama",
     "isMoe": False, "activeParamsB": 8.0, "totalParamsB": 8.0, "recommendedNumCtx": 16384,
     "note": "Balanced mid-VRAM tool calling & synthesis"},
    {"name": "qwen3:4b", "sizeGb": 2.5, "role": "agent_exec", "runtime": "ollama",
     "isMoe": False, "activeParamsB": 4.0, "totalParamsB": 4.0, "recommendedNumCtx": 8192,
     "note": "Best low-VRAM tool-calling fallback"},
    {"name": "qwen3-coder:30b", "sizeGb": 19.0, "role": "coding", "runtime": "ollama",
     "isMoe": True, "activeParamsB": 3.3, "totalParamsB": 30.0, "recommendedNumCtx": 32768,
     "note": "30B/3.3B-active MoE coding model with 256K context"},
    {"name": "devstral:24b", "sizeGb": 14.5, "role": "coding", "runtime": "ollama",
     "isMoe": False, "activeParamsB": 24.0, "totalParamsB": 24.0, "recommendedNumCtx": 32768,
     "note": "Mistral + All Hands SWE agent specialist (46.8% SWE-bench Verified)"},
    {"name": "qwen2.5-coder:14b", "sizeGb": 9.0, "role": "coding", "runtime": "ollama",
     "isMoe": False, "activeParamsB": 14.0, "totalParamsB": 14.0, "recommendedNumCtx": 16384,
     "note": "Pro 12GB VRAM coding model"},
    {"name": "qwen2.5-coder:7b", "sizeGb": 4.7, "role": "coding", "runtime": "ollama",
     "isMoe": False, "activeParamsB": 7.0, "totalParamsB": 7.0, "recommendedNumCtx": 8192,
     "note": "Reliable 6-8GB VRAM coding model"},
    {"name": "qwen3-embedding:8b", "sizeGb": 4.7, "role": "embed", "runtime": "ollama",
     "isMoe": False, "activeParamsB": 8.0, "totalParamsB": 8.0, "recommendedNumCtx": 32768,
     "note": "Top-tier local multilingual & code embeddings (32K ctx, MTEB ~70.6)"},
    {"name": "qwen3-embedding:4b", "sizeGb": 2.5, "role": "embed", "runtime": "ollama",
     "isMoe": False, "activeParamsB": 4.0, "totalParamsB": 4.0, "recommendedNumCtx": 32768,
     "note": "Strong 32K multilingual embeddings for 8-12GB GPUs"},
    {"name": "qwen3-embedding:0.6b", "sizeGb": 0.6, "role": "embed", "runtime": "ollama",
     "isMoe": False, "activeParamsB": 0.6, "totalParamsB": 0.6, "recommendedNumCtx": 32768,
     "note": "Ultra-lightweight co-resident embedder (pairs with 24GB MoE models without VRAM swap)"},
    {"name": "bge-m3", "sizeGb": 1.2, "role": "embed", "runtime": "ollama",
     "isMoe": False, "activeParamsB": 0.57, "totalParamsB": 0.57, "recommendedNumCtx": 8192,
     "note": "Hybrid dense+sparse+ColBERT retrieval across 100+ languages"},
    {"name": "nomic-embed-text", "sizeGb": 0.28, "role": "embed", "runtime": "ollama",
     "isMoe": False, "activeParamsB": 0.14, "totalParamsB": 0.14, "recommendedNumCtx": 8192,
     "note": "274MB CPU-friendly baseline embedder"},
    {"name": "nvidia/nemotron-3.5-embed-8b", "sizeGb": 16.0, "role": "embed", "runtime": "nim",
     "isMoe": False, "activeParamsB": 8.0, "totalParamsB": 8.0, "recommendedNumCtx": 32768,
     "note": "Multimodal text + PDF page image embeddings (#1 RTEB & ViDoRe v3) via NVIDIA NIM"},
    {"name": "nvidia/nemotron-3.5-rerank-8b", "sizeGb": 16.0, "role": "rerank", "runtime": "nim",
     "isMoe": False, "activeParamsB": 8.0, "totalParamsB": 8.0, "recommendedNumCtx": 32768,
     "note": "Cross-encoder reranker (~14% downstream agent token savings) via NVIDIA NIM"},
    {"name": "nvidia/nemotron-3.5-parse", "sizeGb": 2.5, "role": "parse_ocr", "runtime": "nim",
     "isMoe": False, "activeParamsB": 0.63, "totalParamsB": 0.63, "recommendedNumCtx": 16384,
     "note": "631M layout-preserving PDF/table/LaTeX parser (~2-4GB VRAM or NIM)"},
    {"name": "glm-ocr", "sizeGb": 2.2, "role": "parse_ocr", "runtime": "ollama",
     "isMoe": False, "activeParamsB": 2.0, "totalParamsB": 2.0, "recommendedNumCtx": 8192,
     "note": "Zero-Docker Ollama OCR & dense PDF-to-Markdown parser"},
    {"name": "gemma4:12b", "sizeGb": 7.5, "role": "vision_gui", "runtime": "ollama",
     "isMoe": False, "activeParamsB": 12.0, "totalParamsB": 12.0, "recommendedNumCtx": 16384,
     "note": "Native multimodal vision model for UI-to-code, charts & screenshots"},
    {"name": "ui-tars", "sizeGb": 4.9, "role": "vision_gui", "runtime": "ollama",
     "isMoe": False, "activeParamsB": 7.0, "totalParamsB": 7.0, "recommendedNumCtx": 8192,
     "note": "Specialized desktop GUI coordinate & action grounding model for Cowork"},
    {"name": "nvidia/nemotron-safetyguard", "sizeGb": 4.0, "role": "guardrail", "runtime": "nim",
     "isMoe": False, "activeParamsB": 4.0, "totalParamsB": 4.0, "recommendedNumCtx": 8192,
     "note": "Multilingual jailbreak & indirect prompt-injection safety classifier via NIM"},
]


@dataclass
class Hardware:
    gpu_name: Optional[str]
    vram_bytes: int
    ram_bytes: int
    vram_used_bytes: int = 0
    vram_free_bytes: int = 0


def get_gpu_memory_usage() -> tuple[int, int]:
    """Returns (vram_used_bytes, vram_free_bytes) from nvidia-smi if available, else (0, 0)."""
    exe = shutil.which("nvidia-smi")
    if not exe:
        return 0, 0
    try:
        out = subprocess.run(
            [exe, "--query-gpu=memory.used,memory.free", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=3,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        ).stdout
        lines = out.strip().splitlines()
        if lines:
            parts = [p.strip() for p in lines[0].split(",")]
            if len(parts) >= 2:
                used_mb = int(float(parts[0]))
                free_mb = int(float(parts[1]))
                return used_mb * MB, free_mb * MB
    except Exception:
        pass
    return 0, 0


def _nvidia_gpu() -> tuple[Optional[str], int]:
    exe = shutil.which("nvidia-smi")
    if not exe:
        return None, 0
    try:
        out = subprocess.run(
            [exe, "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=5,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return None, 0
    # Several GPUs: Ollama uses the biggest first
    best_name, best_mb = None, 0
    for line in out.strip().splitlines():
        name, _, mem = line.rpartition(",")
        try:
            mb = int(float(mem.strip()))
        except ValueError:
            continue
        if mb > best_mb:
            best_name, best_mb = name.strip(), mb
    return best_name, best_mb * MB


def _total_ram() -> int:
    if sys.platform == "win32":
        class MemoryStatus(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
        status = MemoryStatus()
        status.dwLength = ctypes.sizeof(MemoryStatus)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            return int(status.ullTotalPhys)
        return 0
    try:
        return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
    except (ValueError, OSError, AttributeError):
        return 0


@lru_cache(maxsize=1)
def detect_hardware() -> Hardware:
    """GPU and RAM of this machine; cached, since neither changes while the engine runs."""
    gpu_name, vram = _nvidia_gpu()
    return Hardware(gpu_name=gpu_name, vram_bytes=vram, ram_bytes=_total_ram())


def rate_fit(size_bytes: int, hw: Hardware) -> str:
    """fits_gpu, slow or too_big for a model whose file is size_bytes."""
    needed = size_bytes * _OVERHEAD_FACTOR + _OVERHEAD_BYTES
    if hw.vram_bytes and needed <= hw.vram_bytes:
        return FIT_GPU
    if needed <= hw.vram_bytes + hw.ram_bytes * _RAM_SHARE:
        return FIT_SLOW
    return FIT_TOO_BIG


def rate_installed(models: List[Dict], hw: Hardware) -> List[Dict]:
    """
    Adds fit and recommended to installed models ({name, sizeBytes, tools}). The recommended model is the biggest
    tool-capable one that fits the GPU, or failing that the smallest tool-capable one that runs at all.
    """
    rated = [{**m, "fit": rate_fit(m["sizeBytes"], hw), "recommended": False} for m in models]
    with_tools = [m for m in rated if m.get("tools")]
    fast = [m for m in with_tools if m["fit"] == FIT_GPU]
    slow = [m for m in with_tools if m["fit"] == FIT_SLOW]
    pick = (max(fast, key=lambda m: m["sizeBytes"]) if fast
            else min(slow, key=lambda m: m["sizeBytes"]) if slow else None)
    if pick:
        pick["recommended"] = True
    return rated


_CATALOG_BY_NAME: Dict[str, Dict] = {entry["name"]: entry for entry in SPECIALIST_CATALOG}


def suggest_downloads(installed: List[str], hw: Hardware) -> List[Dict]:
    """Suggested models not installed yet that run on this machine, fast ones first."""
    have = {name.split(":latest")[0] for name in installed}
    out = []
    for name, size_gb, note in SUGGESTED_MODELS:
        if name in have:
            continue
        fit = rate_fit(int(size_gb * GB), hw)
        if fit != FIT_TOO_BIG:
            meta = _CATALOG_BY_NAME.get(name, {})
            entry = {
                "name": name,
                "sizeGb": size_gb,
                "fit": fit,
                "note": note,
                "pull": f"ollama pull {name}",
                "role": meta.get("role", "agent_exec"),
                "isMoe": bool(meta.get("isMoe", False)),
            }
            if meta.get("activeParamsB") is not None:
                entry["activeParamsB"] = meta["activeParamsB"]
            if entry["isMoe"] and hw.vram_bytes and size_gb * GB >= hw.vram_bytes * 0.75:
                entry["coResidencyNote"] = (
                    "Occupies most of GPU VRAM; pair with lightweight auxiliaries "
                    "(qwen3-embedding:0.6b, bge-m3) or NVIDIA NIM to avoid LRU swaps."
                )
            out.append(entry)
    out.sort(key=lambda s: (s["fit"] != FIT_GPU, -s["sizeGb"] if s["fit"] == FIT_GPU else s["sizeGb"]))
    return out


def recommend_for_role(role: str, hw: Hardware, installed: Optional[List[str]] = None,
                       include_nim: bool = True) -> List[Dict]:
    """
    Returns specialist models for a given task role ('agent_exec' | 'coding' | 'embed' |
    'rerank' | 'parse_ocr' | 'vision_gui' | 'guardrail'), rated against this machine's hardware.
    """
    have = {name.split(":latest")[0].lower() for name in (installed or [])}
    ranked: List[Dict] = []
    for item in SPECIALIST_CATALOG:
        if item["role"] != role:
            continue
        if item["runtime"] == "nim" and not include_nim:
            continue
        fit = "cloud_nim" if item["runtime"] == "nim" else rate_fit(int(item["sizeGb"] * GB), hw)
        if fit == FIT_TOO_BIG:
            continue
        is_installed = item["name"].lower() in have
        ranked.append({
            **item,
            "fit": fit,
            "installed": is_installed,
            "pull": f"ollama pull {item['name']}" if item["runtime"] == "ollama" else None,
        })
    order = {FIT_GPU: 0, "cloud_nim": 1, FIT_SLOW: 2}
    ranked.sort(key=lambda r: (not r["installed"], order.get(r["fit"], 3), -r["sizeGb"] if r["fit"] == FIT_GPU else r["sizeGb"]))
    return ranked


def hardware_dict(hw: Hardware, used_bytes: int = 0, free_bytes: int = 0) -> Dict:
    return {
        "gpuName": hw.gpu_name,
        "vramBytes": hw.vram_bytes,
        "ramBytes": hw.ram_bytes,
        "vramUsedBytes": used_bytes or hw.vram_used_bytes,
        "vramFreeBytes": free_bytes or hw.vram_free_bytes,
    }


def find_loaded_info(model_name: str, loaded: Dict[str, Dict], mgr=None) -> Optional[Dict]:
    """Matches a model name to an entry in loaded (/api/ps), handling tags, aliases, and normalization."""
    if not loaded:
        return None
    if model_name in loaded:
        return loaded[model_name]

    clean_target = model_name.lower().removeprefix("ollama/")
    target_base = clean_target.split(":")[0]

    for k, v in loaded.items():
        k_clean = k.lower().removeprefix("ollama/")
        k_base = k_clean.split(":")[0]
        if k_clean == clean_target:
            return v
        if k_base == target_base:
            if clean_target.endswith(":latest") or k_clean.endswith(":latest") or ":" not in clean_target or ":" not in k_clean:
                return v

    if mgr and hasattr(mgr, "match_installed"):
        matched = mgr.match_installed(list(loaded.keys()), model_name)
        if matched and matched in loaded:
            return loaded[matched]

    return None


async def local_model_report(mgr) -> Dict:
    """
    Installed local models rated for this machine, for the dock and the terminal: {hardware, models: [{name,
    sizeBytes, tools, fit, recommended, loaded, vramBytes}], suggestions}. mgr is an OllamaManager.
    """
    import asyncio

    hw = await asyncio.to_thread(detect_hardware)
    (details, loaded), (used_vram, free_vram) = await asyncio.gather(
        asyncio.gather(mgr.list_model_details(), mgr.list_loaded()),
        asyncio.to_thread(get_gpu_memory_usage),
    )
    models = rate_installed(details, hw)
    for m in models:
        info = find_loaded_info(m["name"], loaded, mgr)
        m["loaded"] = info is not None
        m["vramBytes"] = info["vramBytes"] if info else 0

    if used_vram == 0:
        used_vram = sum(m.get("vramBytes", 0) for m in models if m.get("loaded"))
        if hw.vram_bytes > 0:
            free_vram = max(0, hw.vram_bytes - used_vram)

    return {
        "hardware": hardware_dict(hw, used_vram, free_vram),
        "models": models,
        "suggestions": suggest_downloads([m["name"] for m in details], hw),
    }


__all__ = ["FIT_GPU", "FIT_SLOW", "FIT_TOO_BIG", "Hardware", "SPECIALIST_CATALOG", "detect_hardware",
           "rate_fit", "rate_installed", "suggest_downloads", "recommend_for_role", "hardware_dict",
           "local_model_report"]
