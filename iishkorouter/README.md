<div align="center">

<a href="https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/demo.html">
  <img alt="iishkoRouter v2.0 — Self-Hosted Free AI Gateway by @AlStack" src="../assets/iishkorouter-preview.gif" width="100%">
</a>

<sub>▶ <a href="https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/demo.html"><b>Watch HD MP4 (1440×810, silent)</b></a> &nbsp;·&nbsp; <a href="../TOP-FOR-ABUZ.md"><b>Top for Abuz 2.0</b></a> &nbsp;·&nbsp; <a href="https://t.me/Iishkorouterbot"><b>Telegram Bot @Iishkorouterbot</b></a> &nbsp;·&nbsp; <a href="https://t.me/AlStack"><b>@AlStack</b></a></sub>

</div>

# ⚡ iishkoRouter v2.0 — Self-Hosted Free AI Gateway (`@AlStack`)

Your personal, zero-bloat Python AI gateway preloaded with **230+ live truth-audited free LLM gateways** (including **17+ zero-signup keyless `$0` pools ready immediately** and **native Anthropic / Claude Code routes**), ranked live by **Abuz Score (0–100)**.

Point **Claude Code, Codex CLI, OpenCode, Cursor, Cline, or any MCP/OpenAI agent** to **`http://127.0.0.1:20128`** and code nonstop at `$0.00`.

## 1-Command Install & Launch

### Linux / macOS (One-Liner)
```bash
curl -fsSL https://raw.githubusercontent.com/7shdcd77cb-ship-it/awesome-free-ai-apis/main/iishkorouter/install.sh | bash
iishkorouter start --open
```

### Windows
Double-click **`iishkorouter/start.bat`** (auto-creates `.venv`, installs deps, and opens Mission Control UI at `http://127.0.0.1:20128/`).

### Manual Python / Docker Compose
```bash
# Option A: Python
pip install -r iishkorouter/requirements.txt
python3 iishkorouter/cli.py start --open

# Option B: Docker Compose
cd iishkorouter && docker compose up -d
```

Open Mission Control at **`http://127.0.0.1:20128/`** — **`auto/keyless`** and **`auto/abuz`** route free `$0` traffic immediately with **zero keys configured**.

## CLI Superpowers (`iishkorouter`)

```bash
# Inspect highest Abuz-Score gateways right in your terminal
python3 iishkorouter/cli.py top --keyless

# Add free keys into round-robin pools (optional, expands to 230+ gateways)
python3 iishkorouter/cli.py keys add groq gsk_YOUR_FREE_KEY
python3 iishkorouter/cli.py keys add openrouter sk-or-YOUR_FREE_KEY
python3 iishkorouter/cli.py keys list

# One-command auto-setup for your favorite AI coding tool
python3 iishkorouter/cli.py setup claude
python3 iishkorouter/cli.py setup opencode --write
python3 iishkorouter/cli.py setup codex --write
python3 iishkorouter/cli.py setup cursor

# Live smoke test + health check
python3 iishkorouter/cli.py test --model auto/keyless
python3 iishkorouter/cli.py doctor

# Export your live pool to OmniRoute or 9Router JSON (or build via @Iishkorouterbot)
python3 iishkorouter/cli.py export omniroute
python3 iishkorouter/cli.py export 9router
```

## What's Packed Inside

| Capability | Details |
|---|---|
| **4 Native Protocols** | OpenAI `/v1/chat/completions` (+ SSE), Anthropic `/v1/messages` & `/v1/messages/count_tokens` (Claude Code + tool-call JSON repair + SSE bridge), OpenAI `/v1/responses` (Codex CLI), and **Built-in MCP Server (`POST /mcp`, 6 agent tools)**. |
| **7 Smart Combo Modes** | `abuz-rank` (live Abuz Score × latency) · `fallback` · `smart-routing` (tools vs reasoning vs fast) · `round-robin` · `cascade` (fast-first escalation) · `fusion` (parallel panel + judge) · `swarm` (Planner → Workers → Synthesizer). |
| **Token Forge + Reversible Compaction** | Cache-aware tool-output compactor (`git diff`, `grep`, log folding) + secret scrubbing + 6-hour SQLite recall store (`[iishko-ref:<id>]` → `/api/context/{id}` or MCP `recall_context`) cutting 30–75% of agent TPM. |
| **Tenant-Isolated Response Cache** | SQLite WAL exact-hash cache (`X-Iishko-Cache: HIT/MISS`, `cache_tool_call_responses=False` by default) for instant `<1ms` repeats with zero quota burn. |
| **Multi-Key Pools & 5h/24h/RPM Gauges** | Add multiple keys per provider (`keys add`) for round-robin rotation + `CLOSED/OPEN/HALF_OPEN` circuit breakers + live SSE telemetry waterfall (`/api/events`). |
| **Telegram Config Wizard** | Generate tailored `providers.json`, `setup_claude.sh`, `opencode.json`, `config.toml`, `OmniRoute` & `9Router` configs straight in Telegram via **[@Iishkorouterbot](https://t.me/Iishkorouterbot)**. |

---

Built & curated by **[иишко (@AlStack)](https://t.me/AlStack)** · Helper Bot: **[@Iishkorouterbot](https://t.me/Iishkorouterbot)** · Unified API: **[@iishkoai](https://t.me/iishkoai)**
