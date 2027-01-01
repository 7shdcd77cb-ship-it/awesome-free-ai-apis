# PiRouter

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🟢 Permanent &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://pirouter.ai/](https://pirouter.ai/)
- **Free offer (EN):** Free tier with 100 RPM & 63 live OpenAI-compatible models
- **Limits & Quotas:** Live /v1/models: 63
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **API Base URL:** `https://api.pirouter.ai/v1`

> [!NOTE]
> **Honest caveat:** pirouter is an LLM router with one API for text and image models, including GPT-6.3 Astra Free API, GPT-6.2 Sol Free, and Gemini 4 Carbon. Set provide (live /v1/models: 63)

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://api.pirouter.ai/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "<model-id>", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.pirouter.ai/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="<model-id>",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
