# OrcaRouter

**Category:** [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) &nbsp;·&nbsp; **Tier:** 🔁 Renewable &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://orcarouter.com/](https://orcarouter.com/)
- **Free offer (EN):** 5+ free models on no-card account with instant OpenAI-compatible key
- **Бесплатно (RU):** 5+ бесплатных моделей без карты с мгновенным OpenAI-совместимым ключом
- **Limits & Quotas:** 10 RPM, 50 req/day without top-up
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **OpenAI Base URL:** `https://api.orcarouter.com/v1`
- **Verified sample models:** `free-open-models`

> [!NOTE]
> **Honest caveat:** 50 req/day cap on $0 accounts.

## Quickstart (OpenAI-Compatible)

### curl

```bash
curl -sS https://api.orcarouter.com/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "free-open-models", "messages": [{"role": "user", "content": "Hello!"}]}'
```

### Python (`openai` SDK)

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.orcarouter.com/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="free-open-models",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---

[← All Flagship Providers](README.md) · [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) · [🏠 Home](../README.md)
