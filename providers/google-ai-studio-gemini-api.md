# Google AI Studio (Gemini API)

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🟢 Permanent &nbsp;·&nbsp; **Sign-up:** 🔑 OAuth &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://aistudio.google.com/](https://aistudio.google.com/)
- **Free offer (EN):** Permanent free Gemini API tier (no credit card): Gemini Flash & Flash-Lite models + 1M context + multimodal vision/audio
- **Бесплатно (RU):** Постоянный бесплатный тариф Gemini API без карты: семейства Flash / Flash-Lite, контекст до 1M, зрение и аудио
- **Limits & Quotas:** Per-model RPM/RPD shown live in AI Studio console (typically 5–15 RPM, 100–1,000 RPD)
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **API Base URL:** `https://generativelanguage.googleapis.com/v1beta/openai/`
- **Verified sample models:** `gemini-3.8-flash`, `gemini-3-flash-preview`, `gemini-3.1-flash-lite`

> [!NOTE]
> **Honest caveat:** Prompts on the free tier may be used to improve Google products; EEA/UK restrictions can apply to free tier.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://generativelanguage.googleapis.com/v1beta/openai/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "gemini-3.8-flash", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://generativelanguage.googleapis.com/v1beta/openai/", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="gemini-3.8-flash",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
