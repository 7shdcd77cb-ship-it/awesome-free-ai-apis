# Scaleway Generative APIs

**Category:** [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) &nbsp;·&nbsp; **Tier:** 🎁 Trial &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://www.scaleway.com/en/generative-apis/](https://www.scaleway.com/en/generative-apis/)
- **Free offer (EN):** 1,000,000 free serverless tokens + 60 min Whisper audio transcription across 19 EU-hosted models
- **Бесплатно (RU):** 1 000 000 бесплатных токенов + 60 мин транскрибации Whisper на 19 моделях в европейском облаке
- **Limits & Quotas:** 1M free tokens across all serverless endpoints; Paris/EU GDPR hosting
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **OpenAI Base URL:** `https://api.scaleway.ai/v1`
- **Verified sample models:** `qwen3-235b`, `llama-3.3-70b-instruct`, `mistral-small`, `whisper-large-v3`

> [!NOTE]
> **Honest caveat:** One-time 1M free token allowance on new Scaleway accounts.

## Quickstart (OpenAI-Compatible)

### curl

```bash
curl -sS https://api.scaleway.ai/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "qwen3-235b", "messages": [{"role": "user", "content": "Hello!"}]}'
```

### Python (`openai` SDK)

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.scaleway.ai/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="qwen3-235b",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---

[← All Flagship Providers](README.md) · [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) · [🏠 Home](../README.md)
