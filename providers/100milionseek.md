# 100milionseek

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🎁 Trial &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://100milionseek.top/](https://100milionseek.top/)
- **Free offer (EN):** 100,000,000 free tokens on signup for DeepSeek V4.1 Flash 1214 (198K context, 64K max output), no credit card
- **Бесплатно (RU):** 100 000 000 бесплатных токенов при регистрации на DeepSeek V4.1 Flash 1214 (контекст 198K, вывод до 64K), без карты
- **Limits & Quotas:** 100M one-time free tokens on deepseek-v4.1-flash-free; OpenAI-compatible /v1/chat/completions
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **API Base URL:** `https://100milionseek.top/v1`
- **Verified sample models:** `deepseek-v4.1-flash-free`

> [!NOTE]
> **Honest caveat:** One-time token grant scoped to deepseek-v4.1-flash-free; no native Anthropic /v1/messages endpoint.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://100milionseek.top/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "deepseek-v4.1-flash-free", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://100milionseek.top/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="deepseek-v4.1-flash-free",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
