# Token Harbor

**Category:** [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) &nbsp;·&nbsp; **Tier:** 🔁 Renewable &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://tokenharbor.ai/](https://tokenharbor.ai/)
- **Free offer (EN):** High-RPM free tier (60 RPM / 1,800 RPH) with OpenAI + native Anthropic compatibility, no credit card
- **Бесплатно (RU):** Высокий RPM бесплатный тариф (60 RPM / 1 800 RPH) с поддержкой OpenAI и Anthropic API без карты
- **Limits & Quotas:** 60 RPM, 1,800 req/hour per account (100 RPM / 3,000 RPH per IP)
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** ✅ Yes (Claude Code ready)
- **OpenAI Base URL:** `https://tokenharbor.ai/v1`
- **Anthropic Base URL:** `https://tokenharbor.ai`
- **Verified sample models:** `open-free-routes`

> [!NOTE]
> **Honest caveat:** Free model lineup rotates periodically.

## Quickstart (OpenAI-Compatible)

### curl

```bash
curl -sS https://tokenharbor.ai/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "open-free-routes", "messages": [{"role": "user", "content": "Hello!"}]}'
```

### Python (`openai` SDK)

```python
from openai import OpenAI

client = OpenAI(base_url="https://tokenharbor.ai/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="open-free-routes",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

## Claude Code Setup (Native Anthropic Endpoint)

```bash
export ANTHROPIC_BASE_URL="https://tokenharbor.ai"
export ANTHROPIC_AUTH_TOKEN="YOUR_FREE_API_KEY"
export ANTHROPIC_MODEL="open-free-routes"
claude
```

---

[← All Flagship Providers](README.md) · [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) · [🏠 Home](../README.md)
