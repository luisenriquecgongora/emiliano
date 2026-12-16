# Changelog

## [0.8.1](https://github.com/luisenriquecgongora/emiliano/compare/v0.8.0...v0.8.1) (2026-12-16)


### Bug Fixes

* **ci:** build the desktop UI before packaging ([8961929](https://github.com/luisenriquecgongora/emiliano/commit/896192914eaa329a923d2ed133c88adaca411cf8))

## [0.8.0](https://github.com/luisenriquecgongora/emiliano/compare/v0.7.0...v0.8.0) (2026-12-16)


### Features

* **core:** [JEF-C287058C] add pets & scoped mcp ([c84c252](https://github.com/luisenriquecgongora/emiliano/commit/c84c252798b31437449935bb3dc3de59630a1e03))
* **core:** [JEF-C287058C] seed thesis maker pet ([4c63510](https://github.com/luisenriquecgongora/emiliano/commit/4c63510f40ea597892382ee80df164aad87fb96a))
* **core:** [JEF-C287058C] seed tier-1 pets ([9f3be85](https://github.com/luisenriquecgongora/emiliano/commit/9f3be85a8003c77406c90ab1d13876b783e9f4f4))
* **core:** [JEF-C287058C] seed tier-2 pets ([2325b6f](https://github.com/luisenriquecgongora/emiliano/commit/2325b6f7f98cf87de3a6790130dfde5c10871966))
* **core:** ingest long pastes in labeled parts ([b32c7dc](https://github.com/luisenriquecgongora/emiliano/commit/b32c7dc30cfb0b2728384147a7184a7e301f49e9))
* **core:** try local model first, fail over on no edits ([66df553](https://github.com/luisenriquecgongora/emiliano/commit/66df553e976c4d8f582f379c0f80adf733293c7d))
* **core:** update context, registry & dispatcher ([67ca599](https://github.com/luisenriquecgongora/emiliano/commit/67ca5998a94fd5224d348683624e70a95c76997f))
* **cowork:** update browser extension popup ui ([b941491](https://github.com/luisenriquecgongora/emiliano/commit/b94149133e2924db4d999ace23682d5ac58896e2))
* **cowork:** update browser extension scripts ([1557603](https://github.com/luisenriquecgongora/emiliano/commit/15576030fceb082e920a1e3d992bd83b45af2bce))
* **desktop:** [JEF-C287058C] add left-bar pets ui ([dd9213b](https://github.com/luisenriquecgongora/emiliano/commit/dd9213be98299b58f328817ca1db8858805fe79f))
* **desktop:** add cute pet-face avatar icons ([3c68a6c](https://github.com/luisenriquecgongora/emiliano/commit/3c68a6c2a941c90508b5c4bb13db29dc03bab895))
* **direct:** [JEF-6AF80E6A] add specialist models ([40be1df](https://github.com/luisenriquecgongora/emiliano/commit/40be1dfcdb2a22b52bb666361e1aec8eeabd3a05))
* **direct:** run local models through Brainito ([6933ca9](https://github.com/luisenriquecgongora/emiliano/commit/6933ca94d237deb151b4b866f0bd89062956284a))
* **direct:** use Brainito's Ollama pass-through ([9b150ca](https://github.com/luisenriquecgongora/emiliano/commit/9b150cad0231c6941167cfcaf9ab09bd22326fe1))
* **direct:** use only Brainito's backend-neutral API ([0f9b5b2](https://github.com/luisenriquecgongora/emiliano/commit/0f9b5b2a328684c55f43cedde55ea3a3b1bc8b26))
* **harness:** add harness-probe script ([f363f9b](https://github.com/luisenriquecgongora/emiliano/commit/f363f9bd11f5cf91a0c044e95f9af8bd7b0d8402))
* **server:** [JEF-C287058C] add pets api & store ([6a5d254](https://github.com/luisenriquecgongora/emiliano/commit/6a5d254157747bed7f3d06c0d6d3f2461d621313))


### Bug Fixes

* **core:** scope extension discovery to workspace ([129e4eb](https://github.com/luisenriquecgongora/emiliano/commit/129e4eb086b6e284447b3975af4720c0f14a1b4c))
* **core:** treat usage limits as retryable failures ([a9b1d6b](https://github.com/luisenriquecgongora/emiliano/commit/a9b1d6b2ef7aedf6fa6c37e8d314e068dfc60d37))
* **direct:** replace lone surrogates before requests ([26c3953](https://github.com/luisenriquecgongora/emiliano/commit/26c3953a81a274ac79df03a312bf7c57d5e98c81))
* **harness:** pass Antigravity prompt via temp file ([0cf8a5b](https://github.com/luisenriquecgongora/emiliano/commit/0cf8a5bb6a5b484dfd94c73ccbd0f10b53b95731))

## [0.7.0](https://github.com/luisenriquecgongora/emiliano/compare/v0.6.0...v0.7.0) (2026-11-24)


### Features

* add domain specialist modes picker and persona routing ([d737473](https://github.com/luisenriquecgongora/emiliano/commit/d737473ab8223d8db53877215c048968823be39b))
* add small business specialist modes gallery with search ([b5931e2](https://github.com/luisenriquecgongora/emiliano/commit/b5931e2a7e36878ef68b9c970bd97ca7de22ab9b))
* **crm:** add job application tracker CRM artifact and dock launcher ([d01ba1b](https://github.com/luisenriquecgongora/emiliano/commit/d01ba1b36c587cba00e71c23939ddbb569142d08))
* **desktop:** add chat history persistence and active modes gallery ([43da143](https://github.com/luisenriquecgongora/emiliano/commit/43da143e6351f95730d8207f69c9e6528f29f9ae))
* **desktop:** add dedicated models gallery view with vram telemetry ([3994152](https://github.com/luisenriquecgongora/emiliano/commit/39941526b1da6c13d3413f15d01835986ee847a6))
* **desktop:** update Dock and ModelsGalleryModal with translator mode and cowork hooks ([75fc18d](https://github.com/luisenriquecgongora/emiliano/commit/75fc18d32a364801885f27cafb8aff7fe074a3fd))
* **engine:** add history store endpoints and token security ([1570cee](https://github.com/luisenriquecgongora/emiliano/commit/1570cee26b4ba4596f7d88c26585a6dddb1f6f89))
* **engine:** add security guards, browser bridge, and server test suites ([34596cf](https://github.com/luisenriquecgongora/emiliano/commit/34596cf66ec656c1b53a420e959a873ddc57f9c1))
* **evals:** add codebase-translator skill and eval suite ([bf264f3](https://github.com/luisenriquecgongora/emiliano/commit/bf264f3b7c75ccd6f9f17df8ac2af67f59603f28))
* **extension:** add HUD overlay and Firefox manifest ([7eec1e3](https://github.com/luisenriquecgongora/emiliano/commit/7eec1e37d5b5ea268f721394588b9cae660cc55e))
* **extension:** update background and popup handlers ([5f0ab1b](https://github.com/luisenriquecgongora/emiliano/commit/5f0ab1b74ca32515461869df24c95afaf4ca4ed5))
* **models:** add model capability cards ([07ade29](https://github.com/luisenriquecgongora/emiliano/commit/07ade292ad9de4f965b9ede9ece8644bb483097f))
* **modes:** register translator specialist mode in desktop UI and engine router ([e9836ab](https://github.com/luisenriquecgongora/emiliano/commit/e9836abfc4cf0389b6b346e60ec38df021e00513))
* **scripts:** add visual diff and open artifact helpers ([b9dd5d7](https://github.com/luisenriquecgongora/emiliano/commit/b9dd5d70d2b1c38826cfccb74cf3125bae754503))
* **scripts:** sync cowork vision hud and visual release digest v1.4.5 ([7925d82](https://github.com/luisenriquecgongora/emiliano/commit/7925d82f47bbf124c0bca5416d03cd0ae8ea6ee2))
* **security:** clean-room env and secret blinding ([3a6ffaa](https://github.com/luisenriquecgongora/emiliano/commit/3a6ffaa5a99dbd9a15bcfea1dda908adf68104cf))
* **ui:** add interactive non-linear execution flux diagram modal ([365d7e6](https://github.com/luisenriquecgongora/emiliano/commit/365d7e67772a34e10d2b67dd1f619025eb5ada1e))


### Bug Fixes

* **engine:** add missing typing annotations in dispatcher and manager ([c32c914](https://github.com/luisenriquecgongora/emiliano/commit/c32c91494e6cb6685d8cf76a0019e0271b5afa37))
* **engine:** skip synthetic persona injection for default auto mode ([ba4bddc](https://github.com/luisenriquecgongora/emiliano/commit/ba4bddcc88e652478841c6bfeb95e5b097e4d5c2))
* **hud:** default general mode, uncrop popover, wire pro and model chip ([38ece5e](https://github.com/luisenriquecgongora/emiliano/commit/38ece5e243a4d645df03fd450a6e48d80ead6ce2))

## [0.6.0](https://github.com/luisenriquecgongora/emiliano/compare/v0.5.0...v0.6.0) (2026-11-19)

### Features

* **desktop:** add interactive Always-On-Top lock toggle with Win32 multi-window DWM Z-order synchronization
* **desktop:** add subtle native window drag handles with clean hover indicators and F11 maximize toggle
* **telemetry:** add granular per-process step latencies (Reasoning/Thinking, MCP Tool Execution, Generation, TTFT)
* **mcp:** enhance PlaatoOS query routing and domain boosters for multi-turn business summaries and song request analytics

### Bug Fixes

* **desktop:** synchronize non-topmost window styles on startup and unpin to prevent foreground persistence over Windows Search
* **direct:** purge conversational refusal echoes and placeholder strings from agent message history

## [0.5.0](https://github.com/luisenriquecgongora/emiliano/compare/v0.4.0...v0.5.0) (2026-11-18)

### Features

* **desktop:** add topbar window controls (minimize, maximize/restore, close) with responsive layout
* **desktop:** add context metrics badge and manual compaction action in dock
* **desktop:** add Ctrl+B keyboard shortcut and dedicated button for sidebar toggle
* **extension:** route script evaluations through Chrome debugger to bypass strict page CSP restrictions
* **outreach:** integrate PlaatoOS autonomous outreach engine with live HUD telemetry and verified DOM delivery receipts
* **crm:** cross landmark 500+ verified hospitality venues contacted with direct self-registration links

### Bug Fixes

* **engine:** eliminate recursive deadlock in `/api/browser/status` bridge resolution
* **desktop:** prevent window control clipping in compact dock widths with non-shrinkable headers

## [0.4.0](https://github.com/luisenriquecgongora/emiliano/compare/v0.3.0...v0.4.0) (2026-11-18)

### Features

* **cli:** add model pull and delete slash commands ([dc895d7](https://github.com/luisenriquecgongora/emiliano/commit/dc895d7a4f9565b52666035938f30fab48fec9f5))
* **core:** add frontier reasoning router and realtime api ([d98a6f8](https://github.com/luisenriquecgongora/emiliano/commit/d98a6f813893e180cf8ae57db8e56accd7b50b05))
* **core:** add generic extension manager for workspace workflows ([4bab277](https://github.com/luisenriquecgongora/emiliano/commit/4bab277743fcc3e6724383aa7e34585ef6fa6588))
* **core:** add privacy vault and safety guardrails ([9b30a82](https://github.com/luisenriquecgongora/emiliano/commit/9b30a82b438156c63889db68168918fc236af2f5))
* **core:** add reliability pipeline and rate limiting ([f3a7dc2](https://github.com/luisenriquecgongora/emiliano/commit/f3a7dc26657582340f25b01a8d2613ea1ebfc76e))
* **core:** implement hermes skill synthesizer and gateway ([fec3624](https://github.com/luisenriquecgongora/emiliano/commit/fec362436fd3872554fb371c6361e1d7b2ecaac0))
* **cowork:** add browser bridge and scratch automation ([6211893](https://github.com/luisenriquecgongora/emiliano/commit/621189352acc6d1774e995e027089225db6d1e1d))
* **cowork:** add chrome companion browser extension ([e7a07e7](https://github.com/luisenriquecgongora/emiliano/commit/e7a07e79cc49ea6aa9cc9b22e9eb2eeb54bbce32))
* **cowork:** add clipboard Unicode typing fallback and robust foreground window focus ([ca9ab62](https://github.com/luisenriquecgongora/emiliano/commit/ca9ab62aef5af76766fa8c8d10c7afbc5f70e2d9))
* **cowork:** enhance uia perception and voice actions ([5f6fc09](https://github.com/luisenriquecgongora/emiliano/commit/5f6fc091cbe3cf30efe5ad7ac30ac02e59b593a0))
* **cowork:** expand eval suite to 22 tasks with client research and prospecting ([9a0955b](https://github.com/luisenriquecgongora/emiliano/commit/9a0955b000cb3660785b4001ecc8fc772f40bf4f))
* **cowork:** harden perception, skills and sandbox flags ([f4207f3](https://github.com/luisenriquecgongora/emiliano/commit/f4207f354a19fc586dc704d5997d53b80b5c7780))
* **cowork:** improve agent grounding, tool calling, and action execution ([c159e33](https://github.com/luisenriquecgongora/emiliano/commit/c159e336e6cb99350ea2c87147790a7ea7bc3ce6))
* **cowork:** support background cdp and foreground os modes ([791d970](https://github.com/luisenriquecgongora/emiliano/commit/791d970ea0d792126492a8241cf780a7927e1680))
* **cowork:** support non-activating background chrome ([343f904](https://github.com/luisenriquecgongora/emiliano/commit/343f90427ea1fc8633623fdeccf579ad6ab24ae1))
* **desktop:** add active project scope banner in dock ([9f128c0](https://github.com/luisenriquecgongora/emiliano/commit/9f128c02a8324f3fe5e8a6feb88ac6d8153b1c05))
* **desktop:** add html artifact preview modal and viewport toggle ([28ce570](https://github.com/luisenriquecgongora/emiliano/commit/28ce5702bddfbddca170abf9dee9c092d5d2ddd9))
* **desktop:** add live VRAM utilization gauge to models panel ([9bbe0f1](https://github.com/luisenriquecgongora/emiliano/commit/9bbe0f1064da7bfb90bcbf41b5f7d3a1dd1bbc3b))
* **desktop:** add model family catalog and deletion controls ([1a30534](https://github.com/luisenriquecgongora/emiliano/commit/1a305341bff988c9da64cebf9372db544b3965dd))
* **desktop:** add voice dictation recording to composer dock ([7b3b3c6](https://github.com/luisenriquecgongora/emiliano/commit/7b3b3c6966eb307a1da0ddb9d143bc9ee4257f5e))
* **desktop:** enhance rich markdown rendering and dock layout ([54e917b](https://github.com/luisenriquecgongora/emiliano/commit/54e917ba4c879e08f66b1c4e1f44175e72805413))
* **direct:** add model lifecycle and hardware handling ([687702d](https://github.com/luisenriquecgongora/emiliano/commit/687702d84c141c4d0ed366337923ac97600cc0a3))
* **engine:** add Chrome DevTools Protocol automation and profile discovery ([0908376](https://github.com/luisenriquecgongora/emiliano/commit/0908376d09ac09c95fe7dad6fdb1737ece0b95e2))
* **engine:** add execution pipeline abstraction and dispatcher integration ([c2ecd94](https://github.com/luisenriquecgongora/emiliano/commit/c2ecd942b0d45bddabaad08bc06c2b996da2ddd9))
* **engine:** add routines scheduler daemon and models ([3748e87](https://github.com/luisenriquecgongora/emiliano/commit/3748e874c3f81b0c49ada32880b966473277c2bd))
* **engine:** add shared blackboard state management and event stream ([6a7ced3](https://github.com/luisenriquecgongora/emiliano/commit/6a7ced3b25e186c0c0710da8af6db3034316932a))
* **engine:** enhance core execution and prewarm routing ([0d823c8](https://github.com/luisenriquecgongora/emiliano/commit/0d823c8e59e6d8cb5b814e5eb8412d708ae5c7ca))
* **evals:** add cowork workflow eval suite and extension routing verification ([7f015b2](https://github.com/luisenriquecgongora/emiliano/commit/7f015b25d2e988e9a0eb6007202bd13ccc1a66da))
* **history:** add /clear endpoint, slash commands, and context flushing tests ([7e3669d](https://github.com/luisenriquecgongora/emiliano/commit/7e3669d951df16c150f6a0ab7de670f5d1a2a52e))
* **history:** add casual greeting conversational gating ([3ba7fb4](https://github.com/luisenriquecgongora/emiliano/commit/3ba7fb40a75b7218231de012c4e83356e50253e8))
* **history:** dynamically link pipeline dashboard artifact ([5e67a16](https://github.com/luisenriquecgongora/emiliano/commit/5e67a16723bc3d33bbbcf5a7550724bde56a0bd0))
* **history:** enrich outreach default artifact documentation ([dec98c2](https://github.com/luisenriquecgongora/emiliano/commit/dec98c2bb3a4534d5d415d481b99a5f0d17ea7e1))
* **server:** add audio voice transcription and status endpoints ([eced53e](https://github.com/luisenriquecgongora/emiliano/commit/eced53e3bf6838bac18075ae917682665a3b9a1b))
* **server:** add html artifact extraction and websocket token auth ([9213977](https://github.com/luisenriquecgongora/emiliano/commit/9213977d731435cbbaf20be9df2455c7de090e2b))
* **server:** add ipc bearer token verification and gateway auth ([b8b01d2](https://github.com/luisenriquecgongora/emiliano/commit/b8b01d258f9cba4bf83c313ad9b3bfde482637a2))
* **server:** enforce origin checking before health endpoint bypass ([d0ffd8b](https://github.com/luisenriquecgongora/emiliano/commit/d0ffd8b22b713a70a291890890c192a01c857398))
* **server:** expose routine, browser, and history apis ([33efbe8](https://github.com/luisenriquecgongora/emiliano/commit/33efbe86e55326d6205c766221a59df9f393483b))

### Bug Fixes

* **core:** normalize separators in traversal guard ([66b69a5](https://github.com/luisenriquecgongora/emiliano/commit/66b69a5f18982c63c55afa69c9d60fc021a4862f))
* **desktop:** auto hide overlay to prevent screen click blocking ([882a379](https://github.com/luisenriquecgongora/emiliano/commit/882a379e33805c6a36d4fdee95bea84e22f66342))
* **desktop:** prevent auto-reload loop when opening new chat in HUD ([a938431](https://github.com/luisenriquecgongora/emiliano/commit/a938431f719cbf73839626e5a50f93f4e69c5f93))
* **desktop:** reset busy state and clear pending messages on websocket disconnect ([afc3aa8](https://github.com/luisenriquecgongora/emiliano/commit/afc3aa88de4a8ad81c64cf81fa6392a4e679ee36))
* **engine:** prevent threaded litellm import deadlock ([95ee686](https://github.com/luisenriquecgongora/emiliano/commit/95ee686c50baefdf6442cac1b991b61929d488fb))

## [0.3.0](https://github.com/luisenriquecgongora/emiliano/compare/v0.2.0...v0.3.0) (2026-11-13)


### Features

* **ci:** build the desktop app as a macOS dmg ([bd42974](https://github.com/luisenriquecgongora/emiliano/commit/bd42974d33910ec6eb99f45ce00ff01e60914669))
* **ci:** publish the macOS dmg with the release ([025bc61](https://github.com/luisenriquecgongora/emiliano/commit/025bc616150cdb6c1e9e32fde134e3e9cfd21c39))
* **cli:** connect PlaatoOS in one step ([58ec566](https://github.com/luisenriquecgongora/emiliano/commit/58ec566f710e73107826a7749fc41b439fb6e3a4))
* **core:** choose which MCP tools models see ([3ecc808](https://github.com/luisenriquecgongora/emiliano/commit/3ecc80868889ddbbf5f53bd5b8e735501658ee61))
* **core:** sign in to OAuth MCP servers ([bd47dea](https://github.com/luisenriquecgongora/emiliano/commit/bd47deafe21ad8e07d5a41ef975c298f02bc60f7))
* **desktop:** build and publish a macOS app ([ad598d0](https://github.com/luisenriquecgongora/emiliano/commit/ad598d0f0b9018a9ae683ba431806e5c5c076615))
* **desktop:** connect PlaatoOS from the dock ([8e62999](https://github.com/luisenriquecgongora/emiliano/commit/8e6299947aba9a6cdbe60958a5a681a21410b95b))
* **desktop:** support macOS windows and signing ([264b618](https://github.com/luisenriquecgongora/emiliano/commit/264b618407149f9505a78a921d47d917eeb4ad76))


### Bug Fixes

* **desktop:** stop the engine cleanly on macOS ([786ca43](https://github.com/luisenriquecgongora/emiliano/commit/786ca43b054b2f45b7d6e36ba0f2bd5dfbd21f23))
* **engine:** install ptyprocess off Windows ([808adae](https://github.com/luisenriquecgongora/emiliano/commit/808adae6a010d45867e3361f86c37b191bb3856a))

## [0.2.0](https://github.com/luisenriquecgongora/emiliano/compare/v0.1.0...v0.2.0) (2026-11-12)


### Features

* **cli:** add --repeat and --reasoning to eval ([07ee448](https://github.com/luisenriquecgongora/emiliano/commit/07ee4488b6c0eb1fb927a3045ca31cc87ed3a407))
* **cli:** add --version flag ([d1bf8d9](https://github.com/luisenriquecgongora/emiliano/commit/d1bf8d99aab306087db7ea78ff744d62630a5820))
* **cli:** add /context and /compact chat commands ([68ea7e8](https://github.com/luisenriquecgongora/emiliano/commit/68ea7e8eab7370b2ce76098b79ae9bc05deb6ccb))
* **cli:** add double-click chat launcher ([140ded3](https://github.com/luisenriquecgongora/emiliano/commit/140ded31c08bba4dd64e751399d5125baf80624d))
* **cli:** add eval command ([4c5e842](https://github.com/luisenriquecgongora/emiliano/commit/4c5e8427fd3349158c27506611d94cb78febf7e7))
* **cli:** add traces command for recent tasks ([ec4f0d2](https://github.com/luisenriquecgongora/emiliano/commit/ec4f0d250ff0bf0f2ec37b54175a090bf6379691))
* **cli:** rate, pick and load models in chat ([d70462c](https://github.com/luisenriquecgongora/emiliano/commit/d70462c5f52c667bbc5f336b934512941599b0f9))
* **config:** add context management settings ([4f15ad7](https://github.com/luisenriquecgongora/emiliano/commit/4f15ad7b4222bf6a78f19c50e71ced362881bb15))
* **core:** add context summarization and metrics ([65d5666](https://github.com/luisenriquecgongora/emiliano/commit/65d56668686d6a1ebace0ccdd597c42b5e5106be))
* **core:** add context window manager ([ed17cf8](https://github.com/luisenriquecgongora/emiliano/commit/ed17cf893329eac4c2fa1b96d8cec3509cd9a582))
* **core:** add enhanced context manager ([2d68edf](https://github.com/luisenriquecgongora/emiliano/commit/2d68edf09c07265c786f4fc1dc023f4712177f5e))
* **core:** add IsolatedWorkspace for git worktrees ([c57ab19](https://github.com/luisenriquecgongora/emiliano/commit/c57ab1986f75f6c12555b980cd751848e5e30b51))
* **core:** add stdio MCP host and mcp_servers config ([8ceed83](https://github.com/luisenriquecgongora/emiliano/commit/8ceed83d06ceda46f26d357154e5c6428458973b))
* **core:** apply context management to model calls ([71743f9](https://github.com/luisenriquecgongora/emiliano/commit/71743f9ed2eeb83035791459ad776aa4e7fb84ac))
* **core:** connect to remote MCP servers over HTTP ([6c02be0](https://github.com/luisenriquecgongora/emiliano/commit/6c02be05faa5e2d526588414d280f898173424fe))
* **core:** dispatch coding tasks to DirectAgentLoop ([3fd36ff](https://github.com/luisenriquecgongora/emiliano/commit/3fd36ff2b5529af1f62bfeac482dca30cfe8f150))
* **core:** let callers force a local model's reasoning ([d25e7ff](https://github.com/luisenriquecgongora/emiliano/commit/d25e7ffdd488f18d41dbe8c69f2511cd7dc7afb4))
* **core:** record a local trace for every task ([d2e5dfe](https://github.com/luisenriquecgongora/emiliano/commit/d2e5dfef84f3435b105e2e4fb9d9d9e254290bcb))
* **core:** route goals by workspace rules, not keywords ([654ca3f](https://github.com/luisenriquecgongora/emiliano/commit/654ca3f779b75d4e980888ba7e9ac03f8e585008))
* **cowork:** add CoworkAgentLoop and run route ([f5a6c30](https://github.com/luisenriquecgongora/emiliano/commit/f5a6c3083fe64ca04e65c61969130c41326035b1))
* **cowork:** add ghost programmatic UIA actions ([568ee35](https://github.com/luisenriquecgongora/emiliano/commit/568ee35fcb1eaa4ca03319e90eb2686cde1792dd))
* **cowork:** add window pinning and shadow preview ([dd4ec30](https://github.com/luisenriquecgongora/emiliano/commit/dd4ec30feef443318c123fd88abeccac4a1363c4))
* **cowork:** read UI elements through UI Automation ([be653be](https://github.com/luisenriquecgongora/emiliano/commit/be653bee6e669c4030259a719d6a70e1d2ad7dcb))
* **cowork:** show vision models the pinned window ([e986db1](https://github.com/luisenriquecgongora/emiliano/commit/e986db1ff8676cb4b1a78216e22298138a33f681))
* **desktop:** add chat with saved history to the dock ([0d1f3b9](https://github.com/luisenriquecgongora/emiliano/commit/0d1f3b999ae17605ee9433d2af1eb166f035cff0))
* **desktop:** add launcher for the desktop app ([aef2dcd](https://github.com/luisenriquecgongora/emiliano/commit/aef2dcd0fbb67b9baa7cbf6f0b9f4aeea338d3d4))
* **desktop:** add model picker to the dock ([bb7888d](https://github.com/luisenriquecgongora/emiliano/commit/bb7888df3b419dc36d1e04b1485dc9f79197c88d))
* **desktop:** add permission prompt to dock ([dfc977c](https://github.com/luisenriquecgongora/emiliano/commit/dfc977ccff8a920d281b4679c80cab3c1cc8c1c6))
* **desktop:** add placeholder app icons ([35b3125](https://github.com/luisenriquecgongora/emiliano/commit/35b3125de9a30cfefcc1375b8100e6475ff0b3ed))
* **desktop:** add tauri shell bundling the engine ([0c78e29](https://github.com/luisenriquecgongora/emiliano/commit/0c78e296b2301af5481fa6bd18411448d71080b5))
* **desktop:** add token meter and compact button ([647b88b](https://github.com/luisenriquecgongora/emiliano/commit/647b88b8aae55f86fe80de804a4bdd2b55706da0))
* **desktop:** add visual diagrams and plan cards ([e61a3b4](https://github.com/luisenriquecgongora/emiliano/commit/e61a3b46e0906f3fbb36e73fa70b336cabed317c))
* **desktop:** add window pinning and ui inspector ([e2007ab](https://github.com/luisenriquecgongora/emiliano/commit/e2007ab59b7146f438d209aec5261239f875d97b))
* **desktop:** connect ui to tauri shell and engine ([51c8050](https://github.com/luisenriquecgongora/emiliano/commit/51c805044ba326701124b0e2ec6d7e4117944639))
* **desktop:** show diffs in a diff viewer ([2f8e601](https://github.com/luisenriquecgongora/emiliano/commit/2f8e6015a190204d0e6c5ec5f765fee1d0cf4029))
* **desktop:** show model fit and load controls ([8af5953](https://github.com/luisenriquecgongora/emiliano/commit/8af595373845d68194e3fd42a0dc0fea32cc12cd))
* **desktop:** show UI Automation element details ([ad93526](https://github.com/luisenriquecgongora/emiliano/commit/ad9352640ea2587b5c899807c3848382f3e2b6e4))
* **desktop:** summon the dock with a global shortcut ([11e4d66](https://github.com/luisenriquecgongora/emiliano/commit/11e4d66e971da7bbe210373fed30056a2fa313fe))
* **direct:** add auto-verification gate ([c5ec224](https://github.com/luisenriquecgongora/emiliano/commit/c5ec22482c648979f86920e1b5b706749abbf2f0))
* **direct:** add DirectAgentLoop with ReAct file tools ([8171440](https://github.com/luisenriquecgongora/emiliano/commit/81714404153f0250cff808e520f97110a06ddd59))
* **direct:** add grep tool and fuzzy edit matching ([3de3026](https://github.com/luisenriquecgongora/emiliano/commit/3de3026ab54ffd8f5f53df20fdb0bf4589d92861))
* **direct:** carry screenshots in model messages ([96a5168](https://github.com/luisenriquecgongora/emiliano/commit/96a51684d33ee8c85342666bd3c69d242a414227))
* **direct:** give models and harnesses MCP tools ([c2dd8d9](https://github.com/luisenriquecgongora/emiliano/commit/c2dd8d96e7b42fe8f43b7453848e4732c6805bbd))
* **direct:** rate local models for this hardware ([72e5b28](https://github.com/luisenriquecgongora/emiliano/commit/72e5b28e89dda2f1457aa5e32aff36b7a4af5428))
* **engine:** add artifact extraction and broadcast ([987437f](https://github.com/luisenriquecgongora/emiliano/commit/987437f258332aa11e63c47ce83a5174420f3062))
* **engine:** add eval runner with routing, local, coding suites ([c7e9283](https://github.com/luisenriquecgongora/emiliano/commit/c7e928366c4182f015a9f7fa3eebb68a6a90fdda))
* **engine:** let chat messages pick a model ([e6404d2](https://github.com/luisenriquecgongora/emiliano/commit/e6404d244e56042c80e76c90588b8962ce768a25))
* **engine:** repeat eval tasks and report flaky ones ([d13be96](https://github.com/luisenriquecgongora/emiliano/commit/d13be9697bb26d92f498ccf2e2daaf008cc94982))
* **engine:** run coding evals against direct models ([6355175](https://github.com/luisenriquecgongora/emiliano/commit/6355175ddf2fc032e929b64de7ed50dd4d1bcfde))
* **engine:** show cowork targets on the HUD overlay ([54f065c](https://github.com/luisenriquecgongora/emiliano/commit/54f065cd8c7375388011e6c7d8e988eba1749883))
* **harness:** add acp client ([27b682e](https://github.com/luisenriquecgongora/emiliano/commit/27b682ec07e519ad09a4458e4620ec8677ef21a5))
* **harness:** persist ACP sessions and enable fs ([e774d39](https://github.com/luisenriquecgongora/emiliano/commit/e774d39009162bf209822bc5c448b09f8f8e9bfe))
* **harness:** run claude code over acp ([6797934](https://github.com/luisenriquecgongora/emiliano/commit/679793420a8fbb6596c5b9c462024a0f79d7252c))
* **harness:** run codex and opencode over acp ([267626e](https://github.com/luisenriquecgongora/emiliano/commit/267626e156a635924e50e18c5ff12e8f8c579eb9))
* **harness:** stop agent process on cancel ([c0d213e](https://github.com/luisenriquecgongora/emiliano/commit/c0d213e1adf78fcbbed6d78dedf86ca143559795))
* **protocol:** add ArtifactMessage wire contracts ([3081623](https://github.com/luisenriquecgongora/emiliano/commit/308162386f5e1ce653295209bb305da28f0dbcdc))
* **server:** add context metrics and compact api ([66e8a8b](https://github.com/luisenriquecgongora/emiliano/commit/66e8a8baa11e9b488bca6a7e3b19ba239358ec6f))
* **server:** add model recommendation endpoints ([21b8d8e](https://github.com/luisenriquecgongora/emiliano/commit/21b8d8ed0ebad82bbbcd16387854bbd5e793e4f3))
* **server:** add saved chat history api ([a8a6d37](https://github.com/luisenriquecgongora/emiliano/commit/a8a6d37d4c8fc702f188a56c3bb4b24e4d684517))
* **server:** expose cowork window and action api ([28618f2](https://github.com/luisenriquecgongora/emiliano/commit/28618f2f782d10f6ac880f72c7d1f4869ff48b1b))
* **server:** relay agent permission requests ([7f27d9e](https://github.com/luisenriquecgongora/emiliano/commit/7f27d9e0468c28c2c8626ff1338fbe836a60b1e2))


### Bug Fixes

* **ci:** keep only the newest 3 releases on R2 ([6f54f63](https://github.com/luisenriquecgongora/emiliano/commit/6f54f632783bd2421d17c63f41b74700266b92f2))
* **ci:** skip duplicate exe and msi on R2 ([45bd6c5](https://github.com/luisenriquecgongora/emiliano/commit/45bd6c58700e316db7e91d24bc81af3800ee9fad))
* **cli:** create dispatcher in run command ([b4da922](https://github.com/luisenriquecgongora/emiliano/commit/b4da922466f7c107c107beb7aa1522816d663dcf))
* **cli:** start chat's warm-up thread without a NameError ([8f47e53](https://github.com/luisenriquecgongora/emiliano/commit/8f47e5385810aaa40f733b40dfa342fd3c9674a0))
* **cli:** use plain input when stdin is not a tty ([347ec18](https://github.com/luisenriquecgongora/emiliano/commit/347ec1852ac66a091ad299392d2cf1688efb2840))
* **config:** replace retired claude 3.7 sonnet default ([38c1659](https://github.com/luisenriquecgongora/emiliano/commit/38c1659901709d62bbf365d3c3831a92e2260b9c))
* **core:** count tokens offline with bundled encoding ([937a5e1](https://github.com/luisenriquecgongora/emiliano/commit/937a5e1feb831e88090bb0bd6f3405f2525d5bc0))
* **core:** find bundled encoding without importing litellm ([777413c](https://github.com/luisenriquecgongora/emiliano/commit/777413c9c174d1e21ecfad5fc6e13865ed81a727))
* **core:** honor execution_policy and preferred_harness ([01d2e25](https://github.com/luisenriquecgongora/emiliano/commit/01d2e25ac4accc0f66d164ebbaff7464e13ff373))
* **core:** keep local warm-up from ever raising ([cec2eae](https://github.com/luisenriquecgongora/emiliano/commit/cec2eaeca559bfe452493844c48b0bc1e0819b44))
* **core:** reply to conversation quickly and directly ([5844d69](https://github.com/luisenriquecgongora/emiliano/commit/5844d69ac37ed653c130f61e9c213a05b63225fc))
* **core:** route find-how-to-run requests to files ([2ea0e9e](https://github.com/luisenriquecgongora/emiliano/commit/2ea0e9e41559b31560d43a6e040a331a014a32b1))
* **core:** stop fallback after workspace changes ([5b2b1c1](https://github.com/luisenriquecgongora/emiliano/commit/5b2b1c1a025e4f4e1619841435b74acb77dfb989))
* **core:** time token speed from the first reasoning token ([a893312](https://github.com/luisenriquecgongora/emiliano/commit/a893312766fc3c04c3d5bf429d58ee0638285333))
* **cowork:** cap child window enumeration and clean up uia thread ([8f7e1db](https://github.com/luisenriquecgongora/emiliano/commit/8f7e1db2f841059fc7956e5f2e5c9c9fb9a7b45f))
* **cowork:** import pyautogui on first use ([cf467d9](https://github.com/luisenriquecgongora/emiliano/commit/cf467d9d5ed6b687023e92373dfc286af8b56b76))
* **cowork:** release UIA COM objects on their thread ([477efba](https://github.com/luisenriquecgongora/emiliano/commit/477efba61d5faa20acea503006e6200a0fc37609))
* **desktop:** place HUD highlights in CSS pixels ([5fa4bac](https://github.com/luisenriquecgongora/emiliano/commit/5fa4bacf64dfaf20dfc60c9d3ee7575c61536d50))
* **desktop:** render fenced code blocks in chat ([049be7e](https://github.com/luisenriquecgongora/emiliano/commit/049be7e05d4396b751bf6a3836b028c85f37229a))
* **direct:** request an explicit Ollama context window ([fbe377b](https://github.com/luisenriquecgongora/emiliano/commit/fbe377b05a43722dfd66c07c769a2ea0342cb0fa))
* **direct:** stop sending temperature to claude models ([03b6f25](https://github.com/luisenriquecgongora/emiliano/commit/03b6f251df639322f27a4c5ca5a4428c828b3b9d))
* **engine:** add missing subpackage init files ([a6804ad](https://github.com/luisenriquecgongora/emiliano/commit/a6804ade4c25b3a288e18963d176d63fe2828cd5))
* **engine:** resolve undefined names and unused vars ([3c0533a](https://github.com/luisenriquecgongora/emiliano/commit/3c0533ab0b6188b5ad8ecf97bb2e850e2baef80b))
* **harness:** require real credentials for auth ([5db37c2](https://github.com/luisenriquecgongora/emiliano/commit/5db37c2c9bb607de8bcf8cf0aa88430431457b1b))
* **harness:** send client version in acp handshake ([127a3e5](https://github.com/luisenriquecgongora/emiliano/commit/127a3e5c14c161712fe3d798f7867f98d67262ac))
* **hooks:** report skipped verify checks ([c37e37c](https://github.com/luisenriquecgongora/emiliano/commit/c37e37c19f7ad79457cd613527cb0b5baf279504))
* **server:** allow tauri origins and drop file:// ([0c4e76d](https://github.com/luisenriquecgongora/emiliano/commit/0c4e76dbcc8255ac90700f0ccc3b2a58640dc29c))
* **server:** reject foreign hosts and origins on http ([7ce2393](https://github.com/luisenriquecgongora/emiliano/commit/7ce2393f81000381e06f87f203c826961d1242be))
* **server:** reject foreign websocket origins ([c821336](https://github.com/luisenriquecgongora/emiliano/commit/c82133665e7b4352a07aa9cf4fdb2559100d9d62))


### Performance Improvements

* **cli:** preload the local model while run routes ([8940da4](https://github.com/luisenriquecgongora/emiliano/commit/8940da42db584b654471af4720067020b169eb6d))
* **cli:** warm up the local model while chat waits for input ([77b56b7](https://github.com/luisenriquecgongora/emiliano/commit/77b56b7ee1f28b9f33c7866b79a785bfe951119f))
* **core:** preload the local model during engine warm-up ([aca4c8a](https://github.com/luisenriquecgongora/emiliano/commit/aca4c8a31b87e7a77c93aaf7b3db7027ac09c292))
* **core:** reuse capability discovery for 60 seconds ([6f65253](https://github.com/luisenriquecgongora/emiliano/commit/6f6525376294d32d3dcd15258314074134959866))
* **core:** run harness usability checks in parallel ([3e28e90](https://github.com/luisenriquecgongora/emiliano/commit/3e28e90be15bc916cec4b34bd5a4a92ae3a96593))
* **core:** skip agent discovery when no agent can answer ([f8dfc41](https://github.com/luisenriquecgongora/emiliano/commit/f8dfc414e646f714198afa52c628bc210ba56712))
* **direct:** call Ollama directly instead of through litellm ([0bb2412](https://github.com/luisenriquecgongora/emiliano/commit/0bb241271abfc7f0952f732cd4471129ca217daa))
* **server:** warm up capability discovery at startup ([f94333a](https://github.com/luisenriquecgongora/emiliano/commit/f94333a7a0ba12307dcdccb696523fd54a42ad51))
