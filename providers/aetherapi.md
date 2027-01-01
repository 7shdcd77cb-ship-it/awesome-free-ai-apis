# AetherAPI

**Category:** [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) &nbsp;·&nbsp; **Tier:** 🟢 Permanent &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://aetherapi.dev/](https://aetherapi.dev/)
- **Free offer (EN):** 16 dedicated `-free` open-weight flagship routes out of 167 models, no credit card
- **Бесплатно (RU):** 16 выделенных `-free` маршрутов открытых флагманов из 167 моделей, без карты
- **Limits & Quotas:** Free-tier fair-use RPM; OpenAI-compatible `/v1/chat/completions`
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **OpenAI Base URL:** `https://aetherapi.dev/v1`
- **Verified sample models:** `kimi-k3.1-pro-free`, `qwen4-35b-a3b-free`, `glm-5.3-flash-free`, `minimax-m3.1-flash-free`, `nemotron-3-ultra-550b-a55b-free`

> [!NOTE]
> **Honest caveat:** Separate from AetherComputee; verify active `-free` IDs via `/v1/models`.

## Quickstart (OpenAI-Compatible)

### curl

```bash
curl -sS https://aetherapi.dev/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "kimi-k3.1-pro-free", "messages": [{"role": "user", "content": "Hello!"}]}'
```

### Python (`openai` SDK)

```python
from openai import OpenAI

client = OpenAI(base_url="https://aetherapi.dev/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="kimi-k3.1-pro-free",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---

[← All Flagship Providers](README.md) · [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) · [🏠 Home](../README.md)
