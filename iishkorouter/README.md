<div align="center">

<a href="https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/demo.html">
  <img alt="iishkoRouter v3.9 — Glyph-Dark Studio · Hedged TTFT Race · 5 Streaming Protocols · 16 MCP Tools · 16 1-Click Auto-Configs · 25 Built-In Tools" src="../assets/iishkorouter-preview.gif" width="100%">
</a>

<sub>▶ <a href="https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/demo.html"><b>Watch HD MP4 (1920×1080, silent)</b></a> &nbsp;·&nbsp; <a href="../iishkorouter-blood/README.md"><b>🩸 Native Blood 0.0.30 (651 KB)</b></a> &nbsp;·&nbsp; <a href="https://t.me/Iishkorouterbot"><b>🤖 @Iishkorouterbot</b></a> &nbsp;·&nbsp; <a href="https://t.me/iishkoai"><b>✨ @iishkoai (Free in TG)</b></a> &nbsp;·&nbsp; <a href="https://t.me/AlStack"><b>@AlStack</b></a></sub>

</div>

# ⚡ iishkoRouter v3.9 — 1-Click Studio & Free AI Gateway (`@AlStack`)

Production-hardened self-hosted AI gateway featuring **8 routing strategies** (including **`auto/fastest` Hedged TTFT Race** — fires top-2 healthy gateways in parallel and returns the first `200 OK` response/stream while canceling the slower sibling), **5 full streaming protocols** (`OpenAI /v1/chat/completions`, `Anthropic /v1/messages` with native `thinking_delta`, `Codex CLI /v1/responses` SSE + tool calling, `Gemini /v1beta/:streamGenerateContent` SSE + `functionDeclarations`, and **16-tool MCP Server `/mcp`**), real **SSE TTFT & token telemetry** + **automatic circuit-open webhook alerts**, **Live SSE Streaming Playground** (real-time TTFT/tok-s clock, thinking trace drawer, multi-turn memory, Stop button), **Visual Combo Builder**, **16-Tool 1-Click IDE/CLI Auto-Config** (`.iishko.bak` backups + rollback), **Local GPU & CLI Auto-Import** (`Ollama`, `LM Studio`, `vLLM`, `llama.cpp`, `gh auth token`), **Power Terminal CLI** (`chat` REPL, `bench`, `watch`, `sync`), **16 offline CI tests**, and a **651 KB native Blood `0.0.30` binary** ([`iishkorouter-blood/`](../iishkorouter-blood/README.md)).

Point **Claude Code, Cursor, Codex CLI, OpenCode, Cline, Windsurf, Zed, Continue, Aider, Gemini CLI, Goose, OpenHands, or any MCP/OpenAI/Gemini agent** to **`http://127.0.0.1:20128`** in **1 click** and route **2027 flagship models** (`Claude Opus 5.6`, `Sonnet 5.6`, `GPT-6.3 Astra`, `Gemini 4 Carbon`, `DeepSeek V4.1 Pro`, `Kimi K3.1 Pro`, `GLM-5.4`, `Venice Uncensored 1.2`) at `$0.00`.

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

### Option D — Python Local / Windows / Native Blood `0.0.30` (`651 KB` ELF)
```bash
pip install -r iishkorouter/requirements.txt
python3 iishkorouter/server.py --host 127.0.0.1 --port 20128
python3 -m unittest iishkorouter/test_router.py -v   # 16-test offline protocol, race & MCP suite
# Native Blood 0.0.30: cd iishkorouter-blood && blood build --release -o ./iishkorouter_blood
```

Open **`http://127.0.0.1:20128/`** — **`auto/fastest`**, **`auto/keyless`**, **`auto/smart`**, **`auto/coding`**, and **`auto/uncensored`** work immediately with **zero API keys configured**.

## What's Inside `v3.9` (Hedged Race · 5 Streaming Protocols · 16 MCP Tools · Live SSE Playground · 25 Tools)

| Module | Capabilities |
|---|---|
| **Hedged TTFT Race (`auto/fastest`) & Real SSE Telemetry** | Strategy #8 (`race`) fires top-2 healthy gateways simultaneously and returns the fastest `200 OK` response or stream while canceling the slower sibling. Every SSE stream records true **TTFT (`X-Iishko-TTFT-Ms`)**, prompt/completion tokens, and triggers automatic **Discord/Slack/HTTP webhooks** if a circuit breaker trips `OPEN`. |
| **5 Full Streaming Protocols + 16-Tool MCP Server** | OpenAI `/v1/chat/completions`, Anthropic `/v1/messages` (native `thinking_delta` + `tool_use`), Codex `/v1/responses` SSE + `function_call`, Gemini `/v1beta/:streamGenerateContent` SSE + `functionDeclarations`, and **16-tool `/mcp` Server** (catalog search + `forensic_verify_model`, `verify_keyless_pool`, `discover_provider_models`, `manage_combo`, `run_arena_compare`). |
| **Live SSE Playground, Combo Builder & Studio UX** | Real-time token-by-token streaming Playground with live TTFT/tok-s badges, collapsible Thinking drawer, multi-turn history & Stop button; visual **Combo Builder** (`8` strategies); live `/api/events` SSE status; 1-click **Keyless Verifier**; Provider Modal `/models` discovery + safe key preservation + `Forensic 7L ↗`. |
| **16-Tool Auto-Config, Local GPU Auto-Import & Power CLI** | Auto-configures 16 IDEs/CLIs with `.iishko.bak` rollback; auto-imports `Ollama`, `LM Studio`, `vLLM`, `llama.cpp`, `gh auth token`, `.env`, `~/.claude`, `~/.codex`, `opencode`; terminal `chat`, `bench`, `watch`, `sync`, `verify`, `setup`. |
| **7-Layer Forensic Authenticity Engine & 25-Tool Hub** | OpenAI + Anthropic anti-spoof forensics (wrapper bloat, multi-script BPE delta, native `tool_calls`, closure `67 vs 61`, Canary, Fraud A vs B) + 30x Bulk Key Checker, Eval QA, Tokenizer/`$0` Calc, JSON Schema Auto-Repair, Hybrid RAG Cosine, RPM/429 Stress Tester, Guardrails PII Firewall, Telemetry (`p50/p95/p99`) & Replay Inspector. |

---

Built & curated by **[иишко (@AlStack)](https://t.me/AlStack)** · Helper Bot: **[@Iishkorouterbot](https://t.me/Iishkorouterbot)** · Zero-Setup Free TG Bot: **[@iishkoai](https://t.me/iishkoai)**
