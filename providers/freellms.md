# FreeLLMs

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🔓 Keyless &nbsp;·&nbsp; **Sign-up:** 🔓 No account &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://freellms.net/](https://freellms.net/)
- **Free offer (EN):** Keyless community OpenAI-compatible chat endpoint + 14 keyless MCP SSE tools
- **Бесплатно (RU):** Публичный OpenAI-совместимый чат-эндпоинт без ключа + 14 бесплатных MCP SSE инструментов
- **Limits & Quotas:** Shared community rate limits per IP
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **API Base URL:** `https://freellms.net/v1`
- **Verified sample models:** `free-community-models`

> [!NOTE]
> **Honest caveat:** Community-run shared endpoint; use for testing/MCP experiments only.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://freellms.net/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer free" \
  -d '{"model": "free-community-models", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://freellms.net/v1", api_key="free")
resp = client.chat.completions.create(
    model="free-community-models",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
