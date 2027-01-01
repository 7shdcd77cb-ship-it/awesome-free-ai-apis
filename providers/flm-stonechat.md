# FLM (flm.stonech.at)

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🔓 Keyless &nbsp;·&nbsp; **Sign-up:** 🔓 No account &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://flm.stonech.at/](https://flm.stonech.at/)
- **Free offer (EN):** Permanent keyless OpenAI-compatible chat completions API with zero signup and zero API key: 10M tokens/day and 20,000 requests/day per IP at 60 RPM via automatic model routing.
- **Бесплатно (RU):** Постоянный OpenAI-совместимый API без аккаунта и ключа: 10 млн токенов/день и 20 000 запросов/день на IP при 60 RPM с автовыбором модели.
- **Limits & Quotas:** 10M tokens/day, 20,000 req/day, 60 RPM per IP (resets 00:00 UTC); max 65,536 input / 8,192 output tokens
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **API Base URL:** `https://flm.stonech.at/v1`
- **Verified sample models:** `auto`

> [!NOTE]
> **Honest caveat:** Backend model is selected automatically (`auto`; custom model names are ignored); community-operated relay, avoid sending sensitive data.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://flm.stonech.at/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer free" \
  -d '{"model": "auto", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://flm.stonech.at/v1", api_key="free")
resp = client.chat.completions.create(
    model="auto",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
