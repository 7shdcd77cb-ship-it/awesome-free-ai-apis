# GitHub Models

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🟢 Permanent &nbsp;·&nbsp; **Sign-up:** 🔑 OAuth &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://github.com/](https://github.com/)
- **Free offer (EN):** Free OpenAI-compatible inference using any GitHub PAT (no credit card): GPT, DeepSeek, Llama, Grok, Mistral
- **Бесплатно (RU):** Бесплатный OpenAI-совместимый API по обычному GitHub PAT (без карты): GPT, DeepSeek, Llama, Grok, Mistral
- **Limits & Quotas:** 50–150 req/day depending on model tier (Low/High); Copilot tier raises caps
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **API Base URL:** `https://models.github.ai/inference`
- **Verified sample models:** `openai/gpt-5-mini`, `deepseek/deepseek-r1`, `meta/llama-3.3-70b-instruct`

> [!NOTE]
> **Honest caveat:** Tight 4K–8K token-per-request limits on free prototyping tier.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://models.github.ai/inference/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "openai/gpt-5-mini", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://models.github.ai/inference", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="openai/gpt-5-mini",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
