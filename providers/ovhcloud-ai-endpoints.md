# OVHcloud AI Endpoints

**Category:** [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) &nbsp;·&nbsp; **Tier:** 🟢 Permanent &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://endpoints.ai.cloud.ovh.net/](https://endpoints.ai.cloud.ovh.net/)
- **Free offer (EN):** 25+ EU-hosted GDPR-compliant open models free with anonymous access or free OVH key (no card)
- **Бесплатно (RU):** 25+ открытых моделей на серверах в ЕС (GDPR) бесплатно — анонимно или с бесплатным ключом OVH
- **Limits & Quotas:** 2 RPM/IP/model anonymous; higher limits with free token
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **OpenAI Base URL:** `https://oai.endpoints.kepler.ai.cloud.ovh.net/v1`
- **Verified sample models:** `gpt-oss-120b`, `qwen3-coder`, `gemma-4-26b`

> [!NOTE]
> **Honest caveat:** Hosted strictly in Europe; low anonymous RPM so register free token for apps.

## Quickstart (OpenAI-Compatible)

### curl

```bash
curl -sS https://oai.endpoints.kepler.ai.cloud.ovh.net/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "gpt-oss-120b", "messages": [{"role": "user", "content": "Hello!"}]}'
```

### Python (`openai` SDK)

```python
from openai import OpenAI

client = OpenAI(base_url="https://oai.endpoints.kepler.ai.cloud.ovh.net/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="gpt-oss-120b",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---

[← All Flagship Providers](README.md) · [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) · [🏠 Home](../README.md)
