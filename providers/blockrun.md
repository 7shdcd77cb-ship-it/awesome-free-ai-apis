# BlockRun

**Category:** [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) &nbsp;·&nbsp; **Tier:** 🔓 Keyless &nbsp;·&nbsp; **Sign-up:** 🔓 No account &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://blockrun.ai/free](https://blockrun.ai/free)
- **Free offer (EN):** Open-weight models free with zero account, zero key, and zero wallet required
- **Бесплатно (RU):** Открытые модели бесплатно без аккаунта, без API-ключа и без кошелька
- **Limits & Quotas:** Fair-use keyless inference; optional x402 micropayments for paid frontier models
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **OpenAI Base URL:** `https://blockrun.ai/api/v1`
- **Verified sample models:** `open-weight-free-tier`

> [!NOTE]
> **Honest caveat:** Public keyless tier has fair-use throttling during peak traffic.

## Quickstart (OpenAI-Compatible)

### curl

```bash
curl -sS https://blockrun.ai/api/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer free" \
  -d '{"model": "open-weight-free-tier", "messages": [{"role": "user", "content": "Hello!"}]}'
```

### Python (`openai` SDK)

```python
from openai import OpenAI

client = OpenAI(base_url="https://blockrun.ai/api/v1", api_key="free")
resp = client.chat.completions.create(
    model="open-weight-free-tier",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---

[← All Flagship Providers](README.md) · [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) · [🏠 Home](../README.md)
