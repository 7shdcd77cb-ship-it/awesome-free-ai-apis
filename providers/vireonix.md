# Vireonix

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🔓 Keyless &nbsp;·&nbsp; **Sign-up:** 🔓 No account &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://vireonix.ai/](https://vireonix.ai/)
- **Free offer (EN):** Zero-account, zero-API-key OpenAI-compatible inference API (model: auto) with a 1M token context window routing to MiniMax M3.1 Flash / M3 and local fallback models; commercial resale explicitly permitted (discovered via Habr & OSS agent communities)
- **Бесплатно (RU):** Бесплатный OpenAI-совместимый LLM API без аккаунта и API-ключа (модель auto) с контекстом 1M токенов на базе MiniMax M3.1 Flash / M3 и локального фолбэка; разрешено коммерческое использование
- **Limits & Quotas:** 20,000,000 input tokens/hour and 200,000 output tokens/hour per IP (1M context window); HTTP 429 on quota hit with remaining-percentage response headers
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **API Base URL:** `https://vireonix.ai/v1`
- **Verified sample models:** `auto`, `minimax-m3.1-flash`, `minimax-m3`

> [!NOTE]
> **Honest caveat:** Send requests without an Authorization header; prompts/traces may be retained for service improvement, so avoid private code or sensitive data.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://vireonix.ai/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer free" \
  -d '{"model": "auto", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://vireonix.ai/v1", api_key="free")
resp = client.chat.completions.create(
    model="auto",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
