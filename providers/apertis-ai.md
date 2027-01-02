# Apertis AI

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🟢 Permanent &nbsp;·&nbsp; **Sign-up:** 🔑 OAuth &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://apertis.ai/models](https://apertis.ai/models)
- **Free offer (EN):** 257-model unified gateway with 6 permanent $0 free open-weight routes (Nemotron 3.5 Super VL 1M, Nemotron 3 Ultra 550B 1M, Nemotron 3.5 Lightning 1M, Gemma 4 31B/26B), GitHub OAuth, OpenAI & native Anthropic `/v1/messages`.
- **Бесплатно (RU):** Единый шлюз на 257 моделей с 6 постоянными бесплатными open-weight маршрутами (Nemotron 3.5 Super VL 1M, Nemotron 3 Ultra 550B 1M, Gemma 4 31B/26B), вход через GitHub OAuth, OpenAI и нативный Anthropic `/v1/messages`.
- **Limits & Quotas:** 6 permanent free routes ($0 input / $0 output) up to 1M context; fair-use RPM
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** ✅ Yes (Claude Code ready)
- **API Base URL:** `https://api.apertis.ai/v1`
- **Anthropic Base URL:** `https://api.apertis.ai`
- **Verified sample models:** `gemma-4-26b-a4b-it:free`, `gemma-4-31b-it:free`, `nemotron-3.5-super-vl`, `nemotron-3-ultra-550b-a55b`, `nemotron-3.5-lightning`, `nemotron-3-nano-omni-30b-a3b-reasoning`

> [!NOTE]
> **Honest caveat:** Only the 6 models marked Free in catalog are $0; remaining 251 models bill per token.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://api.apertis.ai/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "gemma-4-26b-a4b-it:free", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.apertis.ai/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="gemma-4-26b-a4b-it:free",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

## Claude Code Setup (Native Anthropic Endpoint)

```bash
export ANTHROPIC_BASE_URL="https://api.apertis.ai"
export ANTHROPIC_AUTH_TOKEN="YOUR_FREE_API_KEY"
export ANTHROPIC_MODEL="gemma-4-26b-a4b-it:free"
claude
```

---
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
