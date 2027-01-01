# Regolo.ai

**Category:** [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) &nbsp;·&nbsp; **Tier:** 🎁 Trial &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://regolo.ai/](https://regolo.ai/)
- **Free offer (EN):** 30-day EU green-energy trial: 1,000,000 tokens/day across 6 open models, no credit card
- **Бесплатно (RU):** 30-дневный триал в ЕС на зелёной энергии: 1 000 000 токенов/день на 6 открытых моделей без карты
- **Limits & Quotas:** 1M tokens/day for 30 days (up to 30M tokens total)
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **OpenAI Base URL:** `https://api.regolo.ai/v1`
- **Verified sample models:** `llama-3.3-70b`, `qwen3`, `mistral`

> [!NOTE]
> **Honest caveat:** Trial expires after 30 days.

## Quickstart (OpenAI-Compatible)

### curl

```bash
curl -sS https://api.regolo.ai/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "llama-3.3-70b", "messages": [{"role": "user", "content": "Hello!"}]}'
```

### Python (`openai` SDK)

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.regolo.ai/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="llama-3.3-70b",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---

[← All Flagship Providers](README.md) · [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) · [🏠 Home](../README.md)
