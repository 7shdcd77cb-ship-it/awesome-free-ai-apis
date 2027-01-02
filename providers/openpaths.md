# OpenPaths

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🟢 Permanent &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://openpaths.io/api/free-llm](https://openpaths.io/api/free-llm)
- **Free offer (EN):** Open-source unified router with `$0/token` free routes (`openpaths/free` 1M context, `nvidia/deepseek-v4-flash`, and `or/*:free` catalog) usable immediately on empty balance via OpenAI & native Anthropic `/v1/messages`, no card.
- **Бесплатно (RU):** Open-source роутер с бесплатными `$0/token` маршрутами (`openpaths/free` с контекстом 1M, `nvidia/deepseek-v4-flash` и пул `or/*:free`), работающими при нулевом балансе через OpenAI и нативный Anthropic `/v1/messages` без карты.
- **Limits & Quotas:** Best-effort per-key rate limits on free routes; 1M context on `openpaths/free`
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** ✅ Yes (Claude Code ready)
- **API Base URL:** `https://openpaths.io/v1`
- **Anthropic Base URL:** `https://openpaths.io`
- **Verified sample models:** `openpaths/free`, `nvidia/deepseek-v4-flash`, `or/muse-ember-1.1:free`, `or/gemma-4-31b-it:free`, `or/gemma-4-26b-a4b-it:free`, `or/nemotron-3-nano-omni-30b-a3b-reasoning:free`

> [!NOTE]
> **Honest caveat:** Free routes are best-effort and share upstream capacity; paid models on the same key require credits.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://openpaths.io/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "openpaths/free", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://openpaths.io/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="openpaths/free",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

## Claude Code Setup (Native Anthropic Endpoint)

```bash
export ANTHROPIC_BASE_URL="https://openpaths.io"
export ANTHROPIC_AUTH_TOKEN="YOUR_FREE_API_KEY"
export ANTHROPIC_MODEL="openpaths/free"
claude
```

---
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
