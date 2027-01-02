# Quickstart: Your First Free AI API Call in 2 Minutes

Pick any path below — no credit card required.

## Option 1: Zero Sign-Up (10 Seconds)

Try a live OpenAI-compatible completion immediately without creating an account or key:

```bash
curl -sS https://api.free.ai/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer free" \
  -d '{
    "model": "auto",
    "messages": [{"role": "user", "content": "Give me 3 Python one-liners."}]
  }'
```

Also see [`BlockRun`](../providers/blockrun.md), [`Kilo AI Gateway`](../providers/kilo-ai-gateway.md), and [`FreeLLMs`](../providers/freellms.md) in [`providers/keyless.md`](../providers/keyless.md).

## Option 2: Best Permanent Free Stack (2 Minutes, No Card)

Grab 3 free API keys so you never get blocked by a single provider's rate limit:

1. **[Google AI Studio](../providers/google-ai-studio-gemini-api.md)** — 1M context, multimodal vision/audio, generous Flash quotas.
2. **[Groq](../providers/groq.md)** — ultra-low-latency LPU inference (`openai/gpt-oss-120b`, `llama-3.3-70b-versatile`, Whisper).
3. **[OpenRouter](../providers/openrouter.md)** or **[WowRouter](../providers/wowrouter.md)** — dozens to hundreds of `:free` open models behind one key.

### Run in Python

```bash
pip install openai
export GROQ_API_KEY="gsk_..."
export OPENROUTER_API_KEY="sk-or-..."
python3 examples/python/failover_router.py "Summarize CAP theorem in 3 lines"
```

### Run in Node.js (Zero Dependencies)

```bash
AI_BASE_URL="https://api.groq.com/openai/v1" \
AI_API_KEY="gsk_..." \
AI_MODEL="openai/gpt-oss-120b" \
node examples/node/basic.mjs "Explain event loop starvation briefly"
```

## Option 3: Free Frontier Coding Models Right Now

- **Terminal agent with 1,000 req/day free:** [Google Gemini CLI](../providers/google-gemini-cli-code-assist.md) (just sign in with a personal Google account).
- **Claude Code on free Anthropic-compatible endpoints:** see [`guides/claude-code-with-free-models.md`](claude-code-with-free-models.md).
- **IDE with unlimited free Tab autocomplete:** [Windsurf](../providers/windsurf.md) or [GitHub Copilot Free](../providers/github-copilot-free.md).
