# Aqua API

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🔁 Renewable &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://aquadevs.com/plan](https://aquadevs.com/plan)
- **Free offer (EN):** $0/mo Aqua Surface & Aqua Current plans: 30M tokens/day across 34+ standard text models (plus 6+ image, audio, URL extract & web search) and 5M tokens/day on 16 premium models, no card.
- **Бесплатно (RU):** Бесплатные тарифы Aqua Surface и Current ($0/мес): 30 млн токенов/день на 34+ текстовых моделях (плюс фото, аудио и веб-поиск) и 5 млн/день на 16 премиум-моделях без карты.
- **Limits & Quotas:** 30M tokens/day standard (Aqua Surface) + 5M tokens/day premium (Aqua Current); 45 live models
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **API Base URL:** `https://api.aquadevs.com/v1`
- **Verified sample models:** `deepseek-v4.1-flash-1214`, `glm-5.3`, `qwen-3.8-27b`, `qwen-3.8-flash`, `minimax-m3.1`, `step-5`, `gpt-oss`

> [!NOTE]
> **Honest caveat:** Aqua Current premium allowance is marked as a limited-time offer; standard Surface 30M/day tier is free.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://api.aquadevs.com/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "deepseek-v4.1-flash-1214", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.aquadevs.com/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="deepseek-v4.1-flash-1214",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
