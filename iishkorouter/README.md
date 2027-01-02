<div align="center">

<a href="https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/demo.html">
  <img alt="iishkoRouter v4.1 — Hardened Self-Hosted Free AI Gateway · 5 Streaming Protocols · 17 MCP Tools · 16 1-Click Auto-Configs · Studio UI. The preview shows demo traffic" src="../assets/iishkorouter-preview.gif" width="100%">
</a>

<sub>▶ <a href="https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/iishkorouter-demo-en.mp4"><b>Watch the film (29 s, with sound)</b></a> &nbsp;·&nbsp; <a href="https://t.me/Iishkorouterbot"><b>🤖 @Iishkorouterbot</b></a> &nbsp;·&nbsp; <a href="https://t.me/iishkoai"><b>✨ @iishkoai (Free in TG)</b></a> &nbsp;·&nbsp; <a href="https://t.me/AlStack"><b>@AlStack</b></a></sub>

</div>

# ⚡ iishkoRouter v4.1 — Hardened Self-Hosted Free AI Gateway (`@AlStack`)

Self-hosted local AI gateway (`http://127.0.0.1:20128`) featuring **10 routing strategies** (including **`auto/fastest` Hedged TTFT Race** — fires top-2 healthy gateways in parallel and returns the first `200 OK` response/stream while canceling the slower sibling), **5 streaming protocols** (`OpenAI /v1/chat/completions`, `Anthropic /v1/messages` with native `thinking_delta`, `cache_control` prompt caching & vision, `Codex CLI /v1/responses` SSE + tool calling, `Gemini /v1beta/:streamGenerateContent` SSE + `functionDeclarations`, and **17-tool MCP Server `/mcp`**), **zero-leak SQLite WAL persistence**, **localhost-locked CORS + anti-CSRF admin auth + SSRF guards**, **pre-emptive `Retry-After` / `x-ratelimit-*` cooldowns**, **16-Tool 1-Click IDE/CLI Auto-Config** (`.iishko.bak` backups + rollback), **import of local models and of keys you already have** (`Ollama`, `LM Studio`, `vLLM`, `llama.cpp`, `.env`), and an **offline test suite**.

> **Who answers you.** Without any key, **6 gateways** do (`auto/keyless`): `Kilo AI Gateway`, `Vireonix`, `FLM`, `Free.ai API`, `APIsFreeLLM`, `FreeAPIAI`. They pick the model themselves, and they see your prompts, code included. Every other combo falls back to them too: `auto/coding` reaches Opus or GPT only after you add a key for a provider that has them. All other presets (`OpenRouter`, `Groq`, `NVIDIA NIM`, `Google AI Studio`, `Cerebras`, …) wait for your own free keys.
>
> **Vendors that may charge you** (OpenAI, Anthropic, Mistral, DeepSeek, xAI, Perplexity, Together, Fireworks, SambaNova) are never called by the `auto/*` combos. Their keys are used only when you ask for the vendor's own model, such as `gpt-…`, `claude-…` or `openai/<model>`.

Point **Claude Code, Codex CLI, OpenCode, Cline, Zed, Continue, Aider, Goose, OpenHands, or any OpenAI/Anthropic/Gemini agent** to **`http://127.0.0.1:20128`** in **1 click**. **Cursor, Windsurf and Gemini CLI** get the MCP tools the same way, and their model is switched by hand. For Gemini CLI, choose `/auth` → "Use Gemini API key" once and start it like this:

```bash
GOOGLE_GEMINI_BASE_URL=http://127.0.0.1:20128 GEMINI_API_KEY=iishko-local gemini -m auto/coding
```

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
iishkorouter cookies list            # List all 44 real Web-Cookie & browser-session adapters
iishkorouter cookies add auto @cookies.txt  # Import EditThisCookie JSON / Netscape cookies.txt / cURL
iishkorouter sync export backup.json # Export combos, aliases, settings & budgets
```

### Option B — Docker Compose (Persistent SQLite State + Live `HEALTHCHECK`)
```bash
docker compose -f iishkorouter/docker-compose.yml up -d
```
The port is open only to your own computer. From inside the container the router cannot edit the settings of your IDE, so 1-click setup shows the text to paste instead.

### Option C — Linux `systemd` 24/7 Service (your account, no root)
Install with option A first, then:
```bash
mkdir -p ~/.config/systemd/user
cp ~/.iishkorouter/iishkorouter/iishkorouter.service ~/.config/systemd/user/
systemctl --user enable --now iishkorouter
loginctl enable-linger   # keep it running after you log out
```

### Option D — Python Local / Windows
```bash
pip install -r iishkorouter/requirements.txt
# Optional: Chrome TLS impersonation for Cloudflare-fronted Web-Cookie sites
pip install curl_cffi
python3 iishkorouter/server.py --host 127.0.0.1 --port 20128
python3 -m unittest iishkorouter/test_router.py -v   # offline tests
```

Open **`http://127.0.0.1:20128/`** — **`auto/fastest`**, **`auto/keyless`**, **`auto/smart`**, **`auto/coding`**, **`auto/cookies`**, and **`auto/uncensored`** work immediately via the verified keyless pool (ranked by your own requests and, for the first 3 days after an update, by the public probes in `status.json`), and get better as you add your own free API keys or browser cookie sessions. What the experimental 7-Layer Forensic Probe can and cannot tell is described in [`FORENSIC_CALIBRATION.md`](FORENSIC_CALIBRATION.md), and all 44 real Web-Cookie protocol adapters are documented in [`../guides/web-cookie-sessions.md`](../guides/web-cookie-sessions.md).

## Choose the Route in the Request

| What you send | What happens |
|---|---|
| `auto/coding:fast` (or `:nitro`) | The fastest gateway of the combo is asked first |
| `auto/coding:best` (or `:exacto`) | The most reliable gateway is asked first |
| `auto/smart:online` | The router searches the web for your question and puts the results into the prompt. Your question goes to Keenable if you have its key, otherwise to DuckDuckGo Instant Answers, which knows only short topic summaries |
| `"models": ["auto/coding", "groq/gpt-oss-120b"]` | The next model is asked if the first one fails |
| `"provider": {"order": ["groq"], "only": [...], "ignore": [...], "allow_fallbacks": false}` | Narrows or reorders the gateways of a combo, as at OpenRouter |
| Header `X-Iishko-Token-Saver: off` | This request is sent without compression and style prompts |
| Header `X-Iishko-Cache: off` or `refresh` | No cached answer. `refresh` also stores the new one |

Endings can be joined (`auto/coding:online:fast`) and work with combos and aliases. `models` and `provider` are read in `/v1/chat/completions` and `/v1/messages`. A request straight to `openrouter/…` keeps both fields for OpenRouter.

Two strategies for your own combos: **`quota-aware`** asks the gateway with the most free requests left today, **`last-good`** the one that answered last time.

**What the router remembers by itself.** A model that is gone is set aside for 10 minutes, then longer each time, and the other models of that provider go on working. A gateway that refuses a prompt as too long does not get prompts of that size for an hour.

## Who May Use Your Router

Programs on your own computer need no key: any API key they send is fine. Everybody else needs an **access key**, because requests through the router spend your keys and your limits.

| Who asks | What they need |
|---|---|
| Programs and desktop apps on this computer | Nothing. To ask them for a key as well, turn on «Ключ доступа и для этого компьютера» in the settings |
| Anyone through Cloudflare Tunnel or Tailscale | An access key. The dashboard shows it next to the tunnel address |
| Other computers in your network | An access key. `IISHKO_TRUST_LAN=1` lets the whole private network in without one, and opens the dashboard with your keys to it too |
| A website open in your browser | An access key, or its address in `IISHKO_CORS_ORIGINS`, for example `https://chat.example.com` |

Create and revoke access keys in the dashboard: **«Настройки и ACL» → «Ключи доступа»** (Settings → Access keys). Use one as `Authorization: Bearer isk_…` or wherever the program expects its API key. A key can have limits: models, requests per minute, requests and tokens per day (counted from 00:00 UTC), and an end date.

The dashboard itself opens without a password only on this computer. From anywhere else it asks for the admin token. That is the text in the file `.iishko_admin_token` next to `iishko_state.db`, or your own value in `IISHKO_ADMIN_TOKEN`.

## What's Inside `v4.1`

| Module | Capabilities |
|---|---|
| **Hedged TTFT Race (`auto/fastest`) & Pre-Emptive Failover** | Strategy #8 (`race`) fires top-2 healthy gateways simultaneously and returns the fastest `200 OK` response/stream while canceling the slower sibling. Parses upstream `Retry-After` and `x-ratelimit-remaining-*` headers to proactively switch keys/providers before hitting `429`. |
| **44 Real Web-Cookie & Browser-Session Adapters (`auto/cookies`)** | Concrete wire-protocol drivers in `cookie_adapters.py` (never blind `Cookie:` + `/chat/completions` stubs) for Claude, ChatGPT, Gemini (`SNlM0e` RPC), AI Studio (`SAPISIDHASH`), Grok / X-Grok (`ct0`), GitHub Copilot (`ghu_` → JWT + native `tool_calls`), LMArena, Qwen, Z.AI, DeepSeek, Kimi, Perplexity, Poe, Mistral, Duck.ai (`x-vqd-4`), Venice, Chub, OpenWebUI, and NewAPI/OneAPI panel cookie-to-token bridge. Multi-format importer accepts raw `Cookie:`, DevTools `Copy as cURL`, EditThisCookie JSON, Netscape `cookies.txt`, and `URL \| session=...`, with live session verification and optional `curl_cffi` Chrome TLS impersonation. |
| **5 Streaming Protocols + Prompt Caching & Vision** | OpenAI `/v1/chat/completions`, Anthropic `/v1/messages` (native `thinking_delta`, `tool_use`, `cache_control` preservation & image blocks), Codex `/v1/responses` SSE + `function_call`, Gemini `/v1beta/:streamGenerateContent` SSE + `functionDeclarations`, and **17-tool `/mcp` Server** (9 tools if you copy the `iishkorouter/` folder alone, without `mcp_server/` and `data/`). |
| **Security & Reliability Hardening** | Access keys for everybody who is not on this computer, localhost-locked CORS, SameSite-Strict admin token + anti-CSRF middleware on control-plane routes, SSRF URL validation (blocks loopback/private/metadata IPs & redirects), deterministic `closing()` SQLite connections (zero FD leaks), and at-rest key encryption (`security.py` — protects against accidental DB dumps/copies; set `IISHKO_VAULT_KEY` env var to keep the key off disk). |
| **16-Tool Auto-Config, Local GPU Auto-Import & Power CLI** | Configures 16 IDEs/CLIs and restores their files exactly as they were; finds `Ollama`, `LM Studio`, `vLLM`, `llama.cpp`, local GitHub Copilot sessions (`hosts.json`/`apps.json`), and the keys in your environment, `.env`, `~/.claude`, `~/.codex` and `opencode`. A key is taken only if it belongs to the provider itself and not to another proxy, and the GitHub token of `gh` is never taken, because it opens your repositories; terminal `chat`, `cookies`, `bench`, `watch`, `sync`, `verify`, `setup`. |
| **Studio Tools & 7-Layer Forensic Probe** | OpenAI + Anthropic 7-Layer Forensic Probe (wire echo, wrapper bloat, usage-delta sanity, native `tool_calls`, dynamic randomized Python closure trace, strict `CANARY_7749` system-role test, speed/headers + Fraud A vs B), SSRF-guarded 30x Bulk Key Checker (append-safe auto-import, masked output), `/regex/` Eval Matrix, Heuristic Token & Cost Estimator (char/script ratios), Recursive JSON Schema Validator & Auto-Repair, Lexical TF-IDF Debugger (`$0`, non-neural), Secret Firewall + optional Luhn-verified PII redaction (supports both string & multimodal list messages). |

---

Built & curated by **[иишко (@AlStack)](https://t.me/AlStack)** · Helper Bot: **[@Iishkorouterbot](https://t.me/Iishkorouterbot)** · Zero-Setup Free TG Bot: **[@iishkoai](https://t.me/iishkoai)**
