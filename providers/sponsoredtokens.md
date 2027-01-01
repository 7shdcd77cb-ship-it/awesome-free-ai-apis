# SponsoredTokens

**Category:** [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) &nbsp;·&nbsp; **Tier:** 🔁 Renewable &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://sponsoredtokens.com/](https://sponsoredtokens.com/)
- **Free offer (EN):** $5/week permanently across 231 Tier-0 models (incl. GLM-5.4 1M); 2 referrals unlock $15/week + Tier-1 frontier models (Opus 5.6, GPT-6.3 Astra, Gemini 4 Neon) up to $130/week
- **Бесплатно (RU):** $5/неделю навсегда на 231 модель Tier-0 (вкл. GLM-5.4 1M); 2 реферала открывают $15/нед и Tier-1 (Opus 5.6, GPT-6.3 Astra, Gemini 4 Neon), максимум до $130/нед
- **Limits & Quotas:** $5/wk base -> $15/wk (2 refs) -> $130/wk (25 refs); CLI wrapper for Claude Code, Codex, OpenCode, Cursor
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** ✅ Yes (Claude Code ready)
- **OpenAI Base URL:** `https://api.sponsoredtokens.com/v1`
- **Anthropic Base URL:** `https://api.sponsoredtokens.com`
- **Verified sample models:** `glm-5.4`, `claude-opus-5-6 (Tier 1)`, `gpt-6.3-astra (Tier 1)`, `gemini-4-neon (Tier 1)`

> [!NOTE]
> **Honest caveat:** Appends 1 sponsor line to outputs (ad-supported model).

## Quickstart (OpenAI-Compatible)

### curl

```bash
curl -sS https://api.sponsoredtokens.com/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "glm-5.4", "messages": [{"role": "user", "content": "Hello!"}]}'
```

### Python (`openai` SDK)

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.sponsoredtokens.com/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="glm-5.4",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

## Claude Code Setup (Native Anthropic Endpoint)

```bash
export ANTHROPIC_BASE_URL="https://api.sponsoredtokens.com"
export ANTHROPIC_AUTH_TOKEN="YOUR_FREE_API_KEY"
export ANTHROPIC_MODEL="glm-5.4"
claude
```

---

[← All Flagship Providers](README.md) · [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) · [🏠 Home](../README.md)
