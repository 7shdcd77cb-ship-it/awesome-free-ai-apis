# Runnable Examples

Copy-paste scripts using verified free AI APIs from this catalog. Zero paid credits required.

| Example | Language | What it demonstrates |
|---|---|---|
| [`curl/keyless.sh`](curl/keyless.sh) | Bash / curl | Zero-signup, keyless `/v1/chat/completions` call in 3 lines |
| [`python/basic.py`](python/basic.py) | Python | Single OpenAI-compatible free provider call (`WowRouter`, `Groq`, `OpenRouter`, `Google AI Studio`, `AetherAPI`, etc.) |
| [`python/failover_router.py`](python/failover_router.py) | Python | Automatic multi-provider failover that rotates on HTTP `429`, `5xx`, or timeouts with cooldowns |
| [`python/streaming.py`](python/streaming.py) | Python | Streaming token output over Server-Sent Events (SSE) |
| [`python/free_web_scraper.py`](python/free_web_scraper.py) | Python | Zero-dependency web-to-Markdown scraper + keyless HN Algolia & Frankfurter FX demo |
| [`node/basic.mjs`](node/basic.mjs) | Node.js 18+ | Zero-dependency native `fetch` call to any OpenAI-compatible free gateway |
| [`claude-code/settings.free.json`](claude-code/settings.free.json) | JSON | Ready-to-drop Claude Code config pointing at a native Anthropic-compatible free endpoint |
| [`claude-code/litellm-config.yaml`](claude-code/litellm-config.yaml) | YAML | LiteLLM local proxy routing multiple free providers with automatic fallback |

## Quick Run

```bash
# 1. Zero-signup keyless test (no key needed)
bash examples/curl/keyless.sh

# 2. Python failover across your free keys
pip install openai
export GROQ_API_KEY="gsk_..."
export OPENROUTER_API_KEY="sk-or-..."
export WOWROUTER_API_KEY="..."
python3 examples/python/failover_router.py "Explain Raft consensus in 3 bullet points"
```
