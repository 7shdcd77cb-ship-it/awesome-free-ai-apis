# Kilo AI Gateway

**Category:** [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) &nbsp;·&nbsp; **Tier:** 🔓 Keyless &nbsp;·&nbsp; **Sign-up:** 🔓 No account &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://kilo.ai/](https://kilo.ai/)
- **Free offer (EN):** 11+ free open models with anonymous IP access (no account required) or free Kilo account
- **Бесплатно (RU):** 11+ бесплатных открытых моделей с анонимным доступом по IP (можно без регистрации) или с аккаунтом Kilo
- **Limits & Quotas:** Up to 200 req/hour per IP on free models
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **OpenAI Base URL:** `https://api.kilo.ai/api/gateway`
- **Verified sample models:** `nemotron-3.5-super-vl`, `nemotron-3-ultra-550b-a55b`, `minimax-m3.1-free`

> [!NOTE]
> **Honest caveat:** Free model lineup rotates periodically; check gateway catalog.

## Quickstart (OpenAI-Compatible)

### curl

```bash
curl -sS https://api.kilo.ai/api/gateway/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer free" \
  -d '{"model": "nemotron-3.5-super-vl", "messages": [{"role": "user", "content": "Hello!"}]}'
```

### Python (`openai` SDK)

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.kilo.ai/api/gateway", api_key="free")
resp = client.chat.completions.create(
    model="nemotron-3.5-super-vl",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---

[← All Flagship Providers](README.md) · [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) · [🏠 Home](../README.md)
