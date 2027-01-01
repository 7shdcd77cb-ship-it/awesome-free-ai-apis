<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.png">
  <img alt="Awesome Free AI & Dev APIs by иишко (@AlStack): 3,992 live-verified free AI APIs, web scrapers, SERP, coding agents, sandboxes & cloud grants" src="assets/banner-light.png" width="100%">
</picture>

<br/>

[![Awesome](https://awesome.re/badge-flat2.svg)](https://github.com/7shdcd77cb-ship-it/awesome-free-ai-apis)
[![Stars](https://img.shields.io/github/stars/7shdcd77cb-ship-it/awesome-free-ai-apis?style=flat-square&logo=github&color=10B981)](https://github.com/7shdcd77cb-ship-it/awesome-free-ai-apis/stargazers)
[![Verified Free](https://img.shields.io/badge/verified_free-3,992-10B981?style=flat-square)](#%EF%B8%8F-9-departments--full-directory)
[![No Card](https://img.shields.io/badge/no_credit_card-3,918-10B981?style=flat-square)](providers/no-card.md)
[![Parsing & SERP](https://img.shields.io/badge/parsing_%26_SERP-567-06B6D4?style=flat-square)](departments/02-parsing-scraping-search/README.md)
[![Keyless](https://img.shields.io/badge/keyless_$0-1,370-06B6D4?style=flat-square)](providers/keyless.md)
[![Claude Code](https://img.shields.io/badge/Claude_Code-65-D97757?style=flat-square)](providers/anthropic-compatible.md)
[![Last Verified](https://img.shields.io/badge/verified-2027--01--01-0F766E?style=flat-square)](VERIFICATION.md)
[![Truth Audit](https://img.shields.io/badge/anti--BS_audit-VERIFICATION.md-10B981?style=flat-square)](VERIFICATION.md)
[![Checks](https://img.shields.io/github/actions/workflow/status/7shdcd77cb-ship-it/awesome-free-ai-apis/checks.yml?branch=main&style=flat-square&label=checks&logo=github)](https://github.com/7shdcd77cb-ship-it/awesome-free-ai-apis/actions/workflows/checks.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-1E293B?style=flat-square)](LICENSE)

[![Telegram @AlStack](https://img.shields.io/badge/Telegram-@AlStack_(иишко)-26A5E4?style=for-the-badge&logo=telegram&logoColor=white)](https://t.me/AlStack)
[![Free API @iishkoai](https://img.shields.io/badge/Free_AI_Bot-@iishkoai-10B981?style=for-the-badge&logo=telegram&logoColor=white)](https://t.me/iishkoai)
[![Русская версия](https://img.shields.io/badge/🇷🇺_Читать_на_русском-README.ru.md-1E293B?style=for-the-badge)](README.ru.md)

**[📂 9 Departments](#-9-departments--full-directory)** &nbsp;·&nbsp;
**[🔎 Parsing & SERP (567)](departments/02-parsing-scraping-search/README.md)** &nbsp;·&nbsp;
**[🔑 Flagships (182)](providers/README.md)** &nbsp;·&nbsp;
**[✅ Truth Audit](VERIFICATION.md)** &nbsp;·&nbsp;
**[🔓 Keyless (1370)](providers/keyless.md)** &nbsp;·&nbsp;
**[🤖 Claude Code](guides/claude-code-with-free-models.md)** &nbsp;·&nbsp;
**[💻 Local & OSS](departments/09-local-and-selfhosted-oss/README.md)** &nbsp;·&nbsp;
**[🪦 Graveyard](changelog/graveyard.md)**

<sub>⭐ Star this repo if it cuts your API & cloud bills to $0. Curated &amp; updated daily by <a href="https://t.me/AlStack"><b>иишко (@AlStack)</b></a>.</sub>

</div>

---

## ⚡ What is this?

The largest **live HTTP-verified** open-source catalog of free AI APIs, web parsing & scraping infrastructure, keyless public data APIs, coding agents, sandboxes, free VPS/GPU tiers, backend infra, and cloud grants — structured cleanly into **9 departments and 29 focused sub-catalogs** so you can find any free endpoint in seconds.

- 🔑 **`3,992` live-verified free services** — **`3,918` require NO credit card** and **`1,370` work keyless / zero sign-up**.
- 🔎 **Supercharged Parsing Department (`567` live APIs):** AI search, SERP JSON, anti-bot scrapers, headless browsers, PDF/OCR extractors, social/news/job/transcript feeds, proxies, DNS/WHOIS & GeoIP — plus our [`$0 Parsing Playbook`](guides/parsing-and-scraping-stack.md) and runnable scraper script.
- ⭐ **`182` hand-audited Flagship cards** (`providers/*.md`) with Base URLs, model IDs, real limits, curl, Python & Claude Code configs.
- 🤖 **`65` native Anthropic-compatible providers** ready for **Claude Code** (`ANTHROPIC_BASE_URL`).
- 🧹 **Zero dead links, zero affiliate spam, zero QQ/Linux.do traps:** every URL live-checked on `2027-01-01`; dead/nerfed free tiers and blocked relays live honestly in [`changelog/graveyard.md`](changelog/graveyard.md).
- 🤖 **Machine-readable for AI agents:** [`data/catalog.json`](data/catalog.json), [`data/catalog.csv`](data/catalog.csv), per-department `data/by_department/*.json`, and [`llms.txt`](llms.txt).

> [!TIP]
> **10-second smoke test (zero signup):** run `bash examples/curl/keyless.sh` (hits `api.free.ai`) or `python3 examples/python/free_web_scraper.py --hn "open source llm"` (hits keyless HN Algolia + Jina Reader + Frankfurter FX).

---

## 📂 9 Departments — Full Directory (3,992 Live-Verified Entries)

Organized cleanly by department folder so every domain has focused tables and its own JSON export under `data/by_department/`.

| Department | Live | No Card | Keyless | Sub-Sections |
|---|---:|---:|---:|---|
| **[🧠 LLM Inference & Multi-Model Gateways](departments/01-llm-inference/README.md)** | **536** | 522 | 31 | [Keyless](departments/01-llm-inference/keyless-and-permanent.md) · [Renewable Credits](departments/01-llm-inference/renewable-and-gateways.md) · [Trial Credits](departments/01-llm-inference/trials-and-regional.md) · [Embeddings](departments/01-llm-inference/embeddings-and-rerank.md) |
| **[🔎 Parsing, Web Scraping, SERP, OCR & Proxies](departments/02-parsing-scraping-search/README.md)** | **567** | 559 | 189 | [AI Web Search](departments/02-parsing-scraping-search/ai-search-and-serp.md) · [Web Scrapers](departments/02-parsing-scraping-search/scrapers-and-headless.md) · [PDF](departments/02-parsing-scraping-search/pdf-ocr-and-documents.md) · [Social](departments/02-parsing-scraping-search/social-news-and-feeds.md) · [Free Proxies](departments/02-parsing-scraping-search/proxies-and-unblockers.md) |
| **[💻 Coding Agents, AI Coworkers, CLIs & IDEs](departments/03-coding-agents-ide/README.md)** | **224** | 212 | 45 | [Terminal](departments/03-coding-agents-ide/cli-and-terminal.md) · [AI IDEs](departments/03-coding-agents-ide/ides-and-editors.md) · [AI Coworkers](departments/03-coding-agents-ide/app-builders-and-review.md) |
| **[🎨 Multimodal Media (Audio, Image, Video & 3D)](departments/04-multimodal-media/README.md)** | **553** | 549 | 111 | [Audio](departments/04-multimodal-media/audio-tts-stt-music.md) · [Image Generation](departments/04-multimodal-media/image-and-vision.md) · [Video Generation](departments/04-multimodal-media/video-and-3d.md) |
| **[🖥️ Compute, Agent Sandboxes, VPS & GPU Cloud](departments/05-compute-vps-sandboxes/README.md)** | **317** | 300 | 38 | [Agent Sandboxes](departments/05-compute-vps-sandboxes/agent-sandboxes-microvms.md) · [Always-Free VPS](departments/05-compute-vps-sandboxes/free-vps-and-paas.md) · [Free GPUs](departments/05-compute-vps-sandboxes/gpu-and-serverless-compute.md) |
| **[🏛️ No-Card Credit Bundles, Startup & OSS Grants](departments/06-cloud-credits-and-grants/README.md)** | **124** | 110 | 0 | [No-Card Credit Bundles](departments/06-cloud-credits-and-grants/nocard-credit-bundles.md) · [Startup](departments/06-cloud-credits-and-grants/startup-oss-research-grants.md) |
| **[🛠️ Backend, Databases, Vector DBs, Auth, Mail & MCP](departments/07-backend-data-infra/README.md)** | **602** | 598 | 76 | [Serverless SQL/NoSQL](departments/07-backend-data-infra/databases-and-vectors.md) · [Email](departments/07-backend-data-infra/email-auth-and-messaging.md) · [Object Storage](departments/07-backend-data-infra/storage-cdn-and-edge.md) · [Hosted MCP](departments/07-backend-data-infra/monitoring-mcp-and-utils.md) |
| **[🌍 Public Data, Finance, Crypto, Maps, Science & OSINT](departments/08-public-data-osint-finance/README.md)** | **622** | 621 | 433 | [Crypto](departments/08-public-data-osint-finance/finance-crypto-and-markets.md) · [Maps](departments/08-public-data-osint-finance/geo-maps-weather-and-osint.md) · [Science](departments/08-public-data-osint-finance/academic-science-and-gov.md) · [Public API Directories](departments/08-public-data-osint-finance/directories-and-trackers.md) |
| **[🔓 Local AI Runners & Self-Hosted OSS Gateways/Scrapers](departments/09-local-and-selfhosted-oss/README.md)** | **447** | 447 | 447 | [Local LLM](departments/09-local-and-selfhosted-oss/local-runners.md) · [OSS Multi-Provider Routers](departments/09-local-and-selfhosted-oss/oss-gateways-and-tools.md) |

---

## 🧭 Pick Your Path

| I want… | Start here | Next step |
|---|---|---|
| 🚀 **A working free LLM call in 2 minutes** | [Quickstart](guides/quickstart.md) | [`examples/python/failover_router.py`](examples/python/failover_router.py) |
| 🔎 **Build a $0 scraper, SERP or OSINT pipeline** | [Parsing & Scraping Playbook](guides/parsing-and-scraping-stack.md) | [Parsing Department (567)](departments/02-parsing-scraping-search/README.md) |
| 🔓 **Zero-signup / keyless endpoints right now** | [Keyless Index (1370)](providers/keyless.md) | [`examples/python/free_web_scraper.py`](examples/python/free_web_scraper.py) |
| 🤖 **Free models inside Claude Code** | [Claude Code Guide](guides/claude-code-with-free-models.md) | [Anthropic-Compatible (65)](providers/anthropic-compatible.md) |
| 🛠️ **OpenCode / Cline / Cursor / Codex / Aider** | [Coding Tools Setup](guides/coding-tools.md) | [Coding Agents Dept](departments/03-coding-agents-ide/README.md) |
| 🎁 **Big No-Card Cloud Credits & OSS Grants** | [No-Card Bundles](departments/06-cloud-credits-and-grants/nocard-credit-bundles.md) | [Startup & OSS Grants](departments/06-cloud-credits-and-grants/startup-oss-research-grants.md) |
| 🖥️ **Free VPS, Agent Sandboxes & Free GPUs** | [Compute & Sandboxes Dept](departments/05-compute-vps-sandboxes/README.md) | [Backend & DBs Dept](departments/07-backend-data-infra/README.md) |
| 💻 **100% Private Local AI & OSS Scrapers** | [Local & OSS Dept](departments/09-local-and-selfhosted-oss/README.md) | [OSS Scrapers & Routers](departments/09-local-and-selfhosted-oss/oss-gateways-and-tools.md) |

---

## 🟢 Flagship Keyless & Permanent Free LLM APIs (27)

| Provider | What's Free | Limits | Sign-up | OpenAI | Anthropic | Sample Models |
|---|---|---|---|---|---|---|
| **[AetherAPI](providers/aetherapi.md)** | 16 dedicated `-free` open-weight flagship routes out of 167 models, no credit card | Free-tier fair-use RPM; OpenAI-compatible `/v1/chat/completions` | ✉️ Email | ✅ | — | `kimi-k3.1-pro-free, qwen4-35b-a3b-free, glm-5…` |
| **[BlockRun](providers/blockrun.md)** | Open-weight models free with zero account, zero key, and zero wallet required | Fair-use keyless inference; optional x402 micropayments for paid fronti… | 🔓 No account | ✅ | — | `open-weight-free-tier` |
| **[Cloudflare Workers AI](providers/cloudflare-workers-ai.md)** | 10,000 free Neurons/day across 50+ text, vision, embedding, speech, and image models (no card) | 10,000 Neurons/day resetting at 00:00 UTC | ✉️ Email | ✅ | — | `@cf/openai/gpt-oss-120b, @cf/qwen/qwen3-30b-a…` |
| **[Cohere](providers/cohere.md)** | Permanent free Trial API key (no card): Command A/R+, Embed v4, and industry-leading Rerank 3.5 | 20 RPM, 1,000 API calls/month | ✉️ Email | ✅ | — | `command-a-03-2025, embed-v4.0, rerank-v3.5` |
| **[FLOPMesh](providers/flopmesh.md)** | Anonymous zero-signup OpenAI-compatible inference across calibrated GPUs on the decentralized FLOP testnet | Mint up to 3 free keys/24h per IP via POST /v1/free/keys; 30 RPM and 4… | 🔓 No account | ✅ | — | `—` |
| **[Free.ai API](providers/free-ai-api.md)** | Zero-signup, keyless OpenAI-compatible `/v1/chat/completions` endpoint with 12 free open-model aliases (32K c… | 32K context, instant keyless POST (~350ms latency); fair-use IP rate li… | 🔓 No account | ✅ | — | `auto, qwen4-35b, qwen7b` |
| **[FreeInference](providers/freeinference.md)** | Permanent free OpenAI + native Anthropic endpoint for open models (no card) | No published hard daily cap; fair-use concurrency | ✉️ Email | ✅ | ✅ | `glm-5.3-flash, qwen3-coder` |
| **[FreeLLMs](providers/freellms.md)** | Keyless community OpenAI-compatible chat endpoint + 14 keyless MCP SSE tools | Shared community rate limits per IP | 🔓 No account | ✅ | — | `free-community-models` |
| **[GitHub Models](providers/github-models.md)** | Free OpenAI-compatible inference using any GitHub PAT (no credit card): GPT, DeepSeek, Llama, Grok, Mistral | 50–150 req/day depending on model tier (Low/High); Copilot tier raises… | 🔑 OAuth | ✅ | — | `openai/gpt-5-mini, deepseek/deepseek-r1, meta…` |
| **[Google AI Studio (Gemini API)](providers/google-ai-studio-gemini-api.md)** | Permanent free Gemini API tier (no credit card): Gemini Flash & Flash-Lite models + 1M context + multimodal v… | Per-model RPM/RPD shown live in AI Studio console (typically 5–15 RPM,… | 🔑 OAuth | ✅ | — | `gemini-3.8-flash, gemini-3-flash-preview, gem…` |
| **[GrexLabs](providers/grexlabs.md)** | 30 free-marked `:free` routes out of 304 models + $5 bonus on email verification, no card | Free `sk-gl-` key unlocked on signup; `auto:free` smart router included | ✉️ Email | ✅ | — | `auto:free, deepseek/deepseek-v4:free, moonsho…` |
| **[Groq](providers/groq.md)** | Ultra-fast LPU permanent free tier (no card): GPT-OSS 120B, Qwen, Llama 3.3 70B, Whisper STT | 30 RPM, 6K–12K TPM, 1,000–14,400 RPD depending on model | 🔑 OAuth | ✅ | — | `openai/gpt-oss-120b, llama-3.3-70b-versatile,…` |
| **[Kilo AI Gateway](providers/kilo-ai-gateway.md)** | 11+ free open models with anonymous IP access (no account required) or free Kilo account | Up to 200 req/hour per IP on free models | 🔓 No account | ✅ | — | `nemotron-3.5-super-vl, nemotron-3-ultra-550b-…` |
| **[LockLLM](providers/lockllm.md)** | Unlimited safe prompt scanning is ALWAYS FREE (only $0.0001 per detected threat) plus free starter credits, B… | Unlimited free scans on clean/safe prompts; free starter credits cover… | ✉️ Email | ✅ | — | `—` |
| **[ModelScope API-Inference (Alibaba)](providers/modelscope-api-inference-alibaba.md)** | 20+ permanent free open-weight frontier models (Qwen, DeepSeek, GLM) hosted by Alibaba | Daily free call quota (2,000 calls/day across models); dynamic concurre… | 📱 Phone | ✅ | — | `Qwen/Qwen3-235B, deepseek-ai/DeepSeek-V3, Zhi…` |
| **[NVIDIA NIM (build.nvidia.com)](providers/nvidia-nim-build-nvidia-com.md)** | Free developer API access to 100+ flagship open-weight LLMs, VLMs, Nemotron, GLM, DeepSeek, MiniMax | ~40 RPM per key (varies by model); prototyping/dev tier | 📱 Phone | ✅ | — | `z-ai/glm-5.3-flash, minimaxai/minimax-m3.1, n…` |
| **[OVHcloud AI Endpoints](providers/ovhcloud-ai-endpoints.md)** | 25+ EU-hosted GDPR-compliant open models free with anonymous access or free OVH key (no card) | 2 RPM/IP/model anonymous; higher limits with free token | ✉️ Email | ✅ | — | `gpt-oss-120b, qwen3-coder, gemma-4-26b` |
| **[PiRouter](providers/pirouter.md)** | Free tier with 100 RPM & 63 live OpenAI-compatible models | Live /v1/models: 63 | ✉️ Email | ✅ | — | `—` |
| **[Puter.js AI API](providers/puter-js-ai-api.md)** | User-Pays SDK (`puter.ai.chat()`) giving zero-API-key browser/JS access to Claude Opus/Sonnet, GPT, Gemini, a… | End-user free quota per Puter account; free for developers to integrate | ✉️ Email | — | — | `claude-opus-5-6, claude-sonnet-5-6, gpt-5` |
| **[Routeway](providers/routeway.md)** | Permanent `:free` model routing tier (no card) | 5 RPM, 200 req/day on `:free` models | ✉️ Email | ✅ | — | `open-free-models` |
| **[SiliconFlow](providers/siliconflow.md)** | Permanent $0 open-weight models + starter credit on signup | Fixed per-model free RPM/TPM visible in console | ✉️ Email | ✅ | — | `Qwen/Qwen3-8B, THUDM/GLM-4-9B, BAAI/bge-m3` |
| **[System Duo (vLLM Semantic Router)](providers/system-duo-vllm-semantic-router.md)** | Free one-click API key (no account, no card) for vLLM Semantic Router auto-routing (vllm-sr/auto) and Mobius-… | 20 RPM, 60K TPM, 756K RPD (research/developer use) | 🔓 No account | ✅ | — | `—` |
| **[TensorNet App](providers/tensornet-app.md)** | Keyless free Qwen3 14B OpenAI-compatible inference API with no signup, no key, and no card | 6 RPM, 2 concurrent requests, 200 requests/day per user (3,000/day shar… | 🔓 No account | ✅ | — | `—` |
| **[UnoRouter](providers/unorouter.md)** | 128 `:free` models out of 261 (OpenAI + Anthropic + Gemini wire formats), GitHub/Discord/Email signup, no card | ~1 RPM per free model; multi-protocol support | 🔑 OAuth | ✅ | ✅ | `claude-haiku-5-5:free[1m], gpt-6:free, deepse…` |
| **[UTIM.DEV](providers/utim-dev.md)** | 25+ free open & frontier proxy models on an OpenAI-compatible developer gateway, no card | Fair-use RPM/RPD per free key; check `/v1/models` for live lineup | ✉️ Email | ✅ | — | `deepseek-v4.1-flash, qwen3-coder, glm-5.3-fla…` |
| **[WowRouter](providers/wowrouter.md)** | 244 permanent `:free` models out of 1,592 catalog models, no credit card, no daily request cap | Up to 1,000 RPM on `:free` routes; no published daily cap | ✉️ Email | ✅ | — | `moonshotai/kimi-k3.1-pro:free, deepseek/deeps…` |
| **[Z.AI (GLM API)](providers/z-ai-glm-api.md)** | Permanent free GLM Flash text & vision models with native Anthropic endpoint for Claude Code | ~1 req/sec, ~1,000 req/day on Flash models | ✉️ Email | ✅ | ✅ | `glm-4.7-flash, glm-4.6v-flash, glm-4.5-flash` |

## 🔁 Flagship Renewable Credits & Trial Gateways (39)

| Provider | What's Free | Limits | Sign-up | OpenAI | Anthropic | Sample Models |
|---|---|---|---|---|---|---|
| **[1min.AI](providers/1min-ai.md)** | 15,000 free daily check-in credits (450K/month) across Claude, GPT, Gemini, image, audio & video tools, no ca… | 15,000 credits/day check-in; custom REST API available | ✉️ Email | — | — | `claude-opus-5-6, claude-sonnet-5-6, gpt-5` |
| **[Aclide](providers/aclide.md)** | Zero-card, zero-billing renewable free API built specifically for Claude Code (POST /v1/messages), Codex CLI… | Renewable free allowance per period; hard HTTP 402 stop when quota is r… | ✉️ Email | ✅ | ✅ | `—` |
| **[AI TrustGuard](providers/ai-trustguard.md)** | EU-hosted permanent free Runtime Guardrails API for prompt-injection detection and AI safety checks, no end d… | 100,000 checks/month (1 check = 1 text) with full API access and dashbo… | ✉️ Email | — | — | `—` |
| **[AIHubMix](providers/aihubmix.md)** | 8+ `-free` model routes (no card) with OpenAI & Anthropic API compatibility | 5 RPM, 100 req/day and 1M tokens/day across `-free` routes | ✉️ Email | ✅ | ✅ | `glm-4.7-flash-free, qwen3-free, deepseek-free` |
| **[AMD Radeon Cloud (Token Factory)](providers/amd-radeon-cloud-token-factory.md)** | Free developer inference endpoints on AMD Instinct GPUs across 7+ open-weight LLMs (no card) | 20 RPM/account, 8 concurrent requests | 📱 Phone | ✅ | — | `qwen3, llama-3.3-70b, deepseek` |
| **[BazaarLink](providers/bazaarlink.md)** | 4+ free models with daily renewing weighted units, no card | 10 RPM, 2 concurrent, 60 weighted units/day | ✉️ Email | ✅ | — | `free-open-models` |
| **[Bespoke Labs Nimble & Judges](providers/bespoke-labs-nimble-judges.md)** | $1 free credit on email verification (25,000,000 input tokens at $0.04/M input, $0 output tokens) for Nimble… | $1 per verified email (+$1 per teammate joining org + referral credits)… | ✉️ Email | ✅ | — | `—` |
| **[Bitts](providers/bitts.md)** | 500 free starter credits (no card, 86+ frontier models & cloud agents) | See official pricing/dashboard | ✉️ Email | — | — | `—` |
| **[Boole Inference](providers/boole-inference.md)** | $20 in automatic free signup credits for nightly-compiled open-weight LLM inference (from $0.08/MTok), no car… | $20 one-time credit (~1M tokens on Llama 3.3 70B or up to 250M tokens o… | ✉️ Email | ✅ | — | `—` |
| **[Calibrated Agents (Ground)](providers/calibrated-agents-ground.md)** | Free daily RAG hallucination detection API returning calibrated scores, sentence/claim contradiction reasons,… | 1,000,000 tokens checked/day per organization (resets 00:00 UTC, shared… | ✉️ Email | ✅ | — | `—` |
| **[ChatX](providers/chatx.md)** | Multi-model AI web workspace with free daily/starter messages across frontier models (no card) | Free web quota (web UI only; no public API key) | ✉️ Email | — | — | `claude-sonnet, gpt-5, deepseek` |
| **[EasyCodeAPI](providers/easycodeapi.md)** | Russian-friendly OpenAI + Anthropic-compatible gateway with starter trial credits (no card) | Starter trial balance after Telegram account link | ✈️ Telegram | ✅ | ✅ | `claude-opus-5-6, claude-sonnet-5-6, gpt-5` |
| **[Fikra API (Kenya)](providers/fikra-api-kenya.md)** | East African developer LLM platform offering permanently free DeepSeek V4.1 Flash (model ID: deepseek-v4.1-fl… | 200 requests/day and 2,000,000 tokens/day (resets 00:00 UTC); shared da… | ✉️ Email | ✅ | ✅ | `—` |
| **[Free AI Pool](providers/free-ai-pool.md)** | 100M free DeepSeek tokens/month, no credit card; speaks OpenAI, Anthropic `/v1/messages`, and Responses API | 100M tokens/month, 128K context window | ✉️ Email | ✅ | ✅ | `deepseek-chat, deepseek-reasoner` |
| **[FreeModel.in](providers/freemodel-in.md)** | Permanent $0 Free plan with 1M tokens per 30 days covering GPT-6.2 Astra, GPT-6 Luna, Grok 4.7, Claude Haiku… | 1,000,000 tokens per 30 days, 30 RPM; hard HTTP 402 stop on quota exhau… | ✉️ Email | ✅ | ✅ | `—` |
| **[Inception Labs (Mercury)](providers/inception-labs-mercury.md)** | 100,000,000 free tokens on ultra-fast diffusion LLMs (Mercury / Mercury Coder), no card | 1,000 RPM, 1M input TPM, 100K output TPM (one-time 100M token grant) | ✉️ Email | ✅ | — | `mercury, mercury-coder-small` |
| **[Kafox](providers/kafox.md)** | 5,000,000 free tokens/day across free models with no credit card required, supporting both OpenAI and native… | 5M free tokens/day on free-tier models (resets daily); pay-as-you-go in… | ✉️ Email | ✅ | ✅ | `—` |
| **[Lamini Memory Tuning & Inference](providers/lamini-memory-tuning-inference.md)** | $300 in free developer credits for Memory Tuning (Mixture-of-Memory-Experts / LoRA fine-tuning), Memory RAG,… | $300 introductory credit balance for fine-tuning and inference workload… | ✉️ Email | ✅ | — | `—` |
| **[Langdock](providers/langdock.md)** | €10 free API trial credit + 14-day workspace trial with EU-hosted Anthropic & OpenAI endpoints (incl. Claude… | €10 one-time API balance; GDPR-compliant EU routing | ✉️ Email | ✅ | ✅ | `claude-opus-5-6, claude-sonnet-5-6, gpt-5` |
| **[LLMBridge](providers/llmbridge.md)** | One-time 100,000,000-token welcome gift across 36 selected models (chat, vision, audio, embeddings, reranking… | 100M total welcome tokens expiring 150 hours after signup; 2,000,000 to… | 🔑 OAuth | ✅ | — | `—` |
| **[MegaNova AI](providers/meganova-ai.md)** | 10+ free open-weight models on Tier 1 free account (no card) | 20–200 RPM, 50–500 free req/day depending on model | ✉️ Email | ✅ | — | `deepseek-v4.1-flash, qwen3, llama-3.3-70b` |
| **[Meldport](providers/meldport.md)** | Permanent 3,000,000 free tokens/month shared across eligible :free models (gpt-5.6-luna:free, gpt-6-luna:free… | 3M combined input+output tokens/account/month; resets 1st of each calen… | ✉️ Email | ✅ | — | `—` |
| **[Netlify AI Gateway](providers/netlify-ai-gateway.md)** | 300 monthly credits on Netlify Free plan (no card) with zero-key access to Anthropic (incl. Claude Opus/Sonne… | 300 Netlify credits/month shared across Functions, builds, and AI Gatew… | 🔑 OAuth | ✅ | ✅ | `claude-opus-5-6, claude-sonnet-5-6, gpt-5` |
| **[OpenRouter](providers/openrouter.md)** | 15+ curated `:free` models behind one OpenAI + Anthropic-compatible key, no credit card | 20 RPM, 50 req/day on $0 accounts (jumps to 1,000 req/day after a one-t… | 🔑 OAuth | ✅ | ✅ | `openrouter/free, google/gemma-4-31b-it:free,…` |
| **[OrcaRouter](providers/orcarouter.md)** | 5+ free models on no-card account with instant OpenAI-compatible key | 10 RPM, 50 req/day without top-up | ✉️ Email | ✅ | — | `free-open-models` |
| **[Portweights Gyde Guard](providers/portweights-gyde-guard.md)** | Free forever OpenAI-compatible AI guardrails API (jailbreaks, prompt injection, safety checks) with Google or… | 10,000 guardrail checks/day, 20 requests/minute, ~750,000 output tokens… | 🔑 OAuth | ✅ | — | `—` |
| **[QVeris](providers/qveris.md)** | 1,000 free monthly credits (no card) for multi-model LLM gateway + agent tool discovery | 1,000 credits/month recurring | ✉️ Email | ✅ | — | `claude-sonnet-5-6, gpt-5, gemini-flash` |
| **[Regolo.ai](providers/regolo-ai.md)** | 30-day EU green-energy trial: 1,000,000 tokens/day across 6 open models, no credit card | 1M tokens/day for 30 days (up to 30M tokens total) | ✉️ Email | ✅ | — | `llama-3.3-70b, qwen3, mistral` |
| **[Requesty](providers/requesty.md)** | 8+ free routed models with built-in caching, analytics, and fallback (no card) | 20 RPM, 200 req/day on free orgs | 🔑 OAuth | ✅ | — | `open-free-models` |
| **[Runta](providers/runta.md)** | Free starter API credits on developer dashboard (no card) | See official pricing/dashboard | ✉️ Email | — | — | `—` |
| **[Scaleway Generative APIs](providers/scaleway-generative-apis.md)** | 1,000,000 free serverless tokens + 60 min Whisper audio transcription across 19 EU-hosted models | 1M free tokens across all serverless endpoints; Paris/EU GDPR hosting | ✉️ Email | ✅ | — | `qwen3-235b, llama-3.3-70b-instruct, mistral-s…` |
| **[SilvR AI](providers/silvr-ai.md)** | Permanent recurring $3.50/day free credit allowance spendable on any model (~1.9M chat output tokens/day or ~… | $3.50/day shared across all models (chat, embeddings, image, video, spe… | ✉️ Email | ✅ | ✅ | `—` |
| **[SponsoredTokens](providers/sponsoredtokens.md)** | $5/week permanently across 231 Tier-0 models (incl. GLM-5.4 1M); 2 referrals unlock $15/week + Tier-1 frontie… | $5/wk base -> $15/wk (2 refs) -> $130/wk (25 refs); CLI wrapper for Cla… | ✉️ Email | ✅ | ✅ | `glm-5.4, claude-opus-5-6 (Tier 1), gpt-6.3-as…` |
| **[Sumus](providers/sumus.md)** | Multi-model AI research & team chat workspace with free tier (no card) | Free workspace tier; web interface | ✉️ Email | — | — | `claude-sonnet, gpt-5, gemini` |
| **[Tavily](providers/tavily.md)** | 1,000 free API credits/month renewing (resets 1st of month, no card), 100 RPM | AI web search, content extraction, crawling, and deep research endpoints | ✉️ Email | — | — | `—` |
| **[Token Harbor](providers/token-harbor.md)** | High-RPM free tier (60 RPM / 1,800 RPH) with OpenAI + native Anthropic compatibility, no credit card | 60 RPM, 1,800 req/hour per account (100 RPM / 3,000 RPH per IP) | ✉️ Email | ✅ | ✅ | `open-free-routes` |
| **[Vercel AI Gateway](providers/vercel-ai-gateway.md)** | $5/month recurring free AI Gateway credits across OpenAI, Anthropic, Google, xAI, and open models | $5/month recurring credit on Hobby plan (stops once you buy paid AI Gat… | 🔑 OAuth | ✅ | — | `anthropic/claude-sonnet, openai/gpt-5, google…` |
| **[Voyage AI](providers/voyage-ai.md)** | First 200,000,000 tokens free per embedding/reranker model (voyage-4 family, rerank-2.5), no card | 200M free tokens per model (50M on some legacy/multimodal); low RPM unt… | ✉️ Email | ✅ | — | `voyage-4-large, voyage-code-3, rerank-2.5` |
| **[Cerebras Inference](providers/cerebras-inference.md)** | $5 free starter credit (~2,000+ tok/s wafer-scale inference) after verified payment method | Expires after 30 days; free-tier rate limits apply | 💳 Card | ✅ | — | `llama-3.3-70b, qwen-3-32b, gpt-oss-120b` |

<sub>Browse all **536** LLM inference APIs in [`departments/01-llm-inference/`](departments/01-llm-inference/README.md).</sub>

---

## 🤖 Free Models in Claude Code

```bash
export ANTHROPIC_BASE_URL="https://api.z.ai/api/anthropic"
export ANTHROPIC_AUTH_TOKEN="your-free-key"
export ANTHROPIC_MODEL="glm-4.7-flash"
claude
```

| Provider | `ANTHROPIC_BASE_URL` | Free Allowance |
|---|---|---|
| [Aclide](providers/aclide.md) | `https://aclide.com` | Renewable free allowance per period; hard HTTP 402 stop when quota is reached until renew… |
| [AIHubMix](providers/aihubmix.md) | `https://aihubmix.com` | 5 RPM, 100 req/day and 1M tokens/day across `-free` routes |
| [Anthropic AI for Science](providers/anthropic-ai-for-science.md) | `https://api.anthropic.com` | Up to $20,000 API credits over 6 months |
| [Claude for Open Source (Anthropic)](providers/claude-for-open-source-anthropic.md) | `https://api.anthropic.com` | 6 months of Claude Max 20x ($1,200 value); requires active qualifying GitHub OSS repo |
| [EasyCodeAPI](providers/easycodeapi.md) | `https://easycodeapi.ru` | Starter trial balance after Telegram account link |
| [Fikra API (Kenya)](providers/fikra-api-kenya.md) | `https://api.fikraapi.co.ke` | 200 requests/day and 2,000,000 tokens/day (resets 00:00 UTC); shared daily pool applies |
| [Free AI Pool](providers/free-ai-pool.md) | `https://freeaipool.xyz` | 100M tokens/month, 128K context window |
| [FreeInference](providers/freeinference.md) | `https://freeinference.org/anthropic` | No published hard daily cap; fair-use concurrency |
| [FreeModel.in](providers/freemodel-in.md) | `https://freemodel.in` | 1,000,000 tokens per 30 days, 30 RPM; hard HTTP 402 stop on quota exhaustion (zero surpri… |
| [Kafox](providers/kafox.md) | `https://api.kafox.dev` | 5M free tokens/day on free-tier models (resets daily); pay-as-you-go in BRL/Pix optional… |

Full setup including LiteLLM bridge, OSS grants & offline mode: **[guides/claude-code-with-free-models.md](guides/claude-code-with-free-models.md)**.

---

## 📚 Guides & Runnable Code

| Guide / Script | What You Get |
|---|---|
| [🚀 Quickstart](guides/quickstart.md) | First free API call in 2 minutes (curl, Python, Node.js) |
| [🔎 Parsing & Scraping Playbook](guides/parsing-and-scraping-stack.md) | 5-layer `$0` search, anti-bot scraping, OCR, social & proxy architecture |
| [🎨 Free Photo, Video, Audio & 3D Gen](guides/free-photo-and-media-gen.md) | Zero-card image/FLUX gen, 4K upscalers, bg-remove, SVG, video, voice & 3D |
| [🧑‍💻 Autonomous AI Coworkers (Viktor-Style)](guides/autonomous-ai-coworkers.md) | `$100` no-card credit bundles & cloud-computer AI employees (Viktor, Dash, Appy, Tray, Siteglade) |
| [🤖 Claude Code with Free Models](guides/claude-code-with-free-models.md) | Native `/v1/messages` endpoints, LiteLLM proxy & official grants |
| [🛠️ Coding Tools Setup](guides/coding-tools.md) | Ready configs for OpenCode, Cline, Cursor, Codex CLI & Aider |
| [🔁 Failover & Rate Limits](guides/failover-and-rate-limits.md) | Multi-layer rotation strategy to eliminate HTTP 429 stalls |
| [🧭 Choosing a Provider](guides/choosing-a-provider.md) | Decision matrix by speed, context, GDPR, RAG, sandboxes & grants |
| [🔒 Privacy & Commercial Use](guides/privacy-and-commercial-use.md) | Prompt logging, ZDR switches & safe-use rules |
| [🧪 Examples](examples/README.md) | `failover_router.py`, `free_web_scraper.py`, `streaming.py`, `keyless.sh`, LiteLLM YAML |
| [❓ FAQ](guides/faq.md) | Verification rules, 429/403 fixes & `llms.txt` agent usage |

---

## 🪦 The Graveyard (36 Confirmed Ended / Blocked)

We aggressively purge dead free tiers, silent email-whitelist relays, and QQ/Linux.do traps instead of padding numbers. 👉 **[See all ended offers & working replacements →](changelog/graveyard.md)**

---

## 🌐 Community & Daily Drops — иишко (@AlStack)

| Channel / Bot | What You Get |
|---|---|
| **[иишко (@AlStack)](https://t.me/AlStack)** | Daily hand-verified free AI APIs, fresh credit drops, parsing tools, sandboxes & zero-card loopholes |
| **[@iishkoai](https://t.me/iishkoai)** | Unified AI bot & free API aggregator for top frontier models |
| **[Community Chat](https://t.me/+h3Su0z0zl-M3NWNi)** | Live gateway status checks, fresh finds & builder discussions |

---

## 🙌 Contribute & License

Add or update any provider in [`data/catalog.json`](data/catalog.json), run `python3 scripts/build.py && python3 scripts/validate.py`, and open a PR ([CONTRIBUTING.md](CONTRIBUTING.md)).

Licensed under **[MIT](LICENSE)**. Read [DISCLAIMER.md](DISCLAIMER.md) before sending sensitive data to third-party free tiers.

<div align="center">

<sub>Maintained by <a href="https://t.me/AlStack">иишко (@AlStack)</a> · Last live verification: <code>2027-01-01</code> · Data: <a href="data/catalog.json">catalog.json</a> · <a href="data/catalog.csv">catalog.csv</a> · <a href="llms.txt">llms.txt</a></sub>

</div>
