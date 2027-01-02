# Changelog

## Unreleased

**What works differently**

- **`/v1` asks strangers for a key.** Requests through a tunnel, from another device or from a website need an access key. Programs on the same computer still need nothing. See [Who May Use Your Router](iishkorouter/README.md#who-may-use-your-router).
- **The `systemd` unit belongs to your account, not to root.** Remove the old one with `sudo systemctl disable --now iishkorouter`, then follow option C in the README.
- **Keys of OpenAI, Anthropic, Mistral, DeepSeek, xAI and other paid vendors** can be added. They are used only for the vendor's own models, never by `auto/*`.
- **The Web-Cookie tab is gone:** it had no providers behind it. The token of the `gh` CLI is no longer imported.
- **A service leaves the catalog only after several failed audits in a row:** two if it answers with an error page, five if it is silent. A site that refuses the robot with 403, 429 or 451 is alive and stays. Until then it only drops out of the tops. 39 services that had been removed after a single failed check are back.

**New**

- **What's new:** every nightly audit writes which services were added, removed or changed their limits, for the website and as [RSS](https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/feed.xml).
- **Website:** sorting, filters in the address so that a search can be shared, a card with the catch, the base URL and a ready `curl`, and "My stack" that exports a `.env`. It loads a smaller file and opens faster on a phone.

- **Router, the route in the request:** `:fast`, `:best` and `:online` after the name of a combo, and the OpenRouter fields `models` and `provider`. See [Choose the Route in the Request](iishkorouter/README.md#choose-the-route-in-the-request).
- **Router, strategies:** `quota-aware` and `last-good`.
- **Router, access keys with limits:** requests per minute, requests and tokens per day, an end date.
- **Router, dashboard:** drawn as a metro map. A combo is a line, a gateway is a station, and a request rides along the line as a train, so you see who refused and who answered. The first page also lists all 25 tools, usage for a day, a week or a month, and how many free requests are left today. It works on a phone, where it used to have no menu.
- **Catalog, from your issues:** Jarbird (#4) and Altworthy MCP (#3).
- **Dependabot** updates the GitHub Actions once a month (#2).
- **Pictures:** new banners and preview, and 13 screenshots in both READMEs: the dashboard, the website and the phone. The first seven stand at the very top.
- **Film:** 29 seconds about the router with sound, in Russian and English, made in code with Remotion, also as a vertical version for phones. Its source is in [`video/`](video/README.md).

**Fixed**

- Nine closed free tiers are out of the catalog, the tops and the built-in combos: GitHub Models, Gemini CLI with a Google login, Qwen Code OAuth, Inception Mercury, Chutes, Arli AI, CheapLLM, Hanzo, Runcrate. The limits of Groq are the current ones. `validate.py` now fails if a buried service comes back or an entry says itself that it is over.
- Ten services were listed twice.
- 1-click setup and its rollback keep what was in your IDE configs, comments included.
- The token saver no longer cuts fresh files and tables, and it can be switched off for Claude Code.
- Claude Code, Codex and Gemini requests go through the same settings, limits, cache and logs as OpenAI ones.
- Gemini CLI can use tools through the router, and Codex can make several calls in one turn.
- Claude Code, Codex and Gemini CLI see how full the context is, so they shorten a long session in time. They used to get 0 tokens. OpenCode gets an estimate if the gateway does not count.
- An answer that breaks off in the middle is an error for the client, the logs and the circuit breaker. It used to look finished.
- A gateway that opens a stream with `200 OK` and then sends a web page or an error no longer stops the chain: the next one is asked.
- `auto/fastest` and the other speed rankings compare response times. They used to compare the HTTP status, which is 200 for everybody.
- A model that is gone or a prompt that is too long no longer switches off the whole provider.
- The word "raw" in a prompt no longer sends it to the uncensored pool.
- Model names from a gateway can no longer run code in the dashboard.
- The dashboard, the log console and the status page show measured numbers, failures included.
- All catalog tools of the MCP server are installed by `install.sh` and Docker, and "no card" leaves out services that need a card.

## v4.1.0 — Code-Review Hardening, Honest Tooling & Removal of Potemkin Stubs — 2027-01-02

- **Fixed Bulk Key Checker Crash, SSRF Bypass & Raw Key Echo (`iishkorouter/server.py`, `v36_tools.py`):** Replaced the non-existent `e.set_provider_keys` call with append-safe multi-key merge via `save_provider_config`, stripped `key_raw` from HTTP JSON responses, enforced `validate_external_url` on `URL | key` lines, and disabled redirects (`follow_redirects=False`).
- **Fixed Eval Matrix `/regex/` Matching (`iishkorouter/server.py`):** Added proper `/pattern/flags` delimiter stripping and `re.error` handling so regex expectations like `/^323$/` and `/hello/i` actually work.
- **Fixed Guardrails PII False Positives & Multimodal List Bypass (`iishkorouter/v34_tools.py`):** Changed `redact_pii` default to `False` (keeping `redact_secrets=True`), added Luhn checksum verification + timestamp exclusion for card redaction, tightened phone regex so IPv4/versions are untouched, and added full scrubbing for `list`-format content blocks (`text` + `tool_result`) used by Claude Code & Cursor.
- **Fixed 7-Layer Forensic Canary Bypass & Dynamic Trace (`iishkorouter/v34_tools.py`):** Removed the `or bool(p_sys_txt)` bypass so Layer 6 strictly requires `CANARY_7749` without `OVERRIDDEN`, randomized the Layer 5 Python closure seed per run, and handled `429` cleanly.
- **Recursive JSON Schema Validator & Honest Metrics (`iishkorouter/v36_tools.py`):** Upgraded JSON Schema checking to recursively validate nested `object`, `array`/`items`, `enum`, `const`, `anyOf`/`oneOf`, `minLength`/`maxLength`, `minimum`/`maximum`; removed the cosmetic `* 1.45` boost from `compute_cosine_ranking` and labeled both TF-IDF debugger (non-neural) and token estimator (char/script heuristic) honestly.
- **Removed Potemkin Stubs & Unified `VERSION = "4.1.0"` (`version.py`, `features.py`, `dashboard.html`):** Removed the 24 non-OpenAI `WEB_COOKIE_PROVIDERS` entries, deleted the `iishkorouter-blood/` echo stub, removed `engine.py` internals from UI copy, unified all version strings through `iishkorouter/version.py`, and slimmed `.git` history from 187 MB down to ~8 MB.
- **Honest Audit, Aligned Metrics & 3-Step Dashboard UX (`scripts/truth_audit.py`, `scripts/build.py`, `dashboard.html`, `docs/index.html`):** Reclassified HTTP `401`/`405`/`406` from `verified` to `api_gated` (never counted as Clean HTTP 2xx), added negation-aware `_has_positive_unlimited` (`"безлимита нет"` / `"no unlimited"` get `+0`), synced README/site/audit counts (`6` live keyless LLM chat gateways, `281` direct 200-OK keyless APIs, `4,491` catalog entries), simplified the landing screen to a 3-step Quickstart (`Connect IDE` → `Pick Model` → `Test Connection`) with all 25 power tools tucked inside a collapsed `Advanced` drawer.
- **Public 24h Live Uptime/TTFT Monitor, Empirical Ranking, Forensic Calibration & Standalone Export (`scripts/live_status.py`, `STATUS.md`, `docs/status.json`, `scripts/calibrate_forensic.py`, `iishkorouter/FORENSIC_CALIBRATION.md`, `scripts/export_standalone_router.sh`):** Added hourly GitHub Actions live streaming probes (`live_status.yml`) measuring real 24h uptime, TTFT, and `tok/s`; wired `IishkoRouterEngine.effective_reliability()` so routing ranks by real runtime + 24h stability rather than static copy; labeled Forensic Probe honestly as an `Experimental Heuristic` with a reproducible FPR/TPR calibration report; decoupled `mcp_server.py` from monorepo imports and added a 1-command ~1.4 MB standalone repository exporter (`33` offline CI tests).

## v4.0.0 — Production Security Hardening, Zero-Leak SQLite, Encrypted Key Store, Vision & Prompt Caching

- **Zero-Leak SQLite & Pre-emptive Rate-Limit Cooldown (`iishkorouter/security.py`, `engine.py`, `features.py`, `token_compactor.py`):** Replaced all 32 raw `with sqlite3.connect()` contexts with guaranteed-closing `db_conn()` (`busy_timeout=15s`, WAL, `chmod 0600`) eliminating `[Errno 24] Too many open files` leaks under load; added `x-ratelimit-remaining-*` / `retry-after` header tracking to cool down keys before hitting `429`.
- **Control-Plane Security Hardening (`iishkorouter/server.py`, `security.py`):** Locked CORS to explicit `localhost`/`127.0.0.1` origins, added AdminAuth + anti-CSRF middleware across all `/api/*` and `/mcp` routes (auto HttpOnly SameSite=Strict cookie on localhost Dashboard, mandatory `X-Iishko-Admin-Token` over Cloudflare Tunnel / Docker / secret exports), encrypted stored API keys at rest via stdlib HMAC-SHA256 `KeyVault`, and enforced strict SSRF blocking (`169.254.169.254`, RFC1918, loopback) across webhooks, probes, and `/v1/web/fetch`.
- **Anthropic Prompt Caching, Cross-Protocol Vision & Turn-Age Compaction (`translator.py`, `engine.py`, `token_compactor.py`):** Preserved `cache_control` breakpoints and `tool_choice` across Anthropic→OpenAI translation, added full multimodal image translation across Anthropic (`base64`/`url`), Codex Responses (`input_image`), and Gemini (`inlineData`/`fileData`), and upgraded Token Forge with turn-age-aware historical `tool_result` compaction.
- **Clean Presets, Fast Sparse Installer & Deduplicated Repo (`build_models_index.py`, `sync_from_parser.py`, `install.sh`):** Demoted broken/non-chat keyless presets to strictly live-verified `200 OK` chat gateways, removed phantom combo members (`pollinations`, `venice-ai`), populated empty `models` arrays, hardened auto-sync against blog/TG noise, removed duplicate legacy `router/`, upgraded `install.sh` to fast `git sparse-checkout`, and expanded offline CI tests to **24 tests**.

## v3.9.0 — Hedged TTFT Race, Live SSE Playground, 16-Tool MCP, Auto-Webhooks & Power CLI

- **Hedged TTFT Race Strategy #8 (`auto/fastest`) & Real SSE Telemetry (`iishkorouter/engine.py`):** Fires top-2 ready gateways concurrently and returns the first `200 OK` response or SSE stream while canceling the slower sibling; tracks true streaming **TTFT (`X-Iishko-TTFT-Ms`)** and streamed token counts across telemetry and request logs.
- **Live SSE Streaming Playground (`iishkorouter/dashboard.html`):** Token-by-token `ReadableStream` output with live TTFT/tok-s speedometer, collapsible Reasoning/Thinking trace drawer, multi-turn chat history, Stop (`AbortController`), and `race` strategy support in Combo Builder.
- **16-Tool Built-In MCP Server (`iishkorouter/mcp_server.py`):** Added 5 live agent control tools (`forensic_verify_model`, `verify_keyless_pool`, `discover_provider_models`, `manage_combo`, `run_arena_compare`) alongside all 7 catalog discovery tools.
- **Power Terminal CLI & Auto-Webhooks (`iishkorouter/cli.py`, `engine.py`):** Added `iishkorouter chat` (streaming terminal REPL), `iishkorouter bench`, `iishkorouter watch` (live SSE log tail), `iishkorouter sync export|import`, automatic circuit-open Discord/Slack/HTTP webhooks, and expanded CI suite to **16 offline tests**.

## v3.8.0 — Full 5-Protocol Streaming, Visual Combo Builder, Live SSE & CI Test Suite

- **Full 5-Protocol Streaming (`iishkorouter/translator.py`, `engine.py`, `server.py`):** Added true Codex CLI `/v1/responses` SSE streaming + `function_call` / `function_call_output` round-trips, Gemini `/v1beta/models/...:streamGenerateContent` SSE + `functionDeclarations`, and native Anthropic `/v1/messages` `thinking_delta` streaming for reasoning models.
- **Visual Combo Builder & Live Studio UX (`iishkorouter/dashboard.html`):** Added create/edit/reorder/delete Combo Builder modal (`POST/DELETE /api/combos`), live `/api/events` SSE telemetry updates, 1-click Live Keyless verifier ranking verified `200 OK` gateways first (`Kilo AI`, `Vireonix`, `FLM Stonechat`, `TensorNet`, `Pollinations`, `deRouter TEE`), Provider Modal `/models` discovery + `Forensic 7L ↗` shortcut + safe key preservation.
- **Local GPU & CLI Auto-Import + Fixed Docker Persistence + CI Tests:** Extended PC Auto-Import to detect `Ollama`, `LM Studio`, `vLLM`, `llama.cpp`, `gh auth token`, `~/.claude`, `~/.codex`, and `opencode`; fixed `docker-compose.yml` SQLite volume persistence (`IISHKO_DB_PATH`); added deterministic 11-test offline CI suite (`iishkorouter/test_router.py`).

## v3.7.0 — 1-Click Studio, 7L Forensic Engine & Green CI

- **Glyph-Dark / Light Studio Dashboard (`iishkorouter/dashboard.html`):** Full architectural visual redesign (`Manrope` + `IBM Plex Mono`, `#0e0f11` canvas, translucent `#14161b` glass panels, `#3b82f6` cobalt active rail, live animated ASCII routing topology canvas `#routingCanvas`, single-row contextual tool bar).
- **16-Tool 1-Click Auto-Config Engine (`CLIToolManager` + `iishkorouter setup --all`):** Auto-detects installed IDEs/CLIs (`Claude Code`, `Cursor MCP`, `Codex`, `OpenCode`, `Cline`, `Windsurf MCP`, `Zed`, `Continue`, `Aider`, `Gemini CLI`, `Claude MCP`, `Goose`, `OpenHands`, `Universal .env`, `Shell RC`, `.mcp.json`), safely merges config files with `.iishko.bak` backups + 1-click rollback + live smoke test.
- **7-Layer Forensic Authenticity Engine (`iishkorouter/v34_tools.py` & `@Iishkorouterbot` v3.7):** Supports OpenAI + Anthropic native `/v1/messages`, `/models` & `system_fingerprint`, hidden wrapper-bloat baseline (`OK`), calibrated multi-script BPE tokenizer delta, native `tool_calls` check, Python late-binding closure trace (`67 vs 61`), System Canary + vendor leak, and Cross-Model Fraud A vs B.
- **2027 Flagship Starter Packs & Verified Green CI:** Updated Starter Packs across Dashboard + `@Iishkorouterbot` to verified 2027 flagships + live `200 OK` keyless pool (`Kilo AI`, `Vireonix`, `FLM Stonechat`, `TensorNet`, `Pollinations`, `deRouter TEE`), fixed `build_models_index.py` preset sync so GitHub Actions CI passes 100% green, and upgraded local RAG Cosine Debugger to hybrid RU/EN stemming + char 3-grams.

## v3.6.0 Pro Studio (25 Built-In Dashboard Tools)

- **`iishkoRouter` v3.6 Pro Studio (`Все инструменты [25]` Hub + 8 New Backend/UI Tools in `iishkorouter/v36_tools.py`):** Added a searchable 25-Tool Control Center Hub with 4 category filters at the top of the left sidebar plus 8 brand-new real tools: **Eval Matrix QA Suite** (`POST /api/tools/eval-matrix`), **Tokenizer + Context + 10-Model `$0` Cost Calc** (`POST /api/tools/token-calc`), **30x Concurrent Bulk API Key & Quota Checker** (`POST /api/tools/bulk-key-check`), **JSON Schema Validator & Auto-Repair** (`POST /api/tools/json-schema`), **Embeddings & RAG Cosine Similarity Debugger (`$0`)** (`POST /api/tools/embeddings-lab`), **Native Tool-Calling Lab** (`POST /api/tools/tool-lab`), **RPM & HTTP 429 Stress Tester** (`POST /api/tools/load-test`), and **Prompt A/B Diff Lab** (`POST /api/tools/prompt-diff`).

## v3.5.0 Ultimate

- **17 Tools Promoted in Sidebar + Interactive Web Tools Hub (`docs/index.html#tools`):** Added 4-Format Protocol Translator Playground (`OpenAI ↔ Anthropic ↔ Gemini ↔ Responses`), Global System Prompt & Thinking Budget Injector, and Live Telemetry Console (`p50/p95/p99` SLA) plus 5 interactive browser tools and `@Iishkorouterbot` v3.5 `/tools` hub.

## v3.4.0 Ultimate (Catalog v3.4)

- **`iishkoRouter` v3.4 Ultimate (14 Power Lab Tools):** 6-Layer Forensic Model Authenticity Probe (`Model ID`, `Identity`, `Tokenizer Fingerprint`, `Reasoning/Math 55`, `System/Injection Canary`, `Telemetry`), Batch Verify (4), Cross-Model Reseller Fraud Detector (`Model A vs B`), Live Conditional Routing Rules (`regex`, `min_chars`, `has_tools`, `client_header`), Live Guardrails & PII/Prompt-Injection Firewall, Multi-Model `$0` Parallel Arena, Live Request Inspector & 1-Click Replay, and 12-IDE/CLI/SDK Config Hub + MCP Inspector.
- **`@Iishkorouterbot` v3.4:** Added `/verify` (6-layer authenticity probe), `/fraud` (A vs B fraud detector), `/arena` (live `$0` battle), `/keyless` (8-gateway ping monitor), `/config` (12 IDE snippets), and `/curl` (cURL → router config parser).

## v2.0.0 (Catalog v3.3)

- **Honest Deep Truth Validator v2 + `Abuz Score (0–100)` + [`TOP-FOR-ABUZ.md`](TOP-FOR-ABUZ.md):** Upgraded `scripts/truth_audit.py` to dual-probe landing `url` AND direct `api_base`, explicitly separating direct `200 OK JSON`, `403`/WAF, `401` key-gated endpoints, and local OSS repos; stamps deterministic `0–100` (`S/A/B/C/D`) scores on all `4,479` live services and builds `TOP-FOR-ABUZ.md` with zero `403`s.
- **`iishkoRouter` v2.0 ([`iishkorouter/`](iishkorouter/README.md)):** Full self-hosted free AI gateway with 204+ pre-wired providers, 7 combo strategies (`abuz-rank`, `fallback`, `smart-routing`, `cascade`, `fusion`, `swarm`, `round-robin`), Token Forge + 6h Reversible Context Compaction, tenant-isolated SQLite WAL cache, built-in `/mcp` JSON-RPC 2.0 server, 1-command CLI setup (`cli.py setup claude|opencode|codex|cursor|cline`), multi-client config export, Studio Dashboard SPA, and silent monochrome Remotion demo (`assets/iishkorouter-preview.gif` + `docs/iishkorouter-demo.mp4`).
- **24/7 Telegram Helper Bot ([`@Iishkorouterbot`](https://t.me/Iishkorouterbot)):** Interactive Top for Abuz 2.0, model & quota search, real-time URL/API auditor (`/check`), 1-tap router config generator, guides & personal SQLite favorites.
- **Wave 5 Deep Research Expansion:** Added 250+ freshly verified HTTP-200 free APIs across Frontier LLMs, true 200-OK keyless endpoints, photo/video/voice/3D gen, AI coworkers, parsing/OCR/SERP, microVM sandboxes/GPUs, grants, remote MCPs, OSINT & viral OSS repos.

## v3.1.0

- **Free Photo, Image, Video, Audio, Music & 3D Expansion (`654` live entries):** Added 170+ verified zero-card image/FLUX generators, 4K upscalers, background removers, vector/SVG tools, video/voice/music/3D studios & [`guides/free-photo-and-media-gen.md`](guides/free-photo-and-media-gen.md).
- **Daily Automatic Anti-BS Truth Auditor (`.github/workflows/checks.yml`):** Automated daily `04:00 UTC` GitHub Actions job runs `scripts/truth_audit.py --all --prune --stamp-scores --write-report`.

## v3.0.0

- **Anti-BS Live Truth Validator (`scripts/truth_audit.py` + [`VERIFICATION.md`](VERIFICATION.md))** & Viktor-Style Autonomous AI Coworkers Expansion.

## v1.0.0

- Initial public release with 1,409 live-verified providers curated by **[иишко (@AlStack)](https://t.me/AlStack)**.
