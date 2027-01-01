# iishkoRouter — Native Blood Edition (`v0.0.30`)

A real, compiled native **Blood (`0.0.30`)** edition of **iishkoRouter v3.1** by [иишко (`@AlStack`)](https://t.me/AlStack).

Compiles with `blood build --release` into a **651 KB stripped native binary** with zero Python/Node runtime overhead, explicit capability security (`package.blood` grants), and zero-socket in-memory integration tests via `provide { std.sys.MemFs, GatewayApp }`.

## Endpoints Served

| Method | Path | Description |
|---|---|---|
| `GET` | `/` | Serves the live 10-language [`dashboard.html`](../iishkorouter/dashboard.html) directly from disk |
| `GET` | `/health` | Gateway status, 2027 flagship models (`claude-opus-5-6`, `gpt-6.3-astra`, `gemini-4-carbon`, `deepseek-v4.1-pro`) & combos |
| `GET` | `/v1/models` | OpenAI-compatible 2027 flagship & combo model list |
| `GET` | `/api/combos` | 9 flagship routing combos (`auto/smart`, `auto/coding`, `auto/uncensored`, `auto/swarm`, ...) |
| `GET` | `/api/providers` | Reads `../iishkorouter/presets.json` (312 free gateways + 24 Web-Cookie lanes) |
| `GET` | `/api/catalog` | Reads `../data/catalog.json` (all 4,491 verified free APIs) |
| `GET` | `/metrics` | Live Prometheus text exposition metrics |
| `POST` | `/v1/chat/completions` | OpenAI-compatible smart task-aware router (`coding`, `uncensored`, `swarm`, `reasoning`) |
| `POST` | `/v1/messages` | Anthropic Claude Code bridge endpoint |

## Quick Start

```bash
# 1. Install Blood 0.0.30 toolchain (https://blood-lang.org)
export PATH="$HOME/.blood/bin:$PATH"

# 2. Typecheck, run all 5 zero-socket MemFs tests, and compile release binary
cd iishkorouter-blood
blood check
blood test
blood build --release -o ./iishkorouter_blood

# 3. Run the 651 KB native binary (default port 20129, override with IISHKO_PORT)
IISHKO_PORT=20129 ./iishkorouter_blood
```

## Architecture Note: Blood `0.0.30` vs Python `v3.1`

- **Use [`iishkorouter/`](../iishkorouter/README.md) (Python FastAPI v3.1)** as your daily production gateway: full multi-provider HTTP/SSE streaming proxy, SQLite response cache, RTK token compactor, 24 Web-Cookie lanes, CLI auto-config, MCP server, and Power Lab.
- **Use `iishkorouter-blood/`** as an ultra-fast **651 KB** native Blood edge router & showcase of Blood's capability-oriented `http.App` + `MemFs` architecture (Blood `0.0.30` is still pre-alpha with rapid breaking releases and unaudited pure-Blood TLS, so the dual-runtime layout gives you both rock-solid stability and native speed).

---

Maintained by **[иишко (`@AlStack`)](https://t.me/AlStack)** · Free Telegram aggregator: **[@iishkoai](https://t.me/iishkoai)** · [Back to main README](../README.md)
