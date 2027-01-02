# Chutes AI

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🔁 Renewable &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://chutes.ai](https://chutes.ai)
- **Free offer (EN):** Decentralized Bittensor serverless raw open-weights (DeepSeek V3/R1, Hermes, Dolphin — free dev tier)
- **Бесплатно (RU):** Decentralized Bittensor serverless raw open-weights (DeepSeek V3/R1, Hermes, Dolphin — free dev tier)
- **Limits & Quotas:** Decentralized Bittensor serverless raw open-weights (DeepSeek V3/R1, Hermes, Dolphin — free dev tier)
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **API Base URL:** `https://llm.chutes.ai/v1`
- **Verified sample models:** `deepseek-ai/DeepSeek-V3-0324`, `NousResearch/Hermes-3-Llama-3.1-70B`

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://llm.chutes.ai/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "deepseek-ai/DeepSeek-V3-0324", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://llm.chutes.ai/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="deepseek-ai/DeepSeek-V3-0324",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
