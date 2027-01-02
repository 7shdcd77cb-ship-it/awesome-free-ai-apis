# NVIDIA NIM (build.nvidia.com)

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🟢 Permanent &nbsp;·&nbsp; **Sign-up:** 📱 Phone &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://build.nvidia.com/](https://build.nvidia.com/)
- **Free offer (EN):** Free developer API access to 100+ flagship open-weight LLMs, VLMs, Nemotron, GLM, DeepSeek, MiniMax
- **Бесплатно (RU):** Бесплатный API разработчика к 100+ топовым open-weight моделям (Nemotron, GLM, DeepSeek, MiniMax, VLM)
- **Limits & Quotas:** ~40 RPM per key (varies by model); prototyping/dev tier
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **API Base URL:** `https://integrate.api.nvidia.com/v1`
- **Verified sample models:** `z-ai/glm-5.3-flash`, `minimaxai/minimax-m3.1`, `nvidia/nemotron-3-ultra`

> [!NOTE]
> **Honest caveat:** Phone verification required on NVIDIA Developer account; for development/testing.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://integrate.api.nvidia.com/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "z-ai/glm-5.3-flash", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://integrate.api.nvidia.com/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="z-ai/glm-5.3-flash",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
