# Free.ai API

**Category:** [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) &nbsp;·&nbsp; **Tier:** 🔓 Keyless &nbsp;·&nbsp; **Sign-up:** 🔓 No account &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://free.ai/](https://free.ai/)
- **Free offer (EN):** Zero-signup, keyless OpenAI-compatible `/v1/chat/completions` endpoint with 12 free open-model aliases (32K context)
- **Бесплатно (RU):** OpenAI-совместимый `/v1/chat/completions` вообще без регистрации и API-ключа (12 бесплатных алиасов, контекст 32K)
- **Limits & Quotas:** 32K context, instant keyless POST (~350ms latency); fair-use IP rate limits
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **OpenAI Base URL:** `https://api.free.ai/v1`
- **Verified sample models:** `auto`, `qwen4-35b`, `qwen7b`

> [!NOTE]
> **Honest caveat:** Public shared endpoint — do not send sensitive/private data.

## Quickstart (OpenAI-Compatible)

### curl

```bash
curl -sS https://api.free.ai/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer free" \
  -d '{"model": "auto", "messages": [{"role": "user", "content": "Hello!"}]}'
```

### Python (`openai` SDK)

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.free.ai/v1", api_key="free")
resp = client.chat.completions.create(
    model="auto",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---

[← All Flagship Providers](README.md) · [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) · [🏠 Home](../README.md)
