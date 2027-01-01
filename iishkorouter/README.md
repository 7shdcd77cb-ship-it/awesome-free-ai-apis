<div align="center">

<a href="https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/demo.html">
  <img alt="iishkoRouter v3.8 — Glyph-Dark Studio · 5 Streaming Protocols · 16 1-Click Auto-Configs · 7L Forensic Checker · 25 Built-In Tools" src="../assets/iishkorouter-preview.gif" width="100%">
</a>

<sub>▶ <a href="https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/demo.html"><b>Watch HD MP4 (1920×1080, silent)</b></a> &nbsp;·&nbsp; <a href="../iishkorouter-blood/README.md"><b>🩸 Native Blood 0.0.30 (651 KB)</b></a> &nbsp;·&nbsp; <a href="https://t.me/Iishkorouterbot"><b>🤖 @Iishkorouterbot</b></a> &nbsp;·&nbsp; <a href="https://t.me/iishkoai"><b>✨ @iishkoai (Free in TG)</b></a> &nbsp;·&nbsp; <a href="https://t.me/AlStack"><b>@AlStack</b></a></sub>

</div>

# ⚡ iishkoRouter v3.8 — 1-Click Studio & Free AI Gateway (`@AlStack`)

Production-hardened self-hosted AI gateway featuring **5 full streaming protocols** (`OpenAI /v1/chat/completions`, `Anthropic /v1/messages` with native `thinking_delta` streaming, `Codex CLI /v1/responses` SSE + tool calling, `Gemini /v1beta/:streamGenerateContent` SSE + `functionDeclarations`, and `MCP /mcp` JSON-RPC 2.0), a **Glyph-Dark / Light Studio Dashboard** (live animated ASCII routing topology canvas, real-time `/api/events` SSE telemetry, visual **Combo Builder**, Provider Modal `/models` discovery + 1-click Live Keyless verifier), **16-Tool 1-Click Automatic Config Engine** (auto-detects installed IDEs/CLIs, merges safely with `.iishko.bak` backups + 1-click rollback + live smoke test), **Local GPU & CLI Auto-Import** (`Ollama`, `LM Studio`, `vLLM`, `llama.cpp`, `gh auth token`, `.env`, `~/.claude`, `~/.codex`, `opencode`), **7-Layer Forensic Authenticity Engine** (OpenAI + Anthropic), **312 pre-wired free gateways**, **25 built-in tools**, an **automated CI test suite (`test_router.py`)**, and a **651 KB native Blood `0.0.30` binary** ([`iishkorouter-blood/`](../iishkorouter-blood/README.md)).

Point **Claude Code, Cursor, Codex CLI, OpenCode, Cline, Windsurf, Zed, Continue, Aider, Gemini CLI, Goose, OpenHands, or any MCP/OpenAI/Gemini agent** to **`http://127.0.0.1:20128`** in **1 click** and route **2027 flagship models** (`Claude Opus 5.6`, `Sonnet 5.6`, `GPT-6.3 Astra`, `Gemini 4 Carbon`, `DeepSeek V4.1 Pro`, `Kimi K3.1 Pro`, `GLM-5.4`, `Venice Uncensored 1.2`) at `$0.00`.

## Quick Start & Production Deployment (1 Command)

### Option A — 1-Line Installer + Auto-Setup 16 IDEs
```bash
curl -fsSL https://raw.githubusercontent.com/7shdcd77cb-ship-it/awesome-free-ai-apis/main/iishkorouter/install.sh | bash
iishkorouter start --open
iishkorouter setup --all            # auto-detects & configures your IDEs/CLIs with .iishko.bak backup
iishkorouter verify https://api.kilo.ai/api/gateway kilo-auto/free   # 7-Layer Forensic Check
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
python3 -m unittest iishkorouter/test_router.py -v   # 11-test offline protocol & engine suite
# Native Blood 0.0.30: cd iishkorouter-blood && blood build --release -o ./iishkorouter_blood
```

Open **`http://127.0.0.1:20128/`** — **`auto/keyless`**, **`auto/smart`**, **`auto/coding`**, and **`auto/uncensored`** work immediately with **zero API keys configured**.

## What's Inside `v3.8` (5 Streaming Protocols · Combo Builder · 16 Auto-Configs · 7L Forensic · 25 Tools)

| Module | Capabilities |
|---|---|
| **5 Full Streaming Protocols** | OpenAI `/v1/chat/completions` SSE, Anthropic `/v1/messages` SSE (with native `thinking_delta` + `tool_use`), OpenAI Codex `/v1/responses` SSE + `function_call` round-trips, Gemini `/v1beta/models/...:streamGenerateContent` SSE + `functionDeclarations`, and built-in MCP Server (`/mcp`). |
| **Visual Combo Builder & Live Studio UX** | Create, edit, reorder hops, and delete custom combos right in the UI (`POST/DELETE /api/combos`), live `/api/events` SSE telemetry updates, 1-click **Live Keyless Verifier** (`Kilo AI`, `Vireonix`, `FLM Stonechat`, `TensorNet`, `Pollinations`, `deRouter TEE` ranked first), Provider Modal `/models` discovery + safe key preservation + `Forensic 7L ↗` shortcut. |
| **16-Tool 1-Click Auto-Config & Local GPU Auto-Import** | Auto-detects 16 IDEs/CLIs (`Claude Code`, `Cursor MCP`, `Codex CLI`, `OpenCode`, `Cline`, `Windsurf MCP`, `Zed`, `Continue`, `Aider`, `Gemini CLI`, `Claude MCP`, `Goose`, `OpenHands`, `.env`, `Shell RC`, `.mcp.json`) with `.iishko.bak` backups + 1-click Rollback. Auto-imports local keys (`gh auth token`, `.env`, CLI configs) and local GPU engines (`Ollama :11434`, `LM Studio :1234`, `vLLM :8000`, `llama.cpp :8080`). |
| **7-Layer Forensic Authenticity Engine (OpenAI + Anthropic)** | Real anti-spoof forensics: 1) `/models` catalog + wire ID + `system_fingerprint`, 2) **Hidden Wrapper Bloat** baseline, 3) **Calibrated Multi-Script BPE Delta**, 4) **Native `tool_calls`** check, 5) **Python Late-Binding Closure Trace (`67` vs `61`)**, 6) **System Canary + Vendor Leak**, 7) **Speed Plausibility Anomaly** + **Cross-Model Fraud A vs B** + **Quarantine**. |
| **25-Tool Control Center Hub (`Инструменты [25]`)** | 30x Bulk API Key & Quota Checker, Eval Matrix QA, Tokenizer & 10-Model `$0` Cost Calc, JSON Schema Auto-Repair, Hybrid Stem + 3-gram RAG Cosine Debugger (`$0`), Tool-Calling Lab, RPM/429 Stress Tester, Prompt A/B Diff, 4-Format Protocol Translator, Global System Prompt & Thinking Budget Injector, Guardrails PII Firewall, Multi-Model `$0` Arena, Telemetry (`p50/p95/p99`) & Replay Inspector. |

---

Built & curated by **[иишко (@AlStack)](https://t.me/AlStack)** · Helper Bot: **[@Iishkorouterbot](https://t.me/Iishkorouterbot)** · Zero-Setup Free TG Bot: **[@iishkoai](https://t.me/iishkoai)**
