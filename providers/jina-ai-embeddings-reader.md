# Jina AI (Embeddings & Reader)

**Category:** [🔎 Scrapers, AI Search, OCR & MCP](../categories/05-scrapers-search-and-mcp.md) &nbsp;·&nbsp; **Tier:** 🟢 Permanent &nbsp;·&nbsp; **Sign-up:** 🔓 No account &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://jina.ai/](https://jina.ai/)
- **Free offer (EN):** Free auto-generated API key (10M starter tokens) for Reader (`r.jina.ai`), Search (`s.jina.ai`), Embeddings v4, and Reranker
- **Бесплатно (RU):** Бесплатный автоключ (10M стартовых токенов) на Reader (`r.jina.ai`), Search (`s.jina.ai`), Embeddings v4 и Reranker
- **Limits & Quotas:** 100 RPM / 100K TPM on free key; keyless `r.jina.ai/` at 20 RPM
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **OpenAI Base URL:** `https://api.jina.ai/v1`
- **Verified sample models:** `jina-embeddings-v4`, `jina-reranker-v2`, `r.jina.ai`

> [!NOTE]
> **Honest caveat:** Keyless Reader is rate-limited per IP; grab free key on homepage for higher throughput.

## Quickstart (OpenAI-Compatible)

### curl

```bash
curl -sS https://api.jina.ai/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer free" \
  -d '{"model": "jina-embeddings-v4", "messages": [{"role": "user", "content": "Hello!"}]}'
```

### Python (`openai` SDK)

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.jina.ai/v1", api_key="free")
resp = client.chat.completions.create(
    model="jina-embeddings-v4",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---

[← All Flagship Providers](README.md) · [🔎 Scrapers, AI Search, OCR & MCP](../categories/05-scrapers-search-and-mcp.md) · [🏠 Home](../README.md)
