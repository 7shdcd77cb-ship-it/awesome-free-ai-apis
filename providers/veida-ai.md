# Veida AI

**Department:** [🎨 Multimodal Media (Audio, Image, Video & 3D)](../departments/04-multimodal-media/README.md) &nbsp;·&nbsp; **Tier:** 🟢 Permanent &nbsp;·&nbsp; **Sign-up:** 🔑 OAuth &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://veida.ai/](https://veida.ai/)
- **Free offer (EN):** Unlimited free AI image generation & natural-language photo editing on Veida AI Image v1 (0 credits after Google sign-in, first image keyless, no card) + 172 free first-month credits (4 start + 8 signup + 160 daily check-ins) for GPT Image 2/2.6, Nano Banana 2/3, Seedream 5.5 & Qwen Image 3 up to 4K
- **Бесплатно (RU):** Unlimited free AI image generation & natural-language photo editing on Veida AI Image v1 (0 credits after Google sign-in, first image keyless, no card) + 172 free first-month credits (4 start + 8 signup + 160 daily check-ins) for GPT Image 2/2.6, Nano Banana 2/3, Seedream 5.5 & Qwen Image 3 up to 4K
- **Limits & Quotas:** Unlimited Veida AI Image v1 generations & photo edits (no counter); 172 free credits in month 1 for frontier models; OpenAI SDK, REST API & Streamable HTTP MCP server
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **API Base URL:** `https://veida.ai/api/mcp`
- **Verified sample models:** `Veida AI Image v1`, `Qwen Image 3`, `Seedream 5.5`, `Nano Banana 3`, `GPT Image 2.6`

> [!NOTE]
> **Honest caveat:** Unlimited $0 quota applies to Veida AI Image v1; frontier models (GPT Image 2.6, Nano Banana 3, Seedream 5.5) consume credits; strict SFW policy.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://veida.ai/api/mcp/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "Veida AI Image v1", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://veida.ai/api/mcp", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="Veida AI Image v1",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---
[← All Flagships](README.md) · [🎨 Multimodal Media (Audio, Image, Video & 3D)](../departments/04-multimodal-media/README.md) · [🏠 Home](../README.md)
