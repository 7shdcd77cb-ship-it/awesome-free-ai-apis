# Batchrate

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🎁 Trial &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://batchrate.ai/](https://batchrate.ai/)
- **Free offer (EN):** 10,000,000 free tokens on signup after email verification (no credit card, never expires) for OpenAI-compatible async Files/Batches LLM inference on Qwen3.6, Gemma 4, and GPT-OSS models.
- **Бесплатно (RU):** 10 000 000 бесплатных токенов после подтверждения почты (без карты, бессрочно) для асинхронного OpenAI-совместимого Batch API на моделях Qwen3.6, Gemma 4 и GPT-OSS.
- **Limits & Quotas:** 10M one-time free tokens (never expires); async 24h batch completion window (1h Rush at 1.5x)
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **API Base URL:** `https://api.batchrate.ai/v1`
- **Verified sample models:** `Qwen/Qwen3.6-35B-A3B`, `gemma-4-26b-a4b`, `gpt-oss-120b`, `gpt-oss-20b`, `Qwen/Qwen3-Embedding-8B`

> [!NOTE]
> **Honest caveat:** Asynchronous OpenAI Files/Batches API only — does not serve synchronous real-time `/v1/chat/completions`.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://api.batchrate.ai/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "Qwen/Qwen3.6-35B-A3B", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.batchrate.ai/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="Qwen/Qwen3.6-35B-A3B",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
