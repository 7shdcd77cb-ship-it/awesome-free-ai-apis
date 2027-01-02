# Groq

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🟢 Permanent &nbsp;·&nbsp; **Sign-up:** 🔑 OAuth &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://console.groq.com/](https://console.groq.com/)
- **Free offer (EN):** Ultra-fast LPU permanent free tier (no card): GPT-OSS 120B / 20B, Qwen 3.8 27B, Whisper STT
- **Бесплатно (RU):** Сверхбыстрый LPU-инференс навсегда без карты: GPT-OSS 120B / 20B, Qwen 3.8 27B, Whisper STT
- **Limits & Quotas:** 10 RPM, 100 req/day, 8K TPM, 200K tokens/day per chat model
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **API Base URL:** `https://api.groq.com/openai/v1`
- **Verified sample models:** `openai/gpt-oss-120b`, `openai/gpt-oss-20b`, `whisper-large-v3-turbo`

> [!NOTE]
> **Honest caveat:** Limits were cut in December 2026 (30 RPM and 1,000+ req/day before). Llama 3.3 70B and 3.1 8B were shut down on 2026-08-16.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://api.groq.com/openai/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "openai/gpt-oss-120b", "messages": [{"role": "user", "content": "Hello!"}]}'
```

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
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
