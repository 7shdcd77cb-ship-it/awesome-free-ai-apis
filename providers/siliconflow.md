# SiliconFlow

**Category:** [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) &nbsp;·&nbsp; **Tier:** 🟢 Permanent &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://www.siliconflow.com/](https://www.siliconflow.com/)
- **Free offer (EN):** Permanent $0 open-weight models + starter credit on signup
- **Бесплатно (RU):** Постоянно бесплатные open-weight модели + стартовый кредит при регистрации
- **Limits & Quotas:** Fixed per-model free RPM/TPM visible in console
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **OpenAI Base URL:** `https://api.siliconflow.com/v1`
- **Verified sample models:** `Qwen/Qwen3-8B`, `THUDM/GLM-4-9B`, `BAAI/bge-m3`

> [!NOTE]
> **Honest caveat:** Global `.com` requires email; `.cn` requires phone.

## Quickstart (OpenAI-Compatible)

### curl

```bash
curl -sS https://api.siliconflow.com/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "Qwen/Qwen3-8B", "messages": [{"role": "user", "content": "Hello!"}]}'
```

### Python (`openai` SDK)

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.siliconflow.com/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="Qwen/Qwen3-8B",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---

[← All Flagship Providers](README.md) · [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) · [🏠 Home](../README.md)
