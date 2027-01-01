<div align="center">

<a href="https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/demo.html">
  <img alt="iishkoRouter v3.4 Ultimate — Self-Hosted Free AI Gateway by @AlStack" src="../assets/iishkorouter-preview.gif" width="100%">
</a>

<sub>▶ <a href="https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/demo.html"><b>Watch HD MP4 (1920×1080, silent)</b></a> &nbsp;·&nbsp; <a href="../iishkorouter-blood/README.md"><b>🩸 Native Blood 0.0.30 (651 KB)</b></a> &nbsp;·&nbsp; <a href="https://t.me/Iishkorouterbot"><b>🤖 @Iishkorouterbot v3.4</b></a> &nbsp;·&nbsp; <a href="https://t.me/iishkoai"><b>✨ @iishkoai (Free in TG)</b></a> &nbsp;·&nbsp; <a href="https://t.me/AlStack"><b>@AlStack</b></a></sub>

</div>

# ⚡ iishkoRouter v3.5 Ultimate — Free AI Gateway (`@AlStack`)

Production-hardened self-hosted AI gateway unifying **312 pre-wired free gateways** (**24 Web-Cookie lanes** + **8 live-verified `200 OK` keyless `$0` providers** including uncensored `deRouter Gemma 4 31B Heretic TEE`), **all 4,491 live catalog APIs directly inside the dashboard**, **17 built-in tools promoted directly in the sidebar** (including **6-Layer Forensic Authenticity Probe + Fraud A vs B**, **4-Format Protocol Translator Playground**, **Global System Prompt & Thinking Budget Injector**, **Live Guardrails & PII Firewall**, **Multi-Model `$0` Arena**, **Live Request Inspector + p50/p95/p99 Telemetry Console**, **Conditional Routing Rules**, and **12-IDE Config Hub + MCP Inspector**), plus a **651 KB native Blood `0.0.30` edition** ([`iishkorouter-blood/`](../iishkorouter-blood/README.md)).

Point **Claude Code, Codex CLI, OpenCode, Cursor, Cline, Aider, Continue, Zed, Open WebUI, n8n, or any MCP/OpenAI/Gemini agent** to **`http://127.0.0.1:20128`** and route **2027 flagship models** (`Claude Opus 5.6`, `Sonnet 5.6`, `GPT-6.3 Astra`, `Gemini 4 Carbon`, `DeepSeek V4.1 Pro`, `Kimi K3.1 Pro`, `GLM-5.4`, `Venice Uncensored 1.2`) at `$0.00`.

## Production Deployment (1 Command)

### Option A — Docker Compose (with `catalog.json` + Live `HEALTHCHECK`)
```bash
docker compose -f iishkorouter/docker-compose.yml up -d
```

### Option B — Linux `systemd` 24/7 Service
```bash
sudo cp iishkorouter/iishkorouter.service /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now iishkorouter
```

### Option C — Python Local / Windows
```bash
pip install -r iishkorouter/requirements.txt
python3 iishkorouter/server.py --host 127.0.0.1 --port 20128
# Windows: double-click iishkorouter/start.bat
```

### Option D — Native Blood `0.0.30` Binary (`651 KB` stripped ELF)
```bash
cd iishkorouter-blood && blood check && blood test && blood build --release -o ./iishkorouter_blood
IISHKO_PORT=20129 ./iishkorouter_blood
```

Open the Studio UI at **`http://127.0.0.1:20128/`** — **`auto/keyless`**, **`auto/smart`**, **`auto/coding`**, and **`auto/uncensored`** all respond `200 OK` immediately out of the box with **zero API keys configured**.

## What's Inside `v3.5 Ultimate` (17 Built-In Tools)

| Module | Capabilities |
|---|---|
| **6-Layer Forensic Authenticity Probe + Fraud A vs B** | Catches fake wrappers & reseller model swaps in real time: 1) `Model ID Echo`, 2) zero-hint `Identity Forensics`, 3) `Tokenizer Input-Count Fingerprint`, 4) `Reasoning & Counting` (`55` / `strawberry=3`), 5) `System/Injection Canary`, 6) `Telemetry & Headers` (`tok/s`) → `0–100` score, **Batch Verify (4)**, **Cross-Model Fraud A vs B**, and 1-click **Quarantine**. |
| **Protocol Translator Playground (4 Formats)** | Real-time bidirectional JSON & tool-calling translation across **OpenAI Chat Completions ↔ Anthropic `/v1/messages` ↔ Gemini `/v1beta` ↔ OpenAI Responses API**, mapping `system`, `tools`/`input_schema`/`functionDeclarations`, and `thinking` budgets + ready `cURL` (`POST /api/tools/translate`). |
| **Global System Prompt & Thinking Budget Injector** | Live engine middleware (`GET/POST /api/prompt-policy`) enforcing a unified `system` prompt (`prepend/append/override`), forced output language (`RU/EN`), and `thinking_budget` (`passthrough/off/low/medium/high/custom`) across all IDE clients. |
| **Live Telemetry Console (`p50/p95/p99`) & Inspector** | SQLite ring buffer (`GET /api/inspector/requests`), 1-click **Replay** on any model/combo (`POST /api/inspector/replay`), plus live `p50 / p95 / p99` latency percentiles, per-provider SLA breakdown, and filterable log stream (`GET /api/tools/telemetry`). |
| **Live Guardrails & PII / Injection Firewall** | Live-enforced middleware (`GET/POST /api/guardrails`) redacting emails, phones, cards, API keys, JWTs, and blocking prompt-injection / jailbreak attempts before leaving localhost. |
| **Multi-Model `$0` Parallel Arena** | Run any prompt side-by-side across 2–4 providers/models in parallel (`POST /api/tools/arena`) with `FASTEST` badge, latency (`ms`), and `tok/s` comparison. |
| **Conditional Routing Rules + 7 Rotation Modes** | Live-enforced regex / `min_chars` / `has_tools` / `client_header` routing rules layered on top of 7 rotation modes + circuit breaker, auto-failover onto 8 live Keyless `$0` providers, and live **Failover Chain Simulator**. |
| **12-IDE / CLI / SDK Config Hub + MCP Inspector** | One-click configs for **Claude Code, Cursor, Cline, OpenCode, Codex CLI, Aider, Continue, Zed, Open WebUI, n8n, Python SDK, `.mcp.json`** + built-in **MCP JSON-RPC 2.0 Inspector** + interactive browser Tools Hub at [`docs/index.html#tools`](https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/#tools). |
| **5-Tab Connect Hub & `@Iishkorouterbot v3.5`** | Smart Paste, Paste cURL, Custom NewAPI, 24 Web-Cookies, 1-Click Ollama/LM Studio/vLLM/llama.cpp + 24/7 Telegram bot **`@Iishkorouterbot`** (`/tools`, `/verify`, `/fraud`, `/arena`, `/keyless`, `/config`, `/curl`, `/pack`). |

---

Built & curated by **[иишко (@AlStack)](https://t.me/AlStack)** · Helper Bot: **[@Iishkorouterbot](https://t.me/Iishkorouterbot)** · Zero-Setup Free TG Bot: **[@iishkoai](https://t.me/iishkoai)**
