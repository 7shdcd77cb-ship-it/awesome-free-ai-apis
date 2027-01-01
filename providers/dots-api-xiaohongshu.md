# Dots API (Xiaohongshu Dots Studio)

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🎁 Trial &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://dots.ai/platform/docs](https://dots.ai/platform/docs)
- **Free offer (EN):** Official APAC Xiaohongshu Dots Studio preview API (`dots3-note-prev`, 512K context) currently 100% free during preview with massive 60 RPM and 1,500,000 TPM limits via OpenAI & native Anthropic `/v1/messages`.
- **Бесплатно (RU):** Официальное APAC API от Xiaohongshu Dots Studio (`dots3-note-prev`, контекст 512K): полностью бесплатно в превью с огромными лимитами 60 RPM и 1,5 млн TPM через OpenAI и нативный Anthropic `/v1/messages`.
- **Limits & Quotas:** 60 RPM & 1,500,000 TPM per API key; 512K token context window
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** ✅ Yes (Claude Code ready)
- **API Base URL:** `https://note3-prev-api.askdiandian.com/v1`
- **Anthropic Base URL:** `https://note3-prev-api.askdiandian.com`
- **Verified sample models:** `dots3-note-prev`

> [!NOTE]
> **Honest caveat:** Preview free window — docs state billing resumption will be announced in advance; uses `api-key` header.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://note3-prev-api.askdiandian.com/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "dots3-note-prev", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://note3-prev-api.askdiandian.com/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="dots3-note-prev",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

## Claude Code Setup (Native Anthropic Endpoint)

```bash
export ANTHROPIC_BASE_URL="https://note3-prev-api.askdiandian.com"
export ANTHROPIC_AUTH_TOKEN="YOUR_FREE_API_KEY"
export ANTHROPIC_MODEL="dots3-note-prev"
claude
```

---
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
