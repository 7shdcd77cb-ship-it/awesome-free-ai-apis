# ModelScope API-Inference (Alibaba)

**Category:** [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) &nbsp;·&nbsp; **Tier:** 🟢 Permanent &nbsp;·&nbsp; **Sign-up:** 📱 Phone &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://www.modelscope.cn/](https://www.modelscope.cn/)
- **Free offer (EN):** 20+ permanent free open-weight frontier models (Qwen, DeepSeek, GLM) hosted by Alibaba
- **Бесплатно (RU):** 20+ постоянно бесплатных открытых флагманов (Qwen, DeepSeek, GLM) от Alibaba
- **Limits & Quotas:** Daily free call quota (2,000 calls/day across models); dynamic concurrency
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **OpenAI Base URL:** `https://api-inference.modelscope.cn/v1`
- **Verified sample models:** `Qwen/Qwen3-235B`, `deepseek-ai/DeepSeek-V3`, `ZhipuAI/GLM-4.7`

> [!NOTE]
> **Honest caveat:** Requires ModelScope / Alibaba phone verification.

## Quickstart (OpenAI-Compatible)

### curl

```bash
curl -sS https://api-inference.modelscope.cn/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "Qwen/Qwen3-235B", "messages": [{"role": "user", "content": "Hello!"}]}'
```

### Python (`openai` SDK)

```python
from openai import OpenAI

client = OpenAI(base_url="https://api-inference.modelscope.cn/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="Qwen/Qwen3-235B",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---

[← All Flagship Providers](README.md) · [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) · [🏠 Home](../README.md)
