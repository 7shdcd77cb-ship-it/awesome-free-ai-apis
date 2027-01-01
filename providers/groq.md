# Groq

**Category:** [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) &nbsp;·&nbsp; **Tier:** 🟢 Permanent &nbsp;·&nbsp; **Sign-up:** 🔑 OAuth &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://console.groq.com/](https://console.groq.com/)
- **Free offer (EN):** Ultra-fast LPU permanent free tier (no card): GPT-OSS 120B, Qwen, Llama 3.3 70B, Whisper STT
- **Бесплатно (RU):** Сверхбыстрый LPU-инференс навсегда без карты: GPT-OSS 120B, Qwen, Llama 3.3 70B, Whisper STT
- **Limits & Quotas:** 30 RPM, 6K–12K TPM, 1,000–14,400 RPD depending on model
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **OpenAI Base URL:** `https://api.groq.com/openai/v1`
- **Verified sample models:** `openai/gpt-oss-120b`, `llama-3.3-70b-versatile`, `whisper-large-v3-turbo`

> [!NOTE]
> **Honest caveat:** Strict TPM caps on free tier; ideal for low-latency chat & fast tool calls.

## Quickstart (OpenAI-Compatible)

### curl

```bash
curl -sS https://api.groq.com/openai/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "openai/gpt-oss-120b", "messages": [{"role": "user", "content": "Hello!"}]}'
```

### Python (`openai` SDK)

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.groq.com/openai/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="openai/gpt-oss-120b",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---

[← All Flagship Providers](README.md) · [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) · [🏠 Home](../README.md)
