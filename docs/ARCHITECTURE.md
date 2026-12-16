# Architecture

The map of Emiliano: what its parts are, how a request becomes work done by a model or a coding agent, and
where to change what. Keep it current: a change that adds, removes or rewires a part updates the diagram in
the same pull request (`AGENTS.md`, section 11).

## Color palette

| Color | Meaning |
| :--- | :--- |
| 🟦 Blue | Our code: engine, desktop app, protocol |
| 🟪 Purple | Inputs: the user's request, configuration |
| 🟨 Yellow | Decisions and safety checks |
| 🟩 Green | Outputs and stored results |
| ⬜ Grey | External programs and services we do not own |
| 🟥 Red | Risky: API keys, control of the mouse and keyboard |

## The big picture

Emiliano is a desktop assistant that sends each request to the best place to run it: a local model, a cloud
model, or a coding agent (Claude Code, Codex, OpenCode, Antigravity). It can also see and operate other windows
("Cowork").

```mermaid
flowchart LR
    user["👤 User<br/>types a request"] --> desktop
    subgraph desktop["Desktop app · apps/desktop · Tauri + React"]
        direction TB
        ui["Chats, Left-Bar Pets, Dock, HUD<br/>src/renderer (Dock, PetsGalleryView)"]
    end
    desktop -.->|starts the engine as a sidecar process| engine
    desktop <-->|"WebSockets on 127.0.0.1:8765<br/>/api/chat & /api/pets: chats, pets, approvals<br/>/ws: tasks, typed by packages/protocol"| server
    subgraph engine["Engine · packages/engine · Python"]
        direction TB
        server["Server<br/>emiliano/server · FastAPI"]
        pets["PetManager & SkillManager<br/>core/pets.py · core/skills.py<br/>.agents/pets/PET.md"]
        disp["ExecutionDispatcher<br/>emiliano/core"]
        hist[("History<br/>SQLite: chats (pet_id), messages")]
        traces[("Traces<br/>SQLite: one record per task")]
        cowork["Cowork<br/>see and operate windows"]
        evals["Evals<br/>emiliano/evals"]
        server --> pets
        pets --> disp
        server --> chunker
        server --> hist
        server --> cowork
        disp --> traces
        evals --> disp
    end
    disp --> direct["Direct & Specialist models<br/>emiliano/direct (hardware, ollama, specialists)"]
    disp --> harn["Agent harnesses<br/>emiliano/harnesses"]
    direct -->|"when Brainito runs"| brainito["Brainito gateway<br/>127.0.0.1:11436 · history, model management"]
    brainito --> ollama["Ollama<br/>local models (Nemotron, Qwen3, Devstral)"]
    direct -.->|"Brainito not running: direct, with a warning"| ollama
    direct --> apis["Cloud & NVIDIA NIM APIs<br/>litellm · embed · rerank · safetyguard"]
    harn --> agents["Claude Code · Codex · OpenCode · Antigravity<br/>installed CLIs"]
    direct --> mcp["Scoped MCP host<br/>emiliano/mcp (ScopedMcpView, TTL, search)"]
    mcp --> mcpsrv["MCP servers<br/>config mcp_servers, stdio"]
    harn -.->|same servers via ACP session/new| mcpsrv
    cowork --> screen["🖱️ Other windows<br/>mouse, keyboard, screen"]
    cli["CLI<br/>python -m emiliano.cli"] --> chunker["Message chunker<br/>core/message_chunker.py"]
    chunker --> disp

    classDef input fill:#ede9fe,stroke:#7c3aed,color:#3b0764
    classDef ours fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef output fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef external fill:#f3f4f6,stroke:#6b7280,color:#374151
    classDef risk fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    class user input
    class ui,server,pets,disp,chunker,cowork,direct,harn,cli,evals,mcp ours
    class hist,traces output
    class ollama,brainito,apis,agents,mcpsrv external
    class screen risk
    style desktop fill:#eff6ff,stroke:#2563eb
    style engine fill:#eff6ff,stroke:#2563eb
```

**Local only.** The server accepts only `127.0.0.1` / `localhost` hosts (`TrustedHostMiddleware`) and only the
desktop app's origins (`emiliano/server/security.py`). API keys are managed by `CredentialManager`
(`emiliano/direct/credentials.py`) and never logged unredacted.

## How a request is routed

`ExecutionDispatcher` (`emiliano/core/dispatcher.py`) checks these in order and uses the first that applies:

```mermaid
flowchart TD
    req["Request + routing policy"] --> h{"1. A harness<br/>named explicitly?"}
    h -->|yes| useh["that agent harness"]
    h -->|no| p{"2. A provider<br/>named explicitly?"}
    p -->|yes| usep["that model provider"]
    p -->|no| pol{"Policy?"}
    pol -->|local| loc["3. local model only (Ollama)"]
    pol -->|harness| har["4. prefer agent harnesses"]
    pol -->|api| api["5. remote API providers"]
    pol -->|"auto (default)"| auto{"6. local_first?<br/>(default: yes)"}
    auto -->|yes| loc2["local model first,<br/>then harnesses, then APIs"]
    auto -->|"no, and the goal<br/>needs tools"| har
    useh & usep & loc & har & api & loc2 --> edits{"7. Asked to change files,<br/>but a model changed none?"}
    edits -->|yes| next
    edits -->|no| fb{"Failed?"}
    fb -->|"yes, and safe to retry"| next["try the next candidate"]
    fb -->|no| done["✅ answer streamed back to the app"]

    classDef input fill:#ede9fe,stroke:#7c3aed,color:#3b0764
    classDef gate fill:#fef9c3,stroke:#ca8a04,color:#713f12
    classDef ours fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef output fill:#dcfce7,stroke:#16a34a,color:#14532d
    class req input
    class h,p,pol,auto,edits,fb gate
    class useh,usep,loc,har,api,loc2,next ours
    class done output
```

**Step 6, local first.** With `local_first: true` (the default) "auto" always tries the local Ollama model first,
coding tasks included; ready agent harnesses come next, then remote APIs. Set `local_first: false` to send goals
that need the workspace straight to agent harnesses, as before.

**Step 7, no-change gate.** Small local models often *describe* an edit ("Changes made: ...") without calling
`edit_file`. When the goal asks for files to change (`asks_for_changes` in `core/routing.py`) and a local or API
model leaves the workspace unchanged (git snapshot before and after; outside git, the files its tools wrote), the
dispatcher raises `NoChangesError`, sends a `NO_CHANGES` notice, and tries the next route. If no route is left, the
task fails instead of reporting success. `scripts/harness-probe.py` runs one goal in a throwaway worktree and judges
it the same way, by the diff and an optional check command.

**Does the goal need tools?** `core/routing.py` decides with rules (instant, offline, English and
Spanish): the goal names a file or path; points at the user's own work ("this code", "mis cambios"); gives a
command about a specific thing of theirs ("install the dependencies", "ejecuta los tests"); asks why something of
theirs is broken ("why is the build failing?"); or asks whether "this"/"it" compiles or runs. How-to questions
stay direct. Measured with `emiliano eval routing` (goals the rules were written against: 46/46) and
`emiliano eval routing-unseen` (goals written afterwards and never used for tuning: 17/28; the old keyword
router: 13/28). Rules miss commands without a familiar noun ("Show me the diff", "Sube los cambios"); a
local-model fallback for undecided goals is the next step.

Only usable candidates count: a provider without credentials, or a harness whose CLI is not installed, is skipped.
A failure is not retried elsewhere when that could repeat work, for example after an agent already changed files.

**Local models.** Every Ollama call asks for a context window of `models.ollama_num_ctx` tokens (default 8192), and
context management fits the conversation into that same number. Without it Ollama uses its small server default and
silently drops the start of longer prompts. Token counting uses the `cl100k_base` encoding bundled with litellm,
located without importing litellm (an import takes ~15 s), so it works offline. In `emiliano chat` and desktop chat,
a single paste larger than half the effective window is split by `core/message_chunker.py` into labeled parts and sent
as consecutive turns, so the newest message never has to be shortened just to fit. Those ingestion turns use the local
model unless a harness, provider, model or execution policy was explicitly chosen, so a large paste is not sent to
external agent subscriptions just to be acknowledged.

**Local models go through Brainito.** Brainito (sibling project `brainito`) is the local model control panel: a
desktop app whose loopback gateway sits in front of the model runtime and records every run. When it is running,
Emiliano uses only Brainito's backend-neutral API (`direct/brainito.py`): replies stream from its OpenAI-compatible
`/v1/chat/completions`, installed models come from `/v1/models`, and models are loaded, unloaded, downloaded and
deleted through Brainito's own `/api/models/*` routes. Emiliano never depends on what runs behind Brainito (Ollama
today; llama.cpp's MIT-licensed `llama-server` or another runtime later), so the runtime can be swapped without
touching Emiliano, and Brainito's history and live view show every local run. Ollama-only lookups with no neutral
equivalent (models loaded in memory, a model's capabilities, embeddings) still ask Ollama directly and return
nothing if the runtime is something else. The gateway port comes from Brainito's `settings.json`, and the access key
from its `api_token` file, read when needed and sent only to `127.0.0.1`. When Brainito is not running, Emiliano
talks to Ollama directly and logs a warning once (`brainito.fallback_to_ollama: false` makes that an error instead;
`brainito.enabled: false` always goes direct).
Either way httpx is used; only remote providers go through litellm, whose import takes ~13 s. Local requests never import it.

**Cold start.** A cold first local reply used to wait for discovery (each agent CLI's `--version`, ~10 s), the
litellm import (~13 s) and Ollama loading the model (16–29 s, depending on the disk), one after another. Now:

- Local calls skip litellm (above).
- A request that cannot use an agent (a forced provider, or the `local`/`api` policy) skips the agent CLI checks.
- The model is loaded ahead of time: by the engine at startup (`warm_up()`), by `emiliano chat` while the user
  types, and by `emiliano run` while it routes. Ollama loads it in its own process, so this overlaps cleanly. The
  litellm import is never overlapped with other work in a process: in a thread it holds the GIL, and it slowed
  concurrent discovery from 9 s to 44 s.

| Where | First output, cold model (measured) |
| :--- | :--- |
| Engine server (desktop app), after its startup warm-up | ~40 s → 1.3 s |
| `emiliano chat`, after 25 s of typing | ~45 s → 2.2 s |
| `emiliano run` (whole command, fresh process) | ~45–60 s → 14–19 s (mostly the model load) |

The model preloaded is the one discovery selects (or `--model`), with the same `num_ctx`, so the real call does not
load it again. `models.preload_local_model: false` turns preloading off.

## Measuring: traces and evals

A **trace** is one record per task, written by the dispatcher to `~/.emiliano/traces.db` (`core/traces.py`): which
route answered, which ones failed before it, the outcome, time to first output, duration, token counts reported by
the provider (Ollama is asked to include them) and tokens per second, and how permission requests were answered.
It never leaves the machine; `traces: false` turns it off, and `emiliano traces` lists recent ones.

An **eval** is a fixed task with an automatic check (`emiliano/evals`, run with `emiliano eval`). Suites are YAML
files in `evals/suites/`. Each task runs in an empty temporary folder, so a project's `CLAUDE.md` never leaks in.

```mermaid
flowchart LR
    suite["Suite YAML<br/>routing · local-basics · coding"] --> kind{"Task kind?"}
    kind -->|route| router["Dispatcher router<br/>no model call"]
    kind -->|"answer / code"| tmp["Empty temp folder<br/>(code: task files written)"]
    tmp --> disp["ExecutionDispatcher<br/>on the chosen target"]
    disp --> trace[("Trace<br/>timings, tokens/s")]
    disp --> check{"Check<br/>reply matches? / check command exits 0?"}
    router --> check
    check --> report["JSON report<br/>~/.emiliano/evals"]
    trace --> report

    classDef input fill:#ede9fe,stroke:#7c3aed,color:#3b0764
    classDef gate fill:#fef9c3,stroke:#ca8a04,color:#713f12
    classDef ours fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef output fill:#dcfce7,stroke:#16a34a,color:#14532d
    class suite input
    class kind,check gate
    class router,tmp,disp ours
    class trace,report output
```

A target is `ollama`, `ollama:<model>`, `<provider>:<model>` or a harness name (`claude_code`, `codex`, ...). Code
tasks are skipped for direct models, which cannot edit files yet. Coding agents run with no approval UI here, so
their permission requests are approved automatically inside the temporary folder.

## How a coding agent runs

Claude Code and Codex run over the **Agent Client Protocol** (ACP) when their ACP adapter is installed
(`claude-agent-acp`, `codex-acp`); OpenCode does when `opencode_acp_cmd: "opencode acp"` is set. Emiliano starts
the agent's ACP command and talks to it in structured messages (JSON-RPC over stdin/stdout). When the agent asks
to use a tool, the request is relayed over the chat WebSocket (`/api/chat`) to the Dock, and **you approve or
reject it**. No answer within 120 s counts as a rejection. Agents without ACP run as a plain CLI process whose
text output is streamed (`BaseHarness.run_task`); they get the `--dangerously-*` flags unless
`unattended_fallback: false`. Why ACP: [ADR 0001](adr/0001-use-acp-for-harnesses.md).

```mermaid
sequenceDiagram
    autonumber
    participant App as Desktop app (Dock)
    participant Srv as Engine server
    participant H as Harness (acp.py)
    participant Agent as Coding agent CLI
    App->>Srv: request
    Srv->>H: run on this harness
    H->>Agent: start ACP session, send the task
    Agent-->>H: progress, text
    H-->>App: streamed output
    Agent->>H: permission request (e.g. edit a file)
    H->>App: permission_request
    App->>H: allow once / reject (your choice)
    H->>Agent: decision
    Agent-->>H: result
    H-->>App: done
```

**Stopping.** Stop in the Dock (or Esc anywhere while a task runs) cancels the task, and the dispatcher then
calls `harness.cancel()` so the agent process stops too, not only the chat. Cancelling the wait alone would leave
the agent running in its worker thread.

```mermaid
flowchart LR
    stop["⛔ Stop / Esc"] --> srv["Server cancels the task<br/>pending permission requests → rejected"]
    srv --> disp["Dispatcher: harness.cancel()"]
    disp --> isacp{"Over ACP?"}
    isacp -->|yes| ask["send session/cancel"]
    ask --> grace{"Stopped within 3 s?"}
    grace -->|yes| ended["✅ agent ended cleanly"]
    grace -->|no| kill["kill the process tree"]
    isacp -->|"no (plain CLI)"| kill
    kill --> ended2["✅ agent ended"]

    classDef input fill:#ede9fe,stroke:#7c3aed,color:#3b0764
    classDef gate fill:#fef9c3,stroke:#ca8a04,color:#713f12
    classDef ours fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef output fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef risk fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    class stop input
    class isacp,grace gate
    class srv,disp,ask ours
    class kill risk
    class ended,ended2 output
```

## Cowork: operating other windows

```mermaid
flowchart TD
    subgraph loop["Autonomous Cowork Loop (cowork/agent.py)"]
        observe["1. Observe (ScreenPerceiver)<br/>Number elements [1], [2], ..."] --> plan["2. Plan (Local / Direct Model)<br/>Select element tag and action"]
        plan --> hud["2b. Show the target on the HUD overlay<br/>HUD_HIGHLIGHT over /ws, then a short pause"]
        hud --> act{"3. Safety & Bounds Check"}
        act -->|"inside pinned window"| mode{"Ghost Mode Pattern<br/>Supported?"}
        act -->|"outside or Esc pressed"| stop["⛔ SafetyInterruptedError"]
        mode -->|"yes (Invoke / Value / Toggle)"| ghost["👻 Ghost Action (uia.py)<br/>Direct COM without cursor move"]
        mode -->|"no: fallback"| synth["🖱️ Synthetic Action<br/>Smooth move + click / type (pyautogui)"]
        ghost --> verify["4. Verify<br/>Re-observe UI & feedback to model"]
        synth --> verify
        verify --> observe
    end

    classDef ours fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef gate fill:#fef9c3,stroke:#ca8a04,color:#713f12
    classDef risk fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    classDef agent fill:#ede9fe,stroke:#7c3aed,color:#3b0764
    classDef output fill:#dcfce7,stroke:#16a34a,color:#14532d
    class observe,ghost,verify ours
    class hud output
    class act,mode gate
    class stop risk
    class plan,synth agent
```

**Reading the screen & Set-of-Marks grounding.** `ScreenPerceiver` reads a window's controls through Windows **UI Automation**
(`cowork/uia.py`, via `comtypes`): name, control type, automation ID and bounds, fetched in one call. It sees
inside browsers, Electron apps (VS Code), WPF and WinUI, which the older Win32 child-window method cannot (the
taskbar: 19 elements vs 4; VS Code: 199 vs 2). Actionable elements receive stable numeric tags (`[1] Button "Settings"`, `[2] TextInput "Search"`) with computed center coordinates.

**Ghost Actions vs. Synthetic Fallback.** When an action is taken on an element, `ActionSynthesizer` uses **Ghost Mode**:
it queries COM patterns (`IUIAutomationInvokePattern`, `IUIAutomationValuePattern`, `IUIAutomationTogglePattern`) directly
through the dedicated UIA worker thread. Ghost actions invoke controls and set edit box values directly in the application's
message queue without moving the user's mouse cursor across the screen. If the target control does not implement UIA patterns,
it cleanly falls back to smooth cursor movements and synthetic events via `pyautogui`.

**Autonomous Cowork Loop.** `CoworkAgentLoop` runs an Observe-Plan-Act-Verify cycle on a pinned window. The model plans actions
using numeric tags (`<call:click_element id="1"/>`, `<call:type_into_element id="2" text="..."/>`), the engine executes the action,
re-observes the window's UI tree to verify the outcome, and provides feedback until completion.

**HUD overlay: showing what is about to happen.** Right before each `click_element`, `click_at` or `type_into_element`,
the loop calls its `on_highlight` callback with a `HUD_HIGHLIGHT` payload (element name, role, bounds, action; built by
`hud_highlight_payload`) and pauses `HUD_LEAD_SECONDS` so a person can see the target first. `POST /api/cowork/run`
broadcasts it to every `/ws` client, and the full-screen, click-through overlay window draws a pulsing cyan box with an
`ACTION • name` label; `HUD_CLEAR` is sent when the run ends. Bounds are physical pixels (the engine is per-monitor DPI
aware); the overlay divides by `devicePixelRatio` (`renderer/hudGeometry.ts`). A failing overlay never stops the action.
Green in the diagram: what the person sees.

HTTP endpoints: `GET /api/cowork/windows`, `POST /api/cowork/pin`, `/unpin`, `GET /api/cowork/elements`,
`POST /api/cowork/click`, `POST /api/cowork/type`, `POST /api/cowork/run`. **Esc must always stop it**: never weaken the emergency stop.

## Parts

| Part | Folder | What it does | Talks to |
| :--- | :--- | :--- | :--- |
| Desktop app | `apps/desktop` | Tauri 2 + React UI: chats, Dock (permission prompts), HUD overlay. Starts the bundled engine (sidecar); set `EMILIANO_EXTERNAL_ENGINE=1` to use one you started | Engine server |
| Protocol | `packages/protocol` | Message schemas shared by both sides: `models.py` (Python) and `types.ts` (TypeScript) | — |
| Server | `packages/engine/emiliano/server` | FastAPI on port 8765: `/health`, `/api/models` (plus `/api/models/recommendations` rating local models for this GPU/RAM, and `POST /api/models/load` / `/unload`), cowork endpoints, WebSocket `/ws`; chat history at `/api/chats` and WebSocket `/api/chat`, which splits oversized pastes into labeled ingestion parts | Dispatcher, history, cowork |
| Dispatcher and registry | `packages/engine/emiliano/core` | Routing policy, capability registry, configuration, workspace and context | Direct, harnesses |
| Direct models | `packages/engine/emiliano/direct` | Unified client (local models through Brainito, or Ollama directly; cloud APIs through litellm), DirectAgentLoop (file tools, ReAct loop), Ollama manager, credentials | Ollama, cloud APIs, workspace |
| Harnesses | `packages/engine/emiliano/harnesses` | One adapter per coding agent; ACP client (`acp.py`); stopping a running agent (`cancel()`) | Agent CLIs |
| MCP host | `packages/engine/emiliano/mcp` | Starts the stdio MCP servers listed under `mcp_servers` in the config and offers their tools to DirectAgentLoop as `server__tool`; ACP harnesses get the same servers. `emiliano mcp` lists them | MCP servers |
| History | `packages/engine/emiliano/history` | SQLite store and API for chats, messages, workspace projects (local folder binding, custom system prompt guidelines), and persistent deliverables (artifacts) | Server |
| Traces | `packages/engine/emiliano/core/traces.py` | One local record per task: route, fallbacks, timings, tokens/s, permission decisions | Dispatcher |
| Evals | `packages/engine/emiliano/evals` | Fixed tasks with automatic checks, run against a model or harness (`emiliano eval`) | Dispatcher |
| Cowork | `packages/engine/emiliano/cowork` | Window pinning, screen perception (UI Automation in `uia.py`, Win32 fallback), mouse and keyboard actions. With a vision model (`vision.py`, config `cowork.vision`), each observation also carries a window screenshot: numbered boxes on detected elements, or a screen-coordinate grid when none are readable | Other windows |
| CLI | `packages/engine/emiliano/cli.py` | Run requests, list harnesses, diagnostics, without the desktop app; splits oversized pastes into labeled ingestion parts before dispatch | Dispatcher |

## Local Workspaces (Projects) and Persistent Deliverables (Artifacts)

Emiliano uses a local-first, zero-cloud data model stored at `~/.emiliano/history.db`:

```mermaid
erDiagram
    PROJECTS ||--o{ CHATS : "contains"
    PROJECTS ||--o{ ARTIFACTS : "owns"
    CHATS ||--o{ MESSAGES : "contains"
    CHATS ||--o{ ARTIFACTS : "generates"

    PROJECTS {
        string id PK
        string name
        string description
        string root_path
        string system_prompt
        datetime created_at
        datetime updated_at
    }

    CHATS {
        string id PK
        string project_id FK
        string title
        int message_count
        datetime created_at
        datetime updated_at
    }

    MESSAGES {
        string id PK
        string chat_id FK
        string role
        string content
        datetime created_at
    }

    ARTIFACTS {
        string id PK
        string chat_id FK
        string project_id FK
        string title
        string kind
        string content
        string file_path
        datetime created_at
        datetime updated_at
    }
```

1. **Local Projects & Directory Scoping:** Each project associates with an explicit local folder on disk (`root_path`, e.g. `C:\...\Oracliom` or `C:\...\emiliano-cowork-plaatoos`). When a chat belongs to a project, tasks executed by DirectAgentLoop or coding harnesses run directly in that directory as their workspace root, and any custom `system_prompt` is dynamically prepended to model instructions.
2. **Persistent Artifacts Gallery:** Generated deliverables (architecture diagrams, execution plans, source code files, and analytical reports) are extracted and stored in the `artifacts` table. The UI sub-panel allows filtering by kind (`All`, `Diagrams`, `Plans`, `Code`, `Reports`), previewing rendered Markdown, copying content, and triggering direct operating system opening (`open-folder` / `open-file`).
3. **Live Thinking Stream:** Frontier reasoning models (DeepSeek-R1, Qwen 2.5/3.5, Claude 3.7 Sonnet) stream their reasoning chain via `{"type": "reasoning", "content": "..."}` or `<think>` tags. The desktop UI presents an active glowing card (`Thinking process in progress… [Streaming]`) which automatically collapses into `Thought process (completed)` upon finish to preserve answer clarity while maintaining full auditability.

## Where to change what

| To change... | Look in | Skill |
| :--- | :--- | :--- |
| Support another coding agent | `emiliano/harnesses/base.py` (+ `acp.py` if it speaks ACP) | `.agents/skills/add-harness-adapter` |
| A message between the app and the engine | `packages/protocol` (both files), then both sides | `.agents/skills/change-protocol` |
| How requests are routed | `emiliano/core/dispatcher.py` | `.agents/skills/review-change` |
| Cowork actions or their safety | `emiliano/cowork/` | `.agents/skills/review-change` |
| Chat history | `emiliano/history/` | `.agents/skills/review-change` |
| Eval tasks or suites | `emiliano/evals/suites/*.yaml` (runner: `evals/runner.py`) | `.agents/skills/review-change` |
