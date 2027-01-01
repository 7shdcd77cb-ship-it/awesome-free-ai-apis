# Tetrate Agent Router (TARS)

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🎁 Trial &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://router.tetrate.ai/](https://router.tetrate.ai/)
- **Free offer (EN):** $10 in free signup credits on Tetrate's Envoy-powered enterprise multi-provider AI gateway, no credit card
- **Бесплатно (RU):** $10 бесплатных стартовых кредитов на корпоративном мультипровайдерном шлюзе Tetrate на базе Envoy, без карты
- **Limits & Quotas:** $10 one-time starter credits; unified OpenAI /v1 and Anthropic /v1/messages endpoints with automatic failover
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** ✅ Yes (Claude Code ready)
- **API Base URL:** `https://api.router.tetrate.ai/v1`
- **Anthropic Base URL:** `https://api.router.tetrate.ai`
- **Verified sample models:** `claude-sonnet-5-6`, `gpt-6-astra`, `gemini-3-pro`

> [!NOTE]
> **Honest caveat:** Exact model roster is visible inside the authenticated developer console after Google or GitHub OAuth sign-in; one-time starter credit.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://api.router.tetrate.ai/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "claude-sonnet-5-6", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.router.tetrate.ai/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="claude-sonnet-5-6",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

## Claude Code Setup (Native Anthropic Endpoint)

```bash
export ANTHROPIC_BASE_URL="https://api.router.tetrate.ai"
export ANTHROPIC_AUTH_TOKEN="YOUR_FREE_API_KEY"
export ANTHROPIC_MODEL="claude-sonnet-5-6"
claude
```

---
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
