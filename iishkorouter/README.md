<div align="center">

<a href="https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/demo.html">
  <img alt="iishkoRouter v2.0 — Self-Hosted Free AI Gateway by @AlStack" src="../assets/iishkorouter-preview.gif" width="100%">
</a>

<sub>▶ <a href="https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/demo.html"><b>Watch HD MP4 (1440×810, silent)</b></a> &nbsp;·&nbsp; <a href="../TOP-FOR-ABUZ.md"><b>Top for Abuz 2.0</b></a> &nbsp;·&nbsp; <a href="https://t.me/Iishkorouterbot"><b>Telegram Bot @Iishkorouterbot</b></a> &nbsp;·&nbsp; <a href="https://t.me/AlStack"><b>@AlStack</b></a></sub>

</div>

# ⚡ iishkoRouter v2.0 — Self-Hosted Free AI Gateway (`@AlStack`)

Your personal, zero-bloat Python AI gateway preloaded with **204+ live truth-audited free LLM gateways** (including **zero-signup keyless `$0` pools** and **native Anthropic / Claude Code routes**), ranked by real **Abuz Score (0–100)**.

Point **Claude Code, Codex CLI, OpenCode, Cursor, Cline, or any MCP/OpenAI agent** to **`http://127.0.0.1:20128`** and code nonstop at `$0.00`.

## Quick Start (15 Seconds)

```bash
pip install -r iishkorouter/requirements.txt
python3 iishkorouter/server.py
```

Open Mission Control at **`http://127.0.0.1:20128/`**.

## What's Packed Inside

| Capability | Details |
|---|---|
| **4 Native Protocols** | OpenAI `/v1/chat/completions` (+ SSE), Anthropic `/v1/messages` & `/v1/messages/count_tokens` (Claude Code + tool-call JSON repair + SSE bridge), OpenAI `/v1/responses` (Codex CLI), and **Built-in MCP Server (`POST /mcp`, 6 agent tools)**. |
| **7 Smart Combo Modes** | `fallback` · `abuz-rank` (live Abuz Score × latency) · `smart-routing` (task-aware tools vs reasoning vs fast) · `round-robin` · `cascade` (fast-first escalation) · `fusion` (parallel panel + judge) · `swarm` (Planner → Workers → Synthesizer). |
| **Token Forge + Reversible Compaction** | Cache-aware tool-output compactor (`git diff`, `grep`, log folding) + 6-hour SQLite recall store (`[iishko-ref:<id>]` → `/api/context/{id}` or MCP `recall_context`) cutting 30–75% of agent TPM. |
| **Tenant-Isolated Response Cache** | SQLite WAL exact-hash cache (`X-Iishko-Cache: HIT/MISS`, `cache_tool_call_responses=False` by default) for instant `<1ms` repeats with zero quota burn. |
| **Multi-Key Pools & 5h/24h/RPM Gauges** | Paste multiple keys per provider for round-robin rotation + `CLOSED/OPEN/HALF_OPEN` circuit breakers + live SSE telemetry waterfall (`/api/events`). |
| **1-Command CLI Setup & Export** | `python3 iishkorouter/cli.py setup claude\|opencode\|codex\|cursor\|cline [--write]` (uses loopback `127.0.0.1`), `doctor`, and `export omniroute\|9router`. |

## Connect Your Tools in 1 Command

```bash
# Claude Code
python3 iishkorouter/cli.py setup claude

# OpenCode (writes ~/.config/opencode/opencode.json)
python3 iishkorouter/cli.py setup opencode --write

# Codex CLI (writes ~/.codex/config.toml)
python3 iishkorouter/cli.py setup codex --write

# Export active free pool to OmniRoute or 9Router JSON
python3 iishkorouter/cli.py export omniroute
python3 iishkorouter/cli.py export 9router
```

## Docker

```bash
docker build -f iishkorouter/Dockerfile -t iishkorouter .
docker run -p 20128:20128 -v $(pwd)/iishkorouter:/app/iishkorouter iishkorouter
```

---

Built & curated by **[иишко (@AlStack)](https://t.me/AlStack)** · Helper Bot: **[@Iishkorouterbot](https://t.me/Iishkorouterbot)** · Unified API: **[@iishkoai](https://t.me/iishkoai)**
