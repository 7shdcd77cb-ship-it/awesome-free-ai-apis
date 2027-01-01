# Z.AI (GLM API)

**Category:** [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) &nbsp;·&nbsp; **Tier:** 🟢 Permanent &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://z.ai/](https://z.ai/)
- **Free offer (EN):** Permanent free GLM Flash text & vision models with native Anthropic endpoint for Claude Code
- **Бесплатно (RU):** Постоянно бесплатные модели GLM Flash (текст и vision) с нативным Anthropic-эндпоинтом под Claude Code
- **Limits & Quotas:** ~1 req/sec, ~1,000 req/day on Flash models
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** ✅ Yes (Claude Code ready)
- **OpenAI Base URL:** `https://api.z.ai/api/paas/v4`
- **Anthropic Base URL:** `https://api.z.ai/api/anthropic`
- **Verified sample models:** `glm-4.7-flash`, `glm-4.6v-flash`, `glm-4.5-flash`

> [!NOTE]
> **Honest caveat:** Free tier limited to Flash models; flagship GLM-5.4 requires credits or Coding Plan.

## Quickstart (OpenAI-Compatible)

### curl

```bash
curl -sS https://api.z.ai/api/paas/v4/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "glm-4.7-flash", "messages": [{"role": "user", "content": "Hello!"}]}'
```

### Python (`openai` SDK)

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.z.ai/api/paas/v4", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="glm-4.7-flash",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

## Claude Code Setup (Native Anthropic Endpoint)

```bash
export ANTHROPIC_BASE_URL="https://api.z.ai/api/anthropic"
export ANTHROPIC_AUTH_TOKEN="YOUR_FREE_API_KEY"
export ANTHROPIC_MODEL="glm-4.7-flash"
claude
```

---

[← All Flagship Providers](README.md) · [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) · [🏠 Home](../README.md)
