"""
Configuration manager for Emiliano.
Loads settings from emiliano.yaml, environment variables, or sensible defaults.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional
import yaml
from pydantic import BaseModel, Field, model_validator


class SummarizationConfig(BaseModel):
    """Configuration for conversation summarization (Phase 1)."""
    enabled: bool = True  # Enable LLM-based summarization (vs simple truncation)
    strategy: str = "recursive"  # "recursive" | "simple"
    threshold_tokens: int = 8000  # Summarize when history exceeds this
    max_summary_tokens: int = 500  # Maximum tokens in generated summary


class PersistentContextConfig(BaseModel):
    """Configuration for persistent context files (Phase 1)."""
    enabled: bool = True  # Load persistent context files
    filenames: List[str] = Field(
        default_factory=lambda: ["EMILIANO.md", "CLAUDE.md", ".emiliano/context.md"]
    )  # Filenames to check for persistent context


class MetricsConfig(BaseModel):
    """Configuration for context metrics and logging (Phase 1)."""
    enabled: bool = True  # Collect context usage metrics
    log_truncation: bool = True  # Log when truncation occurs
    log_summarization: bool = True  # Log when summarization occurs


class ContextConfig(BaseModel):
    """Configuration for conversation context window management."""
    enabled: bool = True  # Enable automatic context management
    max_tokens: Optional[int] = None  # Override model's default limit (None = use model default)
    truncation_strategy: str = "sliding_window"  # "sliding_window" | "drop_middle"
    safety_margin: float = 0.85  # Use 85% of context window (0.0-1.0)
    reserve_tokens: int = 2000  # Tokens reserved for model response

    # Phase 1 features
    summarization: SummarizationConfig = Field(default_factory=SummarizationConfig)
    persistent: PersistentContextConfig = Field(default_factory=PersistentContextConfig)
    metrics: MetricsConfig = Field(default_factory=MetricsConfig)


class ModelRolesConfig(BaseModel):
    """Optional task-role specialist model assignments (JEF-6AF80E6A)."""
    agent_exec: Optional[str] = None      # e.g. "ollama/nemotron-3.5-lightning" | "ollama/qwen3:8b"
    coding: Optional[str] = None          # e.g. "ollama/qwen3-coder:30b" | "ollama/devstral:24b"
    embed: Optional[str] = None           # e.g. "ollama/qwen3-embedding:4b" | "nim/nvidia/nemotron-3.5-embed-8b"
    rerank: Optional[str] = None          # e.g. "nim/nvidia/nemotron-3.5-rerank-8b"
    parse_ocr: Optional[str] = None       # e.g. "nim/nvidia/nemotron-3.5-parse" | "ollama/glm-ocr"
    vision_gui: Optional[str] = None      # e.g. "ollama/gemma4:12b" | "ollama/ui-tars"
    guardrail: Optional[str] = None       # e.g. "nim/nvidia/nemotron-safetyguard"


class ModelConfig(BaseModel):
    default_provider: str = "ollama"  # "ollama" | "anthropic" | "openai" | "deepseek" | "gemini"
    ollama_base_url: str = "http://localhost:11434"
    local_model: str = "qwen2.5-coder:32b"
    remote_model: str = "claude-opus-5-5"
    auto_start_ollama: bool = False
    ollama_timeout: float = 120.0
    # Context window (tokens) requested from Ollama on every call, and the budget context management
    # fits the conversation into. Without it Ollama uses its small server default and silently drops
    # the start of longer prompts. Larger values use more memory (KV cache); raise it if you have VRAM.
    ollama_num_ctx: int = 8192
    # Per-model context window overrides (e.g. hybrid Mamba-2 MoE models like nemotron-3.5-lightning
    # run 32K comfortably on 24GB GPUs without dense Transformer KV-cache blowup).
    model_num_ctx: Dict[str, int] = Field(default_factory=dict)
    # Optional NVIDIA NIM / OpenAI-compatible specialist microservice base URL.
    nvidia_nim_base_url: str = "https://integrate.api.nvidia.com/v1"
    nvidia_nim_api_key: Optional[str] = None
    roles: ModelRolesConfig = Field(default_factory=ModelRolesConfig)
    # Load the local model when the engine or chat starts, so the first reply does not wait ~15 s for it.
    # It then holds memory (VRAM) even if you never chat locally; set false to load on first use instead.
    preload_local_model: bool = True
    # Auto-unload local models from memory after this many seconds of inactivity.
    # Set to -1 to keep in memory indefinitely, or 0 to unload immediately after each prompt.
    idle_unload_timeout_seconds: Optional[int] = 300
    # Automatically offload/unload loaded local models from VRAM when routing a task to an external agent harness (Claude Code/Codex)
    offload_on_harness_delegation: bool = True
    # Maximum VRAM threshold (0.0 - 1.0) before triggering LRU eviction of loaded models (default: 85%)
    vram_high_watermark: float = 0.85
    # Automatically evict least-recently-used (LRU) local models when loading a new model if VRAM is tight
    auto_evict_lru: bool = True
    fallback_chain: List[str] = Field(
        default_factory=lambda: [
            "ollama/qwen2.5-coder:32b",
            "deepseek/deepseek-chat",
            "anthropic/claude-opus-5-5",
        ]
    )
    anthropic_api_key: Optional[str] = None
    openai_api_key: Optional[str] = None
    deepseek_api_key: Optional[str] = None
    gemini_api_key: Optional[str] = None


class HarnessPathsConfig(BaseModel):
    claude_code_cmd: str = "claude"
    claude_code_acp_cmd: Optional[str] = "claude-agent-acp"  # ACP adapter; None or missing binary = plain CLI mode
    antigravity_cmd: str = "agy"
    opencode_cmd: str = "opencode"
    opencode_acp_cmd: Optional[str] = None  # set to "opencode acp" to run OpenCode over ACP
    codex_cmd: str = "codex"
    codex_acp_cmd: Optional[str] = "codex-acp"
    # Non-ACP runs pass --dangerously-* flags so the CLI never waits for an approval nobody can give.
    # Set false to keep each CLI's own approval/sandbox defaults instead. Default: False (secure).
    unattended_fallback: bool = False


class McpServerConfig(BaseModel):
    """
    An MCP server: either a local one started over stdio (command "npx", args ["-y", "..."]) or a remote one
    reached over HTTP (url "https://api-takient.onrender.com/mcp", headers {"Authorization": "Bearer ${PLAATOOS_TOKEN}"}).
    ${NAME} in a header value is read from the environment, so tokens stay out of the config file.
    """
    command: Optional[str] = None
    args: List[str] = Field(default_factory=list)
    env: Dict[str, str] = Field(default_factory=dict)  # added to the engine's environment
    url: Optional[str] = None
    headers: Dict[str, str] = Field(default_factory=dict)
    # "oauth" or "token": the bearer token comes from the credential store, saved by `emiliano connect <name>`
    auth: Optional[str] = None
    # Which of the server's tools models get: name patterns ("query_*"); empty keeps every tool
    tools: List[str] = Field(default_factory=list)
    exclude_tools: List[str] = Field(default_factory=list)
    # Tools the server marks destructive (destructiveHint) stay hidden unless this is true
    allow_destructive: bool = False
    enabled: bool = True
    timeout: float = 60.0  # seconds a tool call may take

    @model_validator(mode="after")
    def _one_transport(self) -> "McpServerConfig":
        if bool(self.command) == bool(self.url):
            raise ValueError("an MCP server needs either 'command' (local) or 'url' (remote), not both")
        return self


class CoworkConfig(BaseModel):
    # Screenshots for vision models in Cowork: "local" = only local (Ollama) vision models get them, so the screen
    # never leaves this machine; "always" = cloud vision models too; "never" = UI Automation text only
    vision: str = "local"


class BrainitoConfig(BaseModel):
    """Brainito (sibling app: local model control panel and gateway in front of Ollama). When it is running,
    local-model replies and model loading/unloading/downloading go through it, so its history and live view
    see every run."""
    enabled: bool = True
    # None: http://127.0.0.1:<port from Brainito's settings.json, default 11436>
    url: Optional[str] = None
    # None: Brainito's data folder (%APPDATA%\com.plaatoos.brainito on Windows), which holds api_token
    data_dir: Optional[str] = None
    # When Brainito is not running, talk to Ollama directly (with a warning) instead of failing
    fallback_to_ollama: bool = True


class ServerConfig(BaseModel):
    host: str = "127.0.0.1"
    port: int = 8765
    mutex_port: int = 51838


class EmilianoConfig(BaseModel):
    execution_policy: str = "auto"  # "auto" | "harness" | "local" | "api"
    preferred_harness: Optional[str] = None
    # "auto" tries the local Ollama model first, coding tasks included; agent harnesses and APIs are the
    # fallback. False restores harness-first routing for tasks that need the workspace.
    local_first: bool = True
    models: ModelConfig = Field(default_factory=ModelConfig)
    brainito: BrainitoConfig = Field(default_factory=BrainitoConfig)
    harnesses: HarnessPathsConfig = Field(default_factory=HarnessPathsConfig)
    server: ServerConfig = Field(default_factory=ServerConfig)
    context: ContextConfig = Field(default_factory=ContextConfig)
    # MCP servers whose tools local and API models can use (and ACP harnesses receive); name -> server
    mcp_servers: Dict[str, McpServerConfig] = Field(default_factory=dict)
    cowork: CoworkConfig = Field(default_factory=CoworkConfig)
    # Record one local trace per task (route, timings, tokens) in ~/.emiliano/traces.db; never uploaded
    traces: bool = True


def get_default_config_path() -> Path:
    # Look in working directory, or ~/.emiliano/config.yaml
    local_path = Path("emiliano.yaml")
    if local_path.exists():
        return local_path
    user_home_path = Path.home() / ".emiliano" / "config.yaml"
    return user_home_path


def load_config(custom_path: Optional[str] = None) -> EmilianoConfig:
    config_file = Path(custom_path) if custom_path else get_default_config_path()
    if config_file.exists():
        try:
            with open(config_file, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f) or {}
                return EmilianoConfig(**data)
        except Exception as e:
            print(f"[Warning] Failed to load config from {config_file}: {e}. Using defaults.")
    return EmilianoConfig()


def save_default_config(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    cfg = EmilianoConfig()
    with open(path, "w", encoding="utf-8") as f:
        yaml.dump(cfg.model_dump(), f, default_flow_style=False)
