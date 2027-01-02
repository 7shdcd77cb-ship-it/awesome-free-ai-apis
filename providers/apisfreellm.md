# APIsFreeLLM

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🔓 Keyless &nbsp;·&nbsp; **Sign-up:** 🔓 No account &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://apisfreellm.com/](https://apisfreellm.com/)
- **Free offer (EN):** Keyless OpenAI-compatible inference (no account, no API key, no card): 10M tokens/day or 10,000 requests/day per IP on hosted ~35B open-weight model `free-ai` (32K context, 16K max output).
- **Бесплатно (RU):** Бесплатный OpenAI-совместимый API без регистрации, ключа и карты: 10 млн токенов/день или 10 000 запросов/день на IP к ~35B модели `free-ai` (контекст 32K, вывод до 16K).
- **Limits & Quotas:** 10M tokens/day or 10K req/day per IP (resets 00:00 UTC); 1 RPS, 2 concurrent; 32K context / 16K output
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **API Base URL:** `https://api.apisfreellm.com/v1`
- **Verified sample models:** `free-ai`

> [!NOTE]
> **Honest caveat:** Single hosted open-weight route (`free-ai`); IP-scoped fair-use limits and placeholder Bearer key accepted by OpenAI SDKs.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://api.apisfreellm.com/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer free" \
  -d '{"model": "free-ai", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.apisfreellm.com/v1", api_key="free")
resp = client.chat.completions.create(
    model="free-ai",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
