<div align="center">

<a href="https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/demo.html">
  <img alt="iishkoRouter v3.3 Production — Self-Hosted Free AI Gateway by @AlStack" src="../assets/iishkorouter-preview.gif" width="100%">
</a>

<sub>▶ <a href="https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/demo.html"><b>Watch HD MP4 (1920×1080, silent)</b></a> &nbsp;·&nbsp; <a href="../iishkorouter-blood/README.md"><b>🩸 Native Blood 0.0.30 (651 KB)</b></a> &nbsp;·&nbsp; <a href="https://t.me/iishkoai"><b>✨ @iishkoai (Free in TG)</b></a> &nbsp;·&nbsp; <a href="https://t.me/AlStack"><b>@AlStack</b></a></sub>

</div>

# ⚡ iishkoRouter v3.3 Production — Free AI Gateway (`@AlStack`)

Production-hardened self-hosted AI gateway unifying **312 pre-wired free gateways** (**24 Web-Cookie lanes** + **8 live-verified `200 OK` keyless `$0` providers** including uncensored `deRouter Gemma 4 31B Heretic TEE`), **all 4,491 live catalog APIs directly inside the dashboard**, **4-Signal Model Authenticity / Spoof Checker**, **6 Rotation & Failover Strategies + Live Chain Simulator**, **5-Tab Connect Hub**, **10 UI languages**, **10 Power Lab tools**, and a **651 KB native Blood `0.0.30` edition** ([`iishkorouter-blood/`](../iishkorouter-blood/README.md)).

Point **Claude Code, Codex CLI, OpenCode, Cursor, Cline, or any MCP/OpenAI/Gemini agent** to **`http://127.0.0.1:20128`** and route **2027 flagship models** (`Claude Opus 5.6`, `Sonnet 5.6`, `GPT-6.3 Astra`, `Gemini 4 Carbon`, `DeepSeek V4.1 Pro`, `Kimi K3.1 Pro`, `GLM-5.4`, `Venice Uncensored 1.2`) at `$0.00`.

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

## What's Inside `v3.3 Production`

| Module | Capabilities |
|---|---|
| **4-Signal Model Authenticity Probe** | Catches spoofed/fake models & cheap wrappers in real time: 1) `Model ID Echo` silent rewrite check, 2) zero-hint `Identity Forensics` (catches Qwen/DeepSeek pretending to be Claude/GPT), 3) calibrated multi-step `Reasoning & Counting` trap (`55` / `strawberry=3`), 4) `Telemetry & Headers` (`tok/s`) → `0–100` score + 1-click **Quarantine** (`POST /api/tools/authenticity-probe`). |
| **6 Rotation Modes & Live Failover Simulator** | Live-enforced routing policy (`GET/POST /api/routing-policy`): `priority-fallback`, `round-robin`, `least-latency`, `weighted-abuz`, `hedged-race`, `sticky-session` + key-rotation (`round-robin` / `least-used` / `sticky-until-429`), max fallback hops, circuit breaker thresholds, auto-failover onto 8 live Keyless `$0` providers, spoof quarantine enforcement, and live **Failover Chain Simulator**. |
| **5-Tab Connect Hub** | Effortless provider onboarding: 1) **Smart Paste** (API keys, `.env` blocks, `URL \| key \| model`), 2) **Paste cURL** (`POST /api/connect/curl` extracts URL, token, model & OpenAI/Anthropic protocol), 3) **Custom NewAPI / Mirror** with inline `/models` auto-discover + Authenticity Check, 4) **Web-Cookie (24 platforms)** with 1-click DevTools snippet, 5) **1-Click Local Engines** (`Ollama`, `LM Studio`, `vLLM`, `llama.cpp` via `POST /api/connect/local`) + PC auto-import. |
| **8 Verified Live Keyless `$0` Pool** | `kilo-ai-gateway` (`kilo-auto/free`), `derouter` (`Gemma 4 31B Heretic TEE` uncensored), `free-ai-api` (`auto-coding`), `apisfreellm`, `freeapiai`, `flm-stonechat`, `vireonix`, `tensornet-app` — all probed `200 OK` live + 120-connection `httpx` pool + SQLite WAL. |
| **4,491 APIs Inside Dashboard + 7-Mode Sorting** | Dedicated **Catalog API** tab with 9 department chips, real brand logos & GitHub avatars, `No Card` / `Keyless` / `Anthropic API` filters, 7 sort orders (`Abuz Score ↓`, `A→Z`, `Z→A`, `Keyless`, `No Card`, `Anthropic`, `GitHub ★`), and 1-click `+ To Router`. |
| **Crisp `Inter` 10-Language Studio UI** | Razor-sharp `Inter` + `JetBrains Mono` typography (`tabular-nums`, `cv02/cv03/cv04/cv11`), 10 languages (`RU / EN / UK / 中文 / ES / DE / FR / 日本語 / 한국어 / PT`), Dark/Light Glyph-edition theme. |
| **Power Lab (10 Built-In Tools)** | 1) **Playground**, 2) **Model Authenticity Probe & Quarantine**, 3) **Rotation & Failover Simulator**, 4) **Latency Arena Benchmark**, 5) **Quotas & SQLite Cache Inspector**, 6) **Prompt Library**, 7) **RTK Token Saver & Secret Scrub Lab**, 8) **Endpoint Prober `/models`**, 9) **Outbound Webhooks & Prometheus `/metrics`**, 10) **Prod Diagnostics & Live Health Sweep**. |
| **5 Native Protocols** | OpenAI `/v1/chat/completions`, Anthropic `/v1/messages` & `/count_tokens`, OpenAI `/v1/responses`, Gemini `/v1beta`, and **Built-in MCP Server (`POST /mcp`)**. |

---

Built & curated by **[иишко (@AlStack)](https://t.me/AlStack)** · Helper Bot: **[@Iishkorouterbot](https://t.me/Iishkorouterbot)** · Zero-Setup Free TG Bot: **[@iishkoai](https://t.me/iishkoai)**
