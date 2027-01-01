# Cloudflare Workers AI

**Category:** [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) &nbsp;·&nbsp; **Tier:** 🟢 Permanent &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://developers.cloudflare.com/workers-ai/](https://developers.cloudflare.com/workers-ai/)
- **Free offer (EN):** 10,000 free Neurons/day across 50+ text, vision, embedding, speech, and image models (no card)
- **Бесплатно (RU):** 10 000 бесплатных Neurons в день на 50+ моделей текста, зрения, эмбеддингов, речи и картинок (без карты)
- **Limits & Quotas:** 10,000 Neurons/day resetting at 00:00 UTC
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **OpenAI Base URL:** `https://api.cloudflare.com/client/v4/accounts/{ACCOUNT_ID}/ai/v1`
- **Verified sample models:** `@cf/openai/gpt-oss-120b`, `@cf/qwen/qwen3-30b-a3b`, `@cf/black-forest-labs/flux-1-schnell`

> [!NOTE]
> **Honest caveat:** Requires Cloudflare Account ID in base URL; large models burn Neurons faster.

## Quickstart (OpenAI-Compatible)

### curl

```bash
curl -sS https://api.cloudflare.com/client/v4/accounts/{ACCOUNT_ID}/ai/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "@cf/openai/gpt-oss-120b", "messages": [{"role": "user", "content": "Hello!"}]}'
```

### Python (`openai` SDK)

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.cloudflare.com/client/v4/accounts/{ACCOUNT_ID}/ai/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="@cf/openai/gpt-oss-120b",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---

[← All Flagship Providers](README.md) · [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) · [🏠 Home](../README.md)
