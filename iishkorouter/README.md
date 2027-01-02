<div align="center">

<a href="https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/demo.html">
  <img alt="iishkoRouter v4.1 — Hardened Self-Hosted Free AI Gateway · 5 Streaming Protocols · 16 MCP Tools · 16 1-Click Auto-Configs · Studio UI" src="../assets/iishkorouter-preview.gif" width="100%">
</a>

<sub>▶ <a href="https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/demo.html"><b>Watch HD MP4 (1920×1080, silent)</b></a> &nbsp;·&nbsp; <a href="https://t.me/Iishkorouterbot"><b>🤖 @Iishkorouterbot</b></a> &nbsp;·&nbsp; <a href="https://t.me/iishkoai"><b>✨ @iishkoai (Free in TG)</b></a> &nbsp;·&nbsp; <a href="https://t.me/AlStack"><b>@AlStack</b></a></sub>

</div>

# ⚡ iishkoRouter v4.1 — Hardened Self-Hosted Free AI Gateway (`@AlStack`)

Self-hosted local AI gateway (`http://127.0.0.1:20128`) featuring **8 routing strategies** (including **`auto/fastest` Hedged TTFT Race** — fires top-2 healthy gateways in parallel and returns the first `200 OK` response/stream while canceling the slower sibling), **5 streaming protocols** (`OpenAI /v1/chat/completions`, `Anthropic /v1/messages` with native `thinking_delta`, `cache_control` prompt caching & vision, `Codex CLI /v1/responses` SSE + tool calling, `Gemini /v1beta/:streamGenerateContent` SSE + `functionDeclarations`, and **16-tool MCP Server `/mcp`**), **zero-leak SQLite WAL persistence**, **localhost-locked CORS + anti-CSRF admin auth + SSRF guards**, **pre-emptive `Retry-After` / `x-ratelimit-*` cooldowns**, **16-Tool 1-Click IDE/CLI Auto-Config** (`.iishko.bak` backups + rollback), **Local GPU & CLI Auto-Import** (`Ollama`, `LM Studio`, `vLLM`, `llama.cpp`, `gh auth token`), and a **30-test offline CI suite**.

> **Honest provider split:** Out of the pre-wired API-compatible providers in `presets.json`, **6 gateways work immediately with zero keys (`auto/keyless`)** (`Kilo AI`, `Vireonix`, `FLM Stonechat`, `TensorNet`, `Pollinations`, `deRouter TEE`). All other entries (`OpenRouter`, `Groq`, `NVIDIA NIM`, `Google AI Studio`, `Cerebras`, `Mistral`, etc.) are ready-to-wire presets where you bring your own free API keys (BYOK) for multi-key rotation and automatic failover. Non-OpenAI browser web-cookie stubs were removed in `v4.1`.

Point **Claude Code, Cursor, Codex CLI, OpenCode, Cline, Windsurf, Zed, Continue, Aider, Gemini CLI, Goose, OpenHands, or any MCP/OpenAI/Gemini agent** to **`http://127.0.0.1:20128`** in **1 click**.

## Quick Start & Power CLI (1 Command)

### Option A — 1-Line Installer + Power Terminal CLI
```bash
curl -fsSL https://raw.githubusercontent.com/7shdcd77cb-ship-it/awesome-free-ai-apis/main/iishkorouter/install.sh | bash
iishkorouter start --open            # Launch Studio Dashboard + 5-protocol gateway
iishkorouter setup --all             # Auto-detect & configure 16 IDEs/CLIs with .iishko.bak backups
iishkorouter chat --model auto/fastest   # Interactive live SSE terminal chat REPL
iishkorouter bench                   # Parallel latency benchmark across $0 keyless gateways
iishkorouter watch                   # Real-time tail of /api/events SSE telemetry stream
iishkorouter verify https://api.kilo.ai/api/gateway kilo-auto/free   # 7-Layer Forensic Check
iishkorouter sync export backup.json # Export combos, aliases, settings & budgets
```

### Option B — Docker Compose (Persistent SQLite State + Live `HEALTHCHECK`)
```bash
docker compose -f iishkorouter/docker-compose.yml up -d
```

### Option C — Linux `systemd` 24/7 Service
```bash
sudo cp iishkorouter/iishkorouter.service /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now iishkorouter
```

### Option D — Python Local / Windows
```bash
pip install -r iishkorouter/requirements.txt
python3 iishkorouter/server.py --host 127.0.0.1 --port 20128
python3 -m unittest iishkorouter/test_router.py -v   # 33-test offline protocol, security & empirical reliability suite
```

Open **`http://127.0.0.1:20128/`** — **`auto/fastest`**, **`auto/keyless`**, **`auto/smart`**, **`auto/coding`**, and **`auto/uncensored`** work immediately via the verified keyless pool (ranked by empirical 24h uptime & TTFT from `status.json`), and scale cleanly as you drop in your free BYOK keys. See [`FORENSIC_CALIBRATION.md`](FORENSIC_CALIBRATION.md) for the honest empirical calibration & false-positive analysis of the experimental 7-Layer Forensic Probe.

## What's Inside `v4.1`

| Module | Capabilities |
|---|---|
| **Hedged TTFT Race (`auto/fastest`) & Pre-Emptive Failover** | Strategy #8 (`race`) fires top-2 healthy gateways simultaneously and returns the fastest `200 OK` response/stream while canceling the slower sibling. Parses upstream `Retry-After` and `x-ratelimit-remaining-*` headers to proactively switch keys/providers before hitting `429`. |
| **5 Streaming Protocols + Prompt Caching & Vision** | OpenAI `/v1/chat/completions`, Anthropic `/v1/messages` (native `thinking_delta`, `tool_use`, `cache_control` preservation & image blocks), Codex `/v1/responses` SSE + `function_call`, Gemini `/v1beta/:streamGenerateContent` SSE + `functionDeclarations`, and **16-tool `/mcp` Server**. |
| **Security & Reliability Hardening** | Localhost-locked CORS, SameSite-Strict admin token + anti-CSRF middleware on control-plane routes, SSRF URL validation (blocks loopback/private/metadata IPs & redirects), deterministic `closing()` SQLite connections (zero FD leaks), and at-rest key encryption (`security.py` — protects against accidental DB dumps/copies; set `IISHKO_VAULT_KEY` env var to keep the key off disk). |
| **16-Tool Auto-Config, Local GPU Auto-Import & Power CLI** | Auto-configures 16 IDEs/CLIs with `.iishko.bak` rollback; auto-imports `Ollama`, `LM Studio`, `vLLM`, `llama.cpp`, `gh auth token`, `.env`, `~/.claude`, `~/.codex`, `opencode`; terminal `chat`, `bench`, `watch`, `sync`, `verify`, `setup`. |
| **Studio Tools & 7-Layer Forensic Probe** | OpenAI + Anthropic 7-Layer Forensic Probe (wire echo, wrapper bloat, usage-delta sanity, native `tool_calls`, dynamic randomized Python closure trace, strict `CANARY_7749` system-role test, speed/headers + Fraud A vs B), SSRF-guarded 30x Bulk Key Checker (append-safe auto-import, masked output), `/regex/` Eval Matrix, Heuristic Token & Cost Estimator (char/script ratios), Recursive JSON Schema Validator & Auto-Repair, Lexical TF-IDF Debugger (`$0`, non-neural), Secret Firewall + optional Luhn-verified PII redaction (supports both string & multimodal list messages). |

---

Built & curated by **[иишко (@AlStack)](https://t.me/AlStack)** · Helper Bot: **[@Iishkorouterbot](https://t.me/Iishkorouterbot)** · Zero-Setup Free TG Bot: **[@iishkoai](https://t.me/iishkoai)**
