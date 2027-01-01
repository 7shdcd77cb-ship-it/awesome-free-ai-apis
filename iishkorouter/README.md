<div align="center">

<a href="https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/demo.html">
  <img alt="iishkoRouter v3.4 Ultimate — Self-Hosted Free AI Gateway by @AlStack" src="../assets/iishkorouter-preview.gif" width="100%">
</a>

<sub>▶ <a href="https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/demo.html"><b>Watch HD MP4 (1920×1080, silent)</b></a> &nbsp;·&nbsp; <a href="../iishkorouter-blood/README.md"><b>🩸 Native Blood 0.0.30 (651 KB)</b></a> &nbsp;·&nbsp; <a href="https://t.me/Iishkorouterbot"><b>🤖 @Iishkorouterbot v3.4</b></a> &nbsp;·&nbsp; <a href="https://t.me/iishkoai"><b>✨ @iishkoai (Free in TG)</b></a> &nbsp;·&nbsp; <a href="https://t.me/AlStack"><b>@AlStack</b></a></sub>

</div>

# ⚡ iishkoRouter v3.4 Ultimate — Free AI Gateway (`@AlStack`)

Production-hardened self-hosted AI gateway unifying **312 pre-wired free gateways** (**24 Web-Cookie lanes** + **8 live-verified `200 OK` keyless `$0` providers** including uncensored `deRouter Gemma 4 31B Heretic TEE`), **all 4,491 live catalog APIs directly inside the dashboard**, **6-Layer Forensic Model Authenticity Probe + Reseller Fraud A vs B Detector**, **7 Rotation & Conditional Routing Rules**, **Live Guardrails & PII/Prompt-Injection Firewall**, **Multi-Model `$0` Parallel Arena**, **Live Request Inspector & 1-Click Replay**, **12-Ecosystem IDE/CLI/SDK Config Hub + MCP Inspector**, **10 UI languages**, **14 Power Lab tools**, and a **651 KB native Blood `0.0.30` edition** ([`iishkorouter-blood/`](../iishkorouter-blood/README.md)).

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

## What's Inside `v3.4 Ultimate`

| Module | Capabilities |
|---|---|
| **6-Layer Forensic Authenticity Probe + Fraud A vs B** | Catches fake wrappers & reseller model swaps in real time: 1) `Model ID Echo`, 2) zero-hint `Identity Forensics`, 3) `Tokenizer Input-Count Fingerprint`, 4) `Reasoning & Counting` (`55` / `strawberry=3`), 5) `System/Injection Canary`, 6) `Telemetry & Headers` (`tok/s`) → `0–100` score, **Batch Verify (4)**, **Cross-Model Fraud A vs B**, and 1-click **Quarantine** (`/api/tools/authenticity-probe`, `/api/tools/cross-model-fraud`). |
| **Conditional Routing Rules + 7 Rotation Modes** | Live-enforced regex / `min_chars` / `has_tools` / `client_header` routing rules (`GET/POST /api/routing-rules`) layered on top of 7 strategies (`priority-fallback`, `round-robin`, `least-latency`, `weighted-abuz`, `hedged-race`, `sticky-session`, `conditional-rules`) + key rotation, circuit breaker, auto-failover onto 8 live Keyless `$0` providers, and live **Failover Chain Simulator**. |
| **Live Guardrails & PII / Injection Firewall** | Live-enforced middleware (`GET/POST /api/guardrails`) that redacts emails, phones, cards, API keys, JWTs, and blocks prompt-injection / jailbreak patterns before prompts leave localhost — plus interactive sandbox tester (`/api/tools/guardrails-test`). |
| **Multi-Model `$0` Parallel Arena** | Run any prompt side-by-side across 2–4 providers/models in parallel (`POST /api/tools/arena`) with `FASTEST` badge, latency (`ms`), and `tok/s` comparison. |
| **Live Request Inspector & 1-Click Replay** | SQLite ring buffer recording live traffic by default (`GET /api/inspector/requests`) + 1-click **Replay** of any historical prompt against a different model or combo (`POST /api/inspector/replay`). |
| **12-IDE / CLI / SDK Config Hub + MCP Inspector** | One-click ready configs (`GET /api/tools/config-snippets`) for **Claude Code, Cursor, Cline, OpenCode, Codex CLI, Aider, Continue, Zed, Open WebUI, n8n, Python SDK, and `.mcp.json`** + built-in **MCP JSON-RPC 2.0 Inspector** (`/api/tools/mcp-test`). |
| **5-Tab Connect Hub & 8 Live Keyless `$0` Pool** | Smart Paste, Paste cURL (`/api/connect/curl`), Custom NewAPI/URL, 24 Web-Cookies, 1-Click Local Engines (`Ollama / LM Studio / vLLM / llama.cpp`) + 8 live `200 OK` keyless gateways (`free-ai-api`, `kilo-ai-gateway`, `derouter`, `apisfreellm`, `freeapiai`, `flm-stonechat`, `vireonix`, `tensornet-app`). |
| **4,491 APIs Inside Dashboard + 14 Power Lab Tools** | Full searchable catalog with real brand logos, 7 sort orders, 10-language crisp `Inter` UI (`RU / EN / UK / 中文 / ES / DE / FR / 日本語 / 한국어 / PT`), plus **RTK Token Saver**, **Endpoint Prober**, **Quotas & SQLite Cache**, **Prompt Library**, **Webhooks / Prometheus `/metrics`**, and **Prod Live Health Sweep**. |
| **5 Native Protocols + `@Iishkorouterbot v3.4`** | OpenAI `/v1/chat/completions`, Anthropic `/v1/messages` & `/count_tokens`, OpenAI `/v1/responses`, Gemini `/v1beta`, Built-in MCP (`POST /mcp`), plus 24/7 Telegram companion **`@Iishkorouterbot`** (`/verify`, `/fraud`, `/arena`, `/keyless`, `/config`, `/curl`, `/pack`). |

---

Built & curated by **[иишко (@AlStack)](https://t.me/AlStack)** · Helper Bot: **[@Iishkorouterbot](https://t.me/Iishkorouterbot)** · Zero-Setup Free TG Bot: **[@iishkoai](https://t.me/iishkoai)**
