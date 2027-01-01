# BlockRun

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🔓 Keyless &nbsp;·&nbsp; **Sign-up:** 🔓 No account &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://blockrun.ai/free](https://blockrun.ai/free)
- **Free offer (EN):** Open-weight models free with zero account, zero key, and zero wallet required
- **Бесплатно (RU):** Открытые модели бесплатно без аккаунта, без API-ключа и без кошелька
- **Limits & Quotas:** Fair-use keyless inference; optional x402 micropayments for paid frontier models
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **API Base URL:** `https://blockrun.ai/api/v1`
- **Verified sample models:** `open-weight-free-tier`

> [!NOTE]
> **Honest caveat:** Public keyless tier has fair-use throttling during peak traffic.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://blockrun.ai/api/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer free" \
  -d '{"model": "open-weight-free-tier", "messages": [{"role": "user", "content": "Hello!"}]}'
```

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
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
