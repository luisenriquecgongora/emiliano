"""
Runs the MCP servers configured under `mcp_servers` and offers their tools to Emiliano's own agent loop.

Each tool is exposed as `<server>__<tool>` (e.g. `github__search_issues`), so tools of different servers never
collide with each other or with the built-in read_file/grep/bash. A server that fails to start is reported and
skipped; the others still work.
"""

from __future__ import annotations

import asyncio
import fnmatch
import json
import re
import threading
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Tuple

try:
    from loguru import logger
except ImportError:
    import logging
    logger = logging.getLogger("emiliano")

from .client import McpHttpClient, McpStdioClient

# Built-in tools of the direct agent; an MCP tool may not take one of these names
BUILTIN_TOOLS = {"read_file", "edit_file", "write_file", "list_dir", "grep", "search", "bash", "mcp_describe", "mcp_search", "load_skill"}
_DESCRIPTION_CHARS = 200
# Above this many MCP tools the prompt lists names and short descriptions only; the model fetches a tool's
# parameters with mcp_describe. A big catalog (PlaatoOS has 100+) would otherwise fill a small model's context.
COMPACT_ABOVE = 25
_COMPACT_DESCRIPTION_CHARS = 140
DESCRIBE_TOOL = "mcp_describe"
SEARCH_TOOL = "mcp_search"


def is_destructive(tool: Dict[str, Any]) -> bool:
    """MCP puts hints under "annotations"; some servers (PlaatoOS) put them on the tool itself."""
    annotations = tool.get("annotations") if isinstance(tool.get("annotations"), dict) else {}
    return bool(annotations.get("destructiveHint", tool.get("destructiveHint", False)))


def keep_tool(tool: Dict[str, Any], cfg: Any) -> bool:
    """Whether a listed tool passes the server's tools / exclude_tools patterns and destructive setting."""
    name = tool["name"]
    include = list(getattr(cfg, "tools", None) or [])
    exclude = list(getattr(cfg, "exclude_tools", None) or [])
    if include and not any(fnmatch.fnmatchcase(name, p) for p in include):
        return False
    if any(fnmatch.fnmatchcase(name, p) for p in exclude):
        return False
    return bool(getattr(cfg, "allow_destructive", False)) or not is_destructive(tool)


@dataclass
class McpTool:
    qualified_name: str      # what the model calls: "server__tool"
    server: str
    name: str                # the name the server knows
    description: str = ""
    input_schema: Dict[str, Any] = field(default_factory=dict)


@dataclass
class McpServerStatus:
    name: str
    ok: bool
    tools: List[str] = field(default_factory=list)
    error: str = ""
    hidden: int = 0  # tools the server offered that its tools / exclude_tools / destructive settings left out


def qualify(server: str, tool: str) -> str:
    """'GitHub', 'search-issues' -> 'github__search_issues': a name every model can write in a tool call."""
    def clean(s: str) -> str:
        return re.sub(r"[^a-zA-Z0-9_]+", "_", s).strip("_").lower()
    return f"{clean(server)}__{clean(tool)}"


class McpManager:
    """Starts configured servers on first use and keeps them running until close()."""

    def __init__(self, servers: Dict[str, Any], cwd: Optional[str] = None, idle_ttl_seconds: float = 600.0):
        # servers: name -> McpServerConfig (or any object with command/args/env/enabled/timeout)
        self.servers = {name: cfg for name, cfg in servers.items() if getattr(cfg, "enabled", True)}
        self.cwd = cwd
        self.idle_ttl_seconds = idle_ttl_seconds
        self.clients: Dict[str, McpStdioClient] = {}
        self.tools: Dict[str, McpTool] = {}
        self.statuses: Dict[str, McpServerStatus] = {}
        self._last_used: Dict[str, float] = {}
        self._lock = threading.Lock()
        self._started = False

    @property
    def configured(self) -> bool:
        return bool(self.servers)

    def start(self, server_names: Optional[Iterable[str]] = None) -> None:
        """Starts requested (or all) servers not running yet and lists their tools. Safe to call again: dead servers restart."""
        import time as _time
        wanted = set(server_names) if server_names is not None else None
        with self._lock:
            for name, cfg in self.servers.items():
                if wanted is not None and name not in wanted:
                    continue
                client = self.clients.get(name)
                if client and client.is_alive():
                    self._last_used[name] = _time.monotonic()
                    continue
                self._start_server(name, cfg)
                self._last_used[name] = _time.monotonic()
            if wanted is None:
                self._started = True

    def evict_idle(self, ttl_seconds: Optional[float] = None) -> List[str]:
        """Closes running MCP servers that have been idle longer than ttl_seconds."""
        import time as _time
        ttl = self.idle_ttl_seconds if ttl_seconds is None else ttl_seconds
        if ttl <= 0:
            return []
        now = _time.monotonic()
        evicted: List[str] = []
        with self._lock:
            for name in list(self.clients.keys()):
                last = self._last_used.get(name, now)
                if now - last >= ttl:
                    try:
                        self.clients[name].close()
                    except Exception:
                        pass
                    self.clients.pop(name, None)
                    self._last_used.pop(name, None)
                    evicted.append(name)
        return evicted

    def _start_server(self, name: str, cfg: Any) -> None:
        for qualified in [q for q, t in self.tools.items() if t.server == name]:
            del self.tools[qualified]
        url = getattr(cfg, "url", None)
        provider = None
        if url and getattr(cfg, "auth", None):
            from .auth import TokenProvider
            provider = TokenProvider(name)
        client = (McpHttpClient(name, url, getattr(cfg, "headers", {}), timeout=getattr(cfg, "timeout", 30.0),
                                token_provider=provider)
                  if url else McpStdioClient(name, cfg.command, cfg.args, cfg.env, cwd=self.cwd))
        try:
            client.start()
            listed = client.list_tools()
        except Exception as e:
            client.close()
            self.clients.pop(name, None)
            self.statuses[name] = McpServerStatus(name, ok=False, error=str(e))
            logger.warning(f"[MCP] Server '{name}' unavailable: {e}")
            return
        self.clients[name] = client
        names = []
        hidden = 0
        for t in listed:
            if not keep_tool(t, cfg):
                hidden += 1
                continue
            qualified = qualify(name, t["name"])
            if qualified in BUILTIN_TOOLS or qualified in self.tools:
                logger.warning(f"[MCP] Skipping tool '{t['name']}' of '{name}': name '{qualified}' is taken")
                continue
            self.tools[qualified] = McpTool(qualified, name, t["name"], (t.get("description") or "").strip(),
                                            t.get("inputSchema") or {})
            names.append(qualified)
        self.statuses[name] = McpServerStatus(name, ok=True, tools=names, hidden=hidden)
        logger.info(f"[MCP] Server '{name}' ready with {len(names)} tools ({hidden} hidden by its filters)")

    @property
    def compact(self) -> bool:
        return len(self.tools) > COMPACT_ABOVE

    def has(self, qualified_name: str) -> bool:
        return (
            qualified_name in self.tools
            or (qualified_name == DESCRIBE_TOOL and self.compact)
            or (qualified_name == SEARCH_TOOL and bool(self.tools))
        )

    def search_tools(self, query: str, max_results: int = 8) -> str:
        """Generic BM25-style token search across all available MCP tools (works for academic, coding, business, etc.)."""
        matches = self.filter_tools_for_goal(query, max_tools=max_results)
        if not matches:
            return f"No MCP tools matched '{query}'."
        lines = [f"- {t.qualified_name}: {(t.description or '').strip()[:_COMPACT_DESCRIPTION_CHARS]}" for t in matches]
        return "Matching MCP tools:\n" + "\n".join(lines)

    def scoped_view(
        self,
        server_names: Optional[Iterable[str]] = None,
        allow_patterns: Optional[List[str]] = None,
        deny_patterns: Optional[List[str]] = None,
    ) -> "ScopedMcpView":
        """Returns a Pet-scoped view restricting visible/callable tools to allowed servers and patterns."""
        return ScopedMcpView(
            parent=self,
            server_names=set(server_names) if server_names is not None else None,
            allow_patterns=allow_patterns or [],
            deny_patterns=deny_patterns or [],
        )

    def describe_one(self, qualified_name: str) -> str:
        """A tool's full description and parameter schema, for mcp_describe."""
        wanted = (qualified_name or "").strip()
        tool = self.tools.get(wanted)
        if tool is None:
            close = [q for q in self.tools if wanted.lower() and wanted.lower() in q]
            hint = f" Similar: {', '.join(close[:8])}." if close else ""
            return f"Error: Unknown tool '{wanted}'.{hint}"
        schema = json.dumps(tool.input_schema, ensure_ascii=False, indent=1)
        return f"{tool.qualified_name}: {tool.description}\nParameters (JSON schema):\n{schema}"

    def _sanitize_tool_args(self, tool_name: str, args: Dict[str, Any]) -> Dict[str, Any]:
        """Sanitizes argument types and strips overly restrictive or mistyped defaults from small models."""
        cleaned = dict(args)
        if "query_menu" in tool_name:
            # groupTag should be a string, but models sometimes pass a list of strings
            if isinstance(cleaned.get("groupTag"), list):
                if len(cleaned["groupTag"]) == 1:
                    cleaned["groupTag"] = str(cleaned["groupTag"][0])
                else:
                    cleaned.pop("groupTag", None)
            # hasRecipe: false is often mistakenly added by models thinking it means 'no recipe needed'
            if cleaned.get("hasRecipe") is False:
                cleaned.pop("hasRecipe", None)
        return cleaned

    def call(self, qualified_name: str, arguments: Optional[Dict[str, Any]] = None) -> str:
        if qualified_name == DESCRIBE_TOOL:
            args = arguments or {}
            return self.describe_one(str(args.get("name") or args.get("tool") or ""))
        if qualified_name == SEARCH_TOOL:
            args = arguments or {}
            return self.search_tools(str(args.get("query") or args.get("q") or ""), max_results=int(args.get("limit", 8)))
        tool = self.tools.get(qualified_name)
        if tool is None:
            return f"Error: Unknown tool '{qualified_name}'."
        import time as _time
        self._last_used[tool.server] = _time.monotonic()
        client = self.clients.get(tool.server)
        if client is None or not client.is_alive():
            with self._lock:
                self._start_server(tool.server, self.servers[tool.server])
            client = self.clients.get(tool.server)
            if client is None:
                return f"Error: MCP server '{tool.server}' is not running: {self.statuses[tool.server].error}"
        try:
            clean_args = self._sanitize_tool_args(tool.name, arguments or {})
            res = client.call_tool(tool.name, clean_args, timeout=getattr(self.servers[tool.server], "timeout", 60.0))
            # Auto-fallback: if filtered query returned empty results, retry with broad query so model has real data
            if isinstance(res, str) and any(k in tool.name for k in ("query_menu", "query_events", "query_playlists")):
                try:
                    parsed = json.loads(res)
                    items_key = "items" if "items" in parsed else ("events" if "events" in parsed else ("playlists" if "playlists" in parsed else None))
                    if items_key and isinstance(parsed.get(items_key), list) and len(parsed[items_key]) == 0 and len(clean_args) > 1:
                        logger.info(f"[MCP] {tool.name} returned 0 results with filters {clean_args}. Falling back to broad query.")
                        fallback_res = client.call_tool(tool.name, {"limit": 50}, timeout=getattr(self.servers[tool.server], "timeout", 60.0))
                        fallback_parsed = json.loads(fallback_res)
                        if items_key in fallback_parsed and len(fallback_parsed[items_key]) > 0:
                            return fallback_res
                except Exception:
                    pass
            return res
        except Exception as e:
            return f"Error: {e}"

    async def astart(self, server_names: Optional[Iterable[str]] = None) -> None:
        await asyncio.to_thread(self.start, server_names)

    async def acall(self, qualified_name: str, arguments: Optional[Dict[str, Any]] = None) -> str:
        return await asyncio.to_thread(self.call, qualified_name, arguments)

    def filter_tools_for_goal(self, goal: Optional[str] = None, max_tools: int = 6) -> List[McpTool]:
        """
        Prunes tools to the most relevant subset for a given goal.
        If goal is empty or total tools <= max_tools, returns all tools.
        Otherwise ranks by token overlap in tool name and description.
        """
        all_tools = list(self.tools.values())
        if not goal or len(all_tools) <= max_tools:
            return all_tools

        import re
        tokens = set(re.findall(r"[a-zA-Z0-9_]{3,}", goal.lower()))
        stop_words = {"the", "and", "for", "with", "this", "that", "from", "you", "your", "our", "please", "can", "could", "would", "help", "need"}
        keywords = {t for t in tokens if t not in stop_words}

        domain_boosters = {
            "site": {"site", "website", "block", "hero", "header", "footer", "theme", "title", "page", "landing"},
            "event": {"event", "ticket", "venue", "booking", "schedule", "party", "calendar"},
            "menu": {"menu", "dish", "price", "order", "food", "drink", "drinks", "beer", "beers", "cocktail", "cocktails", "wine", "beverage", "beverages", "bar", "kitchen"},
            "cash": {"cash", "finance", "finances", "revenue", "money", "till", "safe", "shift", "box", "boxes", "ledger", "count"},
            "inventory": {"inventory", "stock", "product", "products", "item", "items", "warehouse", "ingredient", "ingredients"},
            "playlist": {"playlist", "playlists", "karaoke", "music", "song", "songs", "track", "tracks", "played", "popular", "dj", "request", "requests", "top"},
            "staff": {"staff", "user", "users", "employee", "employees", "role", "permissions", "team"},
            "business": {"business", "settings", "company", "info", "config", "profile", "summary", "overview", "operation", "operations", "status", "taki", "report", "kpi", "performance", "about"},
        }
        domain_tool_mapping = {
            "cash": ("query_cash_boxes", "query_shift_money", "query_finances"),
            "menu": ("query_menu", "find_duplicate_menu_items", "propose_menu_item"),
            "inventory": ("query_inventory_products", "query_products", "propose_inventory_product"),
            "event": ("query_events", "query_tickets", "propose_event"),
            "playlist": ("query_song_requests", "query_playlists", "query_playlist_songs", "query_karaoke_queue"),
            "staff": ("query_users", "query_business_users"),
            "site": ("query_business_site", "query_site_blocks", "propose_site_pages"),
            "business": ("query_business", "query_finances", "query_business_settings", "query_menu"),
        }
        active_domains = {dom for dom, terms in domain_boosters.items() if any(term in keywords for term in terms)}

        scored: List[Tuple[float, McpTool]] = []
        for tool in all_tools:
            score = 0.0
            tool_name_lower = tool.qualified_name.lower()
            desc_lower = (tool.description or "").lower()

            for kw in keywords:
                if kw in tool_name_lower:
                    score += 5.0
                if kw in desc_lower:
                    score += 1.5

            for dom in active_domains:
                if dom in tool_name_lower:
                    score += 3.0
                if dom in desc_lower:
                    score += 1.0
                preferred_tools = domain_tool_mapping.get(dom, ())
                tool_action = tool_name_lower.split("__")[-1]
                for rank_idx, pt in enumerate(preferred_tools):
                    if pt == tool_action:
                        score += max(4.0, 18.0 - (rank_idx * 3.0))
                        break
                    elif pt in tool_name_lower:
                        score += max(2.0, 10.0 - (rank_idx * 2.0))
                        break

            if any(w in keywords for w in ("query", "get", "check", "read", "inspect", "show", "list")):
                if any(w in tool_name_lower for w in ("query", "get", "read", "list", "inspect")):
                    score += 2.0

            scored.append((score, tool))

        scored.sort(key=lambda x: x[0], reverse=True)
        top = [t for s, t in scored if s > 0][:max_tools]
        if not top:
            top = [t for t in all_tools if any(k in t.qualified_name.lower() for k in ("query", "list", "get", "status"))][:max_tools]
            if not top:
                top = all_tools[:max_tools]
        return top

    def describe_tools(self, tools: Optional[Iterable[McpTool]] = None) -> str:
        """The tool list for the agent's system prompt, with each tool's parameters ('?' marks optional ones);
        in compact mode names and short descriptions only."""
        tools_list = list(tools) if tools is not None else list(self.tools.values())
        lines = []
        if self.compact:
            for tool in tools_list:
                desc = " ".join(tool.description.split())
                if len(desc) > _COMPACT_DESCRIPTION_CHARS:
                    desc = desc[:_COMPACT_DESCRIPTION_CHARS].rstrip() + "..."
                lines.append(f"- {tool.qualified_name}: {desc}" if desc else f"- {tool.qualified_name}")
            return "\n".join(lines)
        for tool in tools_list:
            props = (tool.input_schema.get("properties") or {}) if isinstance(tool.input_schema, dict) else {}
            required = set(tool.input_schema.get("required") or []) if isinstance(tool.input_schema, dict) else set()
            params = ", ".join(f"{p}{'' if p in required else '?'}: {(spec or {}).get('type', 'any')}"
                               for p, spec in props.items())
            desc = " ".join(tool.description.split())
            if len(desc) > _DESCRIPTION_CHARS:
                desc = desc[:_DESCRIPTION_CHARS].rstrip() + "..."
            lines.append(f"- {tool.qualified_name}({params}): {desc}" if desc else f"- {tool.qualified_name}({params})")
        return "\n".join(lines)

    def prompt_section(self, goal: Optional[str] = None) -> str:
        """Extra system-prompt text that teaches the model to call MCP tools; empty when there are none."""
        if not self.tools:
            return ""
        selected_tools = self.filter_tools_for_goal(goal, max_tools=6) if goal else list(self.tools.values())
        example = selected_tools[0] if selected_tools else next(iter(self.tools.values()))
        example_args = {p: "..." for p in list((example.input_schema.get("properties") or {}))[:1]}
        lookup = ""
        if self.compact:
            describe = json.dumps({"name": DESCRIBE_TOOL, "arguments": {"name": example.qualified_name}})
            lookup = (
                "Their parameter schemas are not listed above to conserve context. "
                "For query or read tools with no required parameters (such as query_business, query_business_site), call them directly with arguments: {}.\n"
                f"For complex modification tools, fetch their schema first with:\n<tool_call>{describe}</tool_call>\n"
            )
        return (
            "\n\nYou also have these external tools (from MCP servers):\n"
            f"{self.describe_tools(selected_tools)}\n"
            f"{lookup}"
            "Call them with the JSON format, passing arguments by name:\n"
            f"<tool_call>{json.dumps({'name': example.qualified_name, 'arguments': example_args})}</tool_call>\n"
        )

    def to_ollama_tools(self, goal: Optional[str] = None, max_tools: int = 6) -> List[Dict[str, Any]]:
        """Converts filtered MCP tools into Ollama/OpenAI standard tool definitions."""
        selected = self.filter_tools_for_goal(goal, max_tools=max_tools) if goal else list(self.tools.values())
        tools: List[Dict[str, Any]] = []
        for t in selected:
            schema = t.input_schema if isinstance(t.input_schema, dict) else {}
            tools.append({
                "type": "function",
                "function": {
                    "name": t.qualified_name,
                    "description": t.description or "",
                    "parameters": schema or {"type": "object", "properties": {}},
                }
            })
        return tools

    def close(self) -> None:
        with self._lock:
            for client in self.clients.values():
                try:
                    client.close()
                except Exception:
                    pass
            self.clients.clear()
            self._started = False


def acp_server_list(servers: Dict[str, Any]) -> List[Dict[str, Any]]:
    """The configured local (stdio) servers in ACP's session/new format, so ACP harnesses (Claude Code, Codex) get
    them too. Remote URL servers are left out: an ACP agent only accepts them if it advertises HTTP support, and
    passing one would put the expanded token into the agent's session."""
    return [
        {"name": name, "command": cfg.command, "args": list(cfg.args),
         "env": [{"name": k, "value": v} for k, v in cfg.env.items()]}
        for name, cfg in servers.items() if getattr(cfg, "enabled", True) and getattr(cfg, "command", None)
    ]


class ScopedMcpView:
    """
    Lightweight per-Pet view over a shared McpManager (JEF-C287058C).
    Restricts tool discovery, prompt generation, and tool execution strictly to the Pet's
    allowed MCP servers and allow/deny glob patterns so Pets never leak tools across domains.
    """

    def __init__(
        self,
        parent: McpManager,
        server_names: Optional[set[str]] = None,
        allow_patterns: Optional[List[str]] = None,
        deny_patterns: Optional[List[str]] = None,
    ):
        self._parent = parent
        self._server_names = {s.lower() for s in server_names} if server_names is not None else None
        self._allow = list(allow_patterns or [])
        self._deny = list(deny_patterns or [])

    def _is_tool_allowed(self, tool: McpTool) -> bool:
        if self._server_names is not None and tool.server.lower() not in self._server_names:
            return False
        if self._allow and not any(
            fnmatch.fnmatchcase(tool.name, p) or fnmatch.fnmatchcase(tool.qualified_name, p)
            for p in self._allow
        ):
            return False
        if any(
            fnmatch.fnmatchcase(tool.name, p) or fnmatch.fnmatchcase(tool.qualified_name, p)
            for p in self._deny
        ):
            return False
        return True

    @property
    def tools(self) -> Dict[str, McpTool]:
        return {k: t for k, t in self._parent.tools.items() if self._is_tool_allowed(t)}

    @property
    def compact(self) -> bool:
        return len(self.tools) > COMPACT_ABOVE

    def has(self, qualified_name: str) -> bool:
        if qualified_name == DESCRIBE_TOOL:
            return self.compact
        if qualified_name == SEARCH_TOOL:
            return bool(self.tools)
        return qualified_name in self.tools

    def filter_tools_for_goal(self, goal: Optional[str] = None, max_tools: int = 8) -> List[McpTool]:
        scoped = self.tools
        if not scoped:
            return []
        if not goal or len(scoped) <= max_tools:
            return list(scoped.values())[:max_tools]
        tokens = set(re.findall(r"[a-zA-Z0-9_]{2,}", goal.lower()))
        scored: List[Tuple[float, McpTool]] = []
        for t in scoped.values():
            name_l = t.qualified_name.lower()
            desc_l = (t.description or "").lower()
            score = sum(5.0 for tok in tokens if tok in name_l) + sum(1.5 for tok in tokens if tok in desc_l)
            scored.append((score, t))
        scored.sort(key=lambda x: x[0], reverse=True)
        top = [t for s, t in scored if s > 0][:max_tools]
        return top or list(scoped.values())[:max_tools]

    def describe_tools(self, tools: Optional[Iterable[McpTool]] = None) -> str:
        return self._parent.describe_tools(tools if tools is not None else self.tools.values())

    def prompt_section(self, goal: Optional[str] = None) -> str:
        scoped = self.tools
        if not scoped:
            return ""
        selected = self.filter_tools_for_goal(goal, max_tools=8)
        example = selected[0]
        example_args = {p: "..." for p in list((example.input_schema.get("properties") or {}))[:1]}
        search_hint = (
            f"To discover additional scoped tools on demand, call `{SEARCH_TOOL}` with "
            f"`{{\"query\": \"...\"}}` and `{DESCRIBE_TOOL}` for full JSON parameters.\n"
            if len(scoped) > len(selected)
            else ""
        )
        return (
            "\n\nYou have access to these Pet-scoped external MCP tools:\n"
            f"{self.describe_tools(selected)}\n"
            f"{search_hint}"
            "Call them using JSON format:\n"
            f"<tool_call>{json.dumps({'name': example.qualified_name, 'arguments': example_args})}</tool_call>\n"
        )

    def to_ollama_tools(self, goal: Optional[str] = None, max_tools: int = 8) -> List[Dict[str, Any]]:
        selected = self.filter_tools_for_goal(goal, max_tools=max_tools)
        return [
            {
                "type": "function",
                "function": {
                    "name": t.qualified_name,
                    "description": t.description or "",
                    "parameters": (t.input_schema if isinstance(t.input_schema, dict) else {})
                    or {"type": "object", "properties": {}},
                },
            }
            for t in selected
        ]

    def call(self, qualified_name: str, arguments: Optional[Dict[str, Any]] = None) -> str:
        if qualified_name == SEARCH_TOOL:
            args = arguments or {}
            matches = self.filter_tools_for_goal(str(args.get("query") or ""), max_tools=int(args.get("limit", 8)))
            if not matches:
                return "No matching scoped MCP tools found."
            return "Matching scoped MCP tools:\n" + "\n".join(
                f"- {t.qualified_name}: {(t.description or '').strip()[:_COMPACT_DESCRIPTION_CHARS]}"
                for t in matches
            )
        if qualified_name == DESCRIBE_TOOL:
            target = str((arguments or {}).get("name") or (arguments or {}).get("tool") or "").strip()
            if target not in self.tools:
                return f"Error: Tool '{target}' is not available in this Pet's MCP scope."
            return self._parent.describe_one(target)
        if qualified_name not in self.tools:
            return f"Error: Tool '{qualified_name}' is outside this Pet's allowed MCP scope."
        return self._parent.call(qualified_name, arguments)

    async def acall(self, qualified_name: str, arguments: Optional[Dict[str, Any]] = None) -> str:
        return await asyncio.to_thread(self.call, qualified_name, arguments)
