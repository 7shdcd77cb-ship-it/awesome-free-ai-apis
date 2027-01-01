# BazaarLink

**Category:** [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) &nbsp;·&nbsp; **Tier:** 🔁 Renewable &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://bazaarlink.ai/](https://bazaarlink.ai/)
- **Free offer (EN):** 4+ free models with daily renewing weighted units, no card
- **Бесплатно (RU):** 4+ бесплатных модели с ежедневно обновляемой квотой без карты
- **Limits & Quotas:** 10 RPM, 2 concurrent, 60 weighted units/day
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **OpenAI Base URL:** `https://api.bazaarlink.ai/v1`
- **Verified sample models:** `free-open-models`

> [!NOTE]
> **Honest caveat:** 2 concurrent request ceiling on free plan.

## Quickstart (OpenAI-Compatible)

### curl

```bash
curl -sS https://api.bazaarlink.ai/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "free-open-models", "messages": [{"role": "user", "content": "Hello!"}]}'
```

### Python (`openai` SDK)

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.bazaarlink.ai/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="free-open-models",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---

[← All Flagship Providers](README.md) · [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) · [🏠 Home](../README.md)
