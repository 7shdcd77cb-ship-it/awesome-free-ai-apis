# Inception Labs (Mercury)

**Category:** [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) &nbsp;·&nbsp; **Tier:** 🎁 Trial &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://www.inceptionlabs.ai/](https://www.inceptionlabs.ai/)
- **Free offer (EN):** 100,000,000 free tokens on ultra-fast diffusion LLMs (Mercury / Mercury Coder), no card
- **Бесплатно (RU):** 100 000 000 бесплатных токенов на сверхбыстрые диффузионные LLM (Mercury / Mercury Coder) без карты
- **Limits & Quotas:** 1,000 RPM, 1M input TPM, 100K output TPM (one-time 100M token grant)
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **OpenAI Base URL:** `https://api.inceptionlabs.ai/v1`
- **Verified sample models:** `mercury`, `mercury-coder-small`

> [!NOTE]
> **Honest caveat:** Diffusion LLM excels at ~1,000 tok/s code edits & autocomplete.

## Quickstart (OpenAI-Compatible)

### curl

```bash
curl -sS https://api.inceptionlabs.ai/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "mercury", "messages": [{"role": "user", "content": "Hello!"}]}'
```

### Python (`openai` SDK)

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.inceptionlabs.ai/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="mercury",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---

[← All Flagship Providers](README.md) · [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) · [🏠 Home](../README.md)
