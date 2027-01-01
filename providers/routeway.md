# Routeway

**Category:** [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) &nbsp;·&nbsp; **Tier:** 🟢 Permanent &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://routeway.ai/](https://routeway.ai/)
- **Free offer (EN):** Permanent `:free` model routing tier (no card)
- **Бесплатно (RU):** Постоянный бесплатный тариф с `:free` моделями без карты
- **Limits & Quotas:** 5 RPM, 200 req/day on `:free` models
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **OpenAI Base URL:** `https://api.routeway.ai/v1`
- **Verified sample models:** `open-free-models`

> [!NOTE]
> **Honest caveat:** 5 RPM cap.

## Quickstart (OpenAI-Compatible)

### curl

```bash
curl -sS https://api.routeway.ai/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "open-free-models", "messages": [{"role": "user", "content": "Hello!"}]}'
```

### Python (`openai` SDK)

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.routeway.ai/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="open-free-models",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---

[← All Flagship Providers](README.md) · [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) · [🏠 Home](../README.md)
