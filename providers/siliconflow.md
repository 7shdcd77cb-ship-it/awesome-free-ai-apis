# SiliconFlow

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🟢 Permanent &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://www.siliconflow.com/](https://www.siliconflow.com/)
- **Free offer (EN):** Permanent $0 open-weight models + starter credit on signup
- **Бесплатно (RU):** Постоянно бесплатные open-weight модели + стартовый кредит при регистрации
- **Limits & Quotas:** Fixed per-model free RPM/TPM visible in console
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **API Base URL:** `https://api.siliconflow.com/v1`
- **Verified sample models:** `Qwen/Qwen3-8B`, `THUDM/GLM-4-9B`, `BAAI/bge-m3`

> [!NOTE]
> **Honest caveat:** Global `.com` requires email; `.cn` requires phone.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://api.siliconflow.com/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "Qwen/Qwen3-8B", "messages": [{"role": "user", "content": "Hello!"}]}'
```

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
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
