# Running Claude Code with Free Models

Claude Code speaks the **Anthropic Messages API** (`/v1/messages`). You have three ways to run it at `$0`:

## Option A: Native Anthropic-Compatible Free Endpoints (Fastest)

No local proxy needed — point Claude Code directly at any native Anthropic-compatible provider from [`providers/anthropic-compatible.md`](../providers/anthropic-compatible.md):

```bash
export ANTHROPIC_BASE_URL="https://api.z.ai/api/anthropic"
export ANTHROPIC_AUTH_TOKEN="your-free-zai-key"
export ANTHROPIC_MODEL="glm-4.7-flash"
claude
```

### Verified Free Native Anthropic Endpoints

| Provider | `ANTHROPIC_BASE_URL` | Free Allowance | Card? |
|---|---|---|---|
| [Z.AI (GLM)](../providers/z-ai-glm-api.md) | `https://api.z.ai/api/anthropic` | Permanent free GLM Flash (~1,000 req/day) | No |
| [OpenRouter](../providers/openrouter.md) | `https://openrouter.ai/api` | 50 req/day on `:free` routes (1,000/day after $10 top-up) | No |
| [UnoRouter](../providers/unorouter.md) | `https://unorouter.com` | 128 `:free` models (~1 RPM per model) | No |
| [Free AI Pool](../providers/free-ai-pool.md) | `https://freeaipool.xyz` | 100M free DeepSeek tokens/month | No |
| [FreeInference](../providers/freeinference.md) | `https://freeinference.org/anthropic` | Permanent free open-model endpoints | No |
| [SponsoredTokens](../providers/sponsoredtokens.md) | `https://api.sponsoredtokens.com` | $5/wk forever (up to $130/wk with referrals) | No |
| [Token Harbor](../providers/token-harbor.md) | `https://tokenharbor.ai` | 60 RPM / 1,800 RPH free tier | No |
| [AIHubMix](../providers/aihubmix.md) | `https://aihubmix.com` | 100 req/day & 1M tokens/day on `-free` routes | No |
| [Langdock](../providers/langdock.md) | `https://api.langdock.com/anthropic/eu` | €10 trial credit (EU GDPR, business email) | No |

Or save these values permanently in `~/.claude/settings.json` (template in [`examples/claude-code/settings.free.json`](../examples/claude-code/settings.free.json)).

## Option B: Any OpenAI-Compatible Free Provider via LiteLLM Proxy

Want to use Groq, Google AI Studio, WowRouter, AetherAPI, or NVIDIA NIM inside Claude Code with automatic HTTP `429` failover? Run LiteLLM locally as a bridge:

```bash
pip install 'litellm[proxy]'
export GROQ_API_KEY="gsk_..."
export OPENROUTER_API_KEY="sk-or-..."
export WOWROUTER_API_KEY="..."

litellm --config examples/claude-code/litellm-config.yaml --port 4000
```

Then in another terminal:

```bash
export ANTHROPIC_BASE_URL="http://localhost:4000"
export ANTHROPIC_AUTH_TOKEN="local-proxy"
export ANTHROPIC_MODEL="free-coding"
claude
```

## Option C: Official Zero-Cost Claude Grants

- **Open-Source Maintainers:** [Claude for Open Source](../providers/claude-for-open-source-anthropic.md) grants 6 months of **Claude Max 20x** ($1,200 value) to maintainers of qualifying public GitHub repositories.
- **Researchers:** [Anthropic AI for Science](../providers/anthropic-ai-for-science.md) grants up to **$20,000** in official Anthropic API credits.

## Option D: 100% Local & Offline

Pair Claude Code with local Ollama or llama.cpp via LiteLLM — zero rate limits, full privacy. See [`local/README.md`](../local/README.md).
