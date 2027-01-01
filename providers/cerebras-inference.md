# Cerebras Inference

**Category:** [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) &nbsp;·&nbsp; **Tier:** 🎁 Trial &nbsp;·&nbsp; **Sign-up:** 💳 Card &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://cloud.cerebras.ai/](https://cloud.cerebras.ai/)
- **Free offer (EN):** $5 free starter credit (~2,000+ tok/s wafer-scale inference) after verified payment method
- **Бесплатно (RU):** $5 стартового кредита на сверхбыстрый wafer-scale инференс (~2 000+ ток/с) после привязки карты
- **Limits & Quotas:** Expires after 30 days; free-tier rate limits apply
- **Credit card required:** Yes
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **OpenAI Base URL:** `https://api.cerebras.ai/v1`
- **Verified sample models:** `llama-3.3-70b`, `qwen-3-32b`, `gpt-oss-120b`

> [!NOTE]
> **Honest caveat:** Legacy keyless 1M tokens/day free tier ended — now requires card verification for $5 credit.

## Quickstart (OpenAI-Compatible)

### curl

```bash
curl -sS https://api.cerebras.ai/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "llama-3.3-70b", "messages": [{"role": "user", "content": "Hello!"}]}'
```

### Python (`openai` SDK)

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.cerebras.ai/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="llama-3.3-70b",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---

[← All Flagship Providers](README.md) · [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) · [🏠 Home](../README.md)
