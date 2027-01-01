# AlStack Router — Self-Hosted Free AI Gateway (`@AlStack`)

A fast, zero-bloat, 100% open-source Python AI gateway pre-loaded with **204+ live-verified free LLM providers** directly from our catalog (including **17 zero-signup keyless `$0` endpoints** and **36 native Anthropic/Claude Code endpoints**).

Point **Claude Code, Codex CLI, OpenCode, Cursor, Cline, or any OpenAI/Anthropic app** to one local endpoint (`http://127.0.0.1:20128/v1`) and never stop coding on a `429` rate limit again.

## Quick Start (15 Seconds)

```bash
pip install -r router/requirements.txt
python3 router/alstack_router.py
```

Open the pure obsidian Control Plane at **`http://127.0.0.1:20128/`**.

> Works immediately out of the box on `auto/keyless` with **zero API keys**, or paste free no-card keys from Groq, Google AI Studio, OpenRouter, GrexLabs, GitHub Models, AIHubMix, Aclide, SilvR AI, etc. directly in the dashboard (or export `GROQ_API_KEY`, `OPENROUTER_API_KEY`, etc.).

## Core Capabilities

| Feature | What it does |
|---|---|
| **Unified Protocol Layer** | Exposes `/v1/chat/completions` (OpenAI + SSE), `/v1/messages` (Native Anthropic for Claude Code + bidirectional OpenAI↔Anthropic tool & SSE translation), and `/v1/responses` (Codex CLI). |
| **6 Combo Strategies** | `fallback` · `round-robin` · `smart-routing` (task-aware tools/reasoning/fast routing) · `cascade` (fast-first progressive escalation) · `fusion` (parallel panel + judge merge) · `swarm` (Planner → Parallel Workers → Synthesizer). |
| **Built-In Token Compactor** | Automatically compresses noisy `git diff`, `grep`, `ls`, and log walls in `tool` / `tool_result` messages before translation (saves 20–45% free-tier TPM) + optional `terse` mode. |
| **Multi-Key Pools & Circuit Breakers** | Add multiple API keys per provider for round-robin rotation; automatic `CLOSED / OPEN / HALF_OPEN` circuit breakers cool down only the rate-limited key (`429` → 60s, `402/401` → 300s) and auto-recover. |
| **204+ Catalog Presets Auto-Synced** | `router/presets.json` is automatically regenerated alongside `data/models_index.json` during every daily GitHub Actions truth audit. |
| **OmniRoute & 9Router Interop** | Export your active provider pool and combo chains cleanly to **OmniRoute** or **9Router** JSON from `/api/export/omniroute` and `/api/export/9router` (or via `python3 scripts/find.py --export omniroute`). |

## Connect Your Coding Tools

### Claude Code
```bash
export ANTHROPIC_BASE_URL="http://127.0.0.1:20128"
export ANTHROPIC_AUTH_TOKEN="alstack-local"
export ANTHROPIC_MODEL="auto/coding"
claude
```

### OpenCode (`~/.config/opencode/opencode.json`)
```json
{
  "$schema": "https://opencode.ai/config.json",
  "provider": {
    "alstack": {
      "npm": "@ai-sdk/openai-compatible",
      "options": { "baseURL": "http://127.0.0.1:20128/v1", "apiKey": "alstack-local" },
      "models": { "auto/coding": { "name": "AlStack Free Coding" } }
    }
  },
  "model": "alstack/auto/coding"
}
```

### Docker
```bash
docker build -f router/Dockerfile -t alstack-router .
docker run -p 20128:20128 -v $(pwd)/router:/app/router alstack-router
```

---

Curated & maintained by **[иишко (@AlStack)](https://t.me/AlStack)** · Unified API: **[@iishkoai](https://t.me/iishkoai)** · [Live Web Model Explorer](https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/)
