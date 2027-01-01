# Grok for Builders

**Category:** [💻 Coding Agents, CLIs & AI IDEs](../categories/02-coding-agents-and-ides.md) &nbsp;·&nbsp; **Tier:** 🏛️ Grant &nbsp;·&nbsp; **Sign-up:** 📝 Apply &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://grok.com/builders](https://grok.com/builders)
- **Free offer (EN):** Free Grok developer & OSS builder perks for qualifying open-source and indie builders
- **Бесплатно (RU):** Бесплатный доступ и перки Grok для open-source разработчиков и инди-билдеров
- **Limits & Quotas:** Application-based builder tier
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **OpenAI Base URL:** `https://api.x.ai/v1`
- **Verified sample models:** `grok-4`

> [!NOTE]
> **Honest caveat:** Requires GitHub/builder verification.

## Quickstart (OpenAI-Compatible)

### curl

```bash
curl -sS https://api.x.ai/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "grok-4", "messages": [{"role": "user", "content": "Hello!"}]}'
```

### Python (`openai` SDK)

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.x.ai/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="grok-4",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---

[← All Flagship Providers](README.md) · [💻 Coding Agents, CLIs & AI IDEs](../categories/02-coding-agents-and-ides.md) · [🏠 Home](../README.md)
