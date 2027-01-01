# FreeInference

**Category:** [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) &nbsp;·&nbsp; **Tier:** 🟢 Permanent &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://freeinference.org/](https://freeinference.org/)
- **Free offer (EN):** Permanent free OpenAI + native Anthropic endpoint for open models (no card)
- **Бесплатно (RU):** Постоянно бесплатный OpenAI + нативный Anthropic-эндпоинт для открытых моделей без карты
- **Limits & Quotas:** No published hard daily cap; fair-use concurrency
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** ✅ Yes (Claude Code ready)
- **OpenAI Base URL:** `https://freeinference.org/v1`
- **Anthropic Base URL:** `https://freeinference.org/anthropic`
- **Verified sample models:** `glm-5.3-flash`, `qwen3-coder`

> [!NOTE]
> **Honest caveat:** Community infrastructure; pair with fallback.

## Quickstart (OpenAI-Compatible)

### curl

```bash
curl -sS https://freeinference.org/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "glm-5.3-flash", "messages": [{"role": "user", "content": "Hello!"}]}'
```

### Python (`openai` SDK)

```python
from openai import OpenAI

client = OpenAI(base_url="https://freeinference.org/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="glm-5.3-flash",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

## Claude Code Setup (Native Anthropic Endpoint)

```bash
export ANTHROPIC_BASE_URL="https://freeinference.org/anthropic"
export ANTHROPIC_AUTH_TOKEN="YOUR_FREE_API_KEY"
export ANTHROPIC_MODEL="glm-5.3-flash"
claude
```

---

[← All Flagship Providers](README.md) · [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) · [🏠 Home](../README.md)
