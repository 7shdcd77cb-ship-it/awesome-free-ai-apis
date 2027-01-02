# Nebius AI Builder Program

**Department:** [🏛️ No-Card Credit Bundles, Startup & OSS Grants](../departments/06-cloud-credits-and-grants/README.md) &nbsp;·&nbsp; **Tier:** 🎁 Trial &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://dev.nebius.com/builders](https://dev.nebius.com/builders)
- **Free offer (EN):** $125+ no-card AI builder bundle ($25 instant Nebius Cloud + $50 courses/quests + $50 Toloka + partner perks up to $400+)
- **Бесплатно (RU):** Пакет $125+ без карты ($25 сразу в Nebius Cloud + $50 за задания + $50 Toloka + партнёрские кредиты до $400+)
- **Limits & Quotas:** Applied Nebius credits do not expire; open to individual developers
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **API Base URL:** `https://api.studio.nebius.com/v1`
- **Verified sample models:** `DeepSeek`, `Qwen`, `Llama`, `FLUX`

> [!NOTE]
> **Honest caveat:** Full $400+ figure includes partner credits (Tavily, Toloka, etc.).

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://api.studio.nebius.com/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "DeepSeek", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.studio.nebius.com/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="DeepSeek",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---
[← All Flagships](README.md) · [🏛️ No-Card Credit Bundles, Startup & OSS Grants](../departments/06-cloud-credits-and-grants/README.md) · [🏠 Home](../README.md)
