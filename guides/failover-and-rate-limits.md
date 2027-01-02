# Failover & Rate Limits: How to Never Stall on HTTP 429

Every free tier has limits — RPM (requests/minute), TPM (tokens/minute), or RPD (requests/day). The secret to turning free APIs into reliable daily tools is **combining 3–5 independent providers behind a thin failover layer**.

## The 4-Layer Free Stack Architecture

| Layer | Role | Suggested Providers |
|---|---|---|
| **Layer 1: Ultra-Fast Primary** | Low-latency chat, edits, routing | Groq, Google AI Studio, Inception Labs Mercury |
| **Layer 2: Deep `:free` Pool** | Broad open-weight variety & long context | WowRouter (244 `:free`), OpenRouter, UnoRouter (128 `:free`), AetherAPI |
| **Layer 3: High-Volume Specialists** | DeepSeek, GLM, EU GDPR, Search/RAG | Free AI Pool (100M/mo), Z.AI, OVHcloud AI, Cloudflare Workers AI, Keenable (100K/mo) |
| **Layer 4: Keyless / Local Safety Net** | Zero-dependency emergency fallback | `api.free.ai`, BlockRun, Kilo AI Gateway, or local Ollama |

## Core Failover Rules

1. **Disable aggressive SDK retries (`max_retries=0`)** on individual clients — retrying a 429 against the same exhausted provider wastes 10–30 seconds. Fail over immediately to the next provider instead.
2. **Respect `Retry-After` headers** and keep a per-provider cooldown map (`60s` default, up to `300s` on daily quota exhaustion).
3. **Skip auth/config errors cleanly (`401`/`403`/`404`)** so one expired key or renamed model ID never breaks the whole pipeline.
4. **Separate heavy vs light tasks:** route short classification/summarization calls to Flash/7B–35B tiers, and reserve your limited frontier credits (SponsoredTokens, Langdock, Vercel AI Gateway, Netlify AI Gateway) for complex reasoning.

## Drop-In Code

- **Python zero-infra failover router:** [`examples/python/failover_router.py`](../examples/python/failover_router.py)
- **LiteLLM local proxy for IDEs & Claude Code:** [`examples/claude-code/litellm-config.yaml`](../examples/claude-code/litellm-config.yaml)
- **Self-hosted open-source multi-provider gateways:** see [`local/README.md`](../local/README.md) (`LiteLLM`, `APIPark`, `Respan Gateway`, `GoModel`, `Otari`).
