# Superlinked SIE Serverless

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🎁 Trial &nbsp;·&nbsp; **Sign-up:** 🔑 OAuth &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://superlinked.com/serverless/quickstart](https://superlinked.com/serverless/quickstart)
- **Free offer (EN):** $20 in free credits for every new account (no card) plus up to $100 in additional launch credits for teams
- **Бесплатно (RU):** $20 бесплатных кредитов каждому новому аккаунту (без карты) + до $100 дополнительных стартовых кредитов для команд
- **Limits & Quotas:** $20 one-time starter balance across OpenAI-compatible chat, Anthropic /v1/messages, embeddings, reranking, and PDF-to-Markdown
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** ✅ Yes (Claude Code ready)
- **API Base URL:** `https://api.superlinked.com/v1`
- **Anthropic Base URL:** `https://api.superlinked.com`
- **Verified sample models:** `Qwen/Qwen3.8-27B-FP8`

> [!NOTE]
> **Honest caveat:** New accounts pass a short automated browser check before credits arrive; select the US region when creating API keys (EU inference is not yet active).

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://api.superlinked.com/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "Qwen/Qwen3.8-27B-FP8", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.superlinked.com/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="Qwen/Qwen3.8-27B-FP8",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

## Claude Code Setup (Native Anthropic Endpoint)

```bash
export ANTHROPIC_BASE_URL="https://api.superlinked.com"
export ANTHROPIC_AUTH_TOKEN="YOUR_FREE_API_KEY"
export ANTHROPIC_MODEL="Qwen/Qwen3.8-27B-FP8"
claude
```

---
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
