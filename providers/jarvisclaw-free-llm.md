# JarvisClaw Free LLM API

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🟢 Permanent &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://jarvisclaw.ai/en/free-llm-api](https://jarvisclaw.ai/en/free-llm-api)
- **Free offer (EN):** Keyless, zero-signup OpenAI-compatible chat completions endpoint (model: auto/free) routing to open-weight reasoning models such as nvidia/nemotron-3-super-120b with CORS enabled for direct browser fetch calls (discovered via Habr & agent forums)
- **Бесплатно (RU):** Бесплатный OpenAI-совместимый Chat Completions API без регистрации и API-ключа (модель auto/free) с маршрутизацией на открытые reasoning-модели уровня nvidia/nemotron-3-super-120b и поддержкой CORS из браузера
- **Limits & Quotas:** Per-IP gateway RPM rate limits on shared open-weight pool; zero account or wallet needed for auto/free
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **API Base URL:** `https://api.jarvisclaw.ai/v1`
- **Verified sample models:** `auto/free`, `nvidia/nemotron-3-super-120b`

> [!NOTE]
> **Honest caveat:** Must omit the Authorization header completely on POST /v1/chat/completions (any placeholder Bearer token returns 401, and GET /v1/models requires an account key); paid models return HTTP 402 x402 USDC quotes.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://api.jarvisclaw.ai/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "auto/free", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.jarvisclaw.ai/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="auto/free",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
