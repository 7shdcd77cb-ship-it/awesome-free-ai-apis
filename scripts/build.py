#!/usr/bin/env python3
"""Deterministic repository builder for Awesome Free AI APIs (by иишко / @AlStack).

Reads data/catalog.json and data/graveyard.json and generates:
  - README.md (flagship English hub)
  - README.ru.md (flagship Russian hub)
  - categories/01-*.md .. 14-*.md (all 14 categories, 100% of verified entries)
  - providers/README.md, no-card.md, keyless.md, anthropic-compatible.md, permanent-free.md
  - providers/<id>.md (individual deep-dive pages for all flagship providers)
  - changelog/graveyard.md & CHANGELOG.md
  - data/catalog.csv
  - llms.txt

Usage:
    python3 scripts/build.py
"""
from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
CAT_DIR = ROOT / "categories"
PROV_DIR = ROOT / "providers"
CL_DIR = ROOT / "changelog"

CATEGORIES: list[tuple[str, str, str, str, str]] = [
    ("llm_apis", "01-llm-apis-and-gateways.md", "🧠 LLM APIs & Multi-Model Gateways", "🧠 LLM API и мультимодельные шлюзы", "OpenAI/Anthropic-compatible inference APIs, keyless endpoints, `:free` routers, and permanent free LLM tiers."),
    ("coding_agents", "02-coding-agents-and-ides.md", "💻 Coding Agents, CLIs & AI IDEs", "💻 Кодинг-агенты, CLI и AI-IDE", "AI code editors, autonomous terminal coding agents, PR reviewers, and full-stack vibe-coding platforms with free tiers."),
    ("nocard_trials", "03-no-card-trials-and-credits.md", "🎁 No-Card Cloud Trials & Credit Bundles", "🎁 Триал-кредиты и бандлы без карты", "Generous $25–$400+ cloud, GPU, and AI API starter credit bundles requiring zero credit card."),
    ("cloud_grants", "04-startup-and-cloud-grants.md", "🏛️ Startup, OSS & Research Grants ($1K–$150K)", "🏛️ Гранты для OSS, стартапов и науки ($1K–$150K)", "Official cloud, compute, and Anthropic/Azure/OVH/GCP grant programs for open-source maintainers, researchers, and startups."),
    ("scrapers_search", "05-scrapers-search-and-mcp.md", "🔎 Scrapers, AI Search, OCR & MCP", "🔎 Парсеры, AI-поиск, OCR и MCP", "Web search APIs, headless crawlers, PDF/OCR document parsers for RAG, and MCP tool registries."),
    ("audio_speech", "06-audio-tts-and-stt.md", "🎙️ Audio, TTS, Voice Agents & STT", "🎙️ Аудио, TTS, голосовые агенты и STT", "Speech-to-text (Whisper/Nova), expressive text-to-speech, voice cloning, music generation, and real-time voice APIs."),
    ("image_gen", "07-image-generation.md", "🎨 Image Generation, Upscalers & Vision", "🎨 Генерация картинок, апскейл и Vision", "FLUX, SDXL, design studios, background removal, upscalers, and vision-language APIs with free quotas."),
    ("video_gen", "08-video-generation.md", "🎬 Video Generation, Avatars & Motion", "🎬 Генерация видео, аватары и анимация", "Text-to-video, image-to-video, lip-sync, motion control, and video editing APIs with free credits."),
    ("sandboxes", "09-sandboxes-and-microvms.md", "📦 Sandboxes, MicroVMs & Cloud Browsers", "📦 Песочницы, MicroVM и облачные браузеры", "Isolated Firecracker/Docker code execution sandboxes, browser automation clouds, and computer-use VMs for AI agents."),
    ("vps_hosting", "10-free-vps-and-gpu-cloud.md", "🖥️ Free VPS, Serverless & GPU Cloud", "🖥️ Бесплатные VPS, контейнеры и GPU-облака", "Always-free cloud VMs, Docker PaaS hosting, edge functions, and recurring serverless GPU compute."),
    ("proxies", "11-proxies-and-networking.md", "🌐 Free Proxies, Tunnels & Networking", "🌐 Бесплатные прокси, туннели и сети", "Free proxy tiers, trial residential/DC pools, secure tunnels, and edge networking tools."),
    ("dev_utils", "12-dev-utils-databases-and-mail.md", "🛠️ Dev Utils, Vector DBs, Auth & Email APIs", "🛠️ Базы данных, векторки, Auth и Email API", "Serverless Postgres/SQLite/Redis, vector databases, observability, memory layers, auth, and transactional email APIs."),
    ("datasets_dirs", "13-datasets-and-directories.md", "📚 Public Datasets, Academic APIs & Directories", "📚 Открытые датасеты, научные API и каталоги", "Permanent keyless scientific/government/open data APIs, preprint archives, and curated free-API directories."),
    ("oss_local", "14-oss-routers-and-local.md", "🔓 Self-Hosted OSS Gateways, Routers & Monitors", "🔓 Self-Hosted роутеры, шлюзы и мониторинг (OSS)", "Open-source self-hosted LLM proxies, credential vaults, status pages, and local multi-provider routing tools."),
]

SIGNUP_BADGE = {
    "no_account": "🔓 No account",
    "email": "✉️ Email",
    "oauth": "🔑 OAuth",
    "phone": "📱 Phone",
    "card": "💳 Card",
    "application": "📝 Apply",
    "telegram": "✈️ Telegram",
}

SIGNUP_BADGE_RU = {
    "no_account": "🔓 Без реги",
    "email": "✉️ Почта",
    "oauth": "🔑 OAuth",
    "phone": "📱 Телефон",
    "card": "💳 Карта",
    "application": "📝 Заявка",
    "telegram": "✈️ Telegram",
}

TIER_BADGE = {
    "keyless": "🔓 Keyless",
    "permanent": "🟢 Permanent",
    "renewable": "🔁 Renewable",
    "trial": "🎁 Trial",
    "grant": "🏛️ Grant",
    "oss": "🛠️ OSS",
}


def esc(text: Any) -> str:
    s = str(text or "").replace("\r", " ").replace("\n", " ").replace("|", "\\|").strip()
    return " ".join(s.split())


def clip(text: str, limit: int = 160) -> str:
    s = esc(text)
    return s if len(s) <= limit else s[: limit - 1].rstrip() + "…"


def build_provider_page(p: dict[str, Any], cat_map: dict[str, tuple[str, str, str, str, str]]) -> str:
    cat_info = cat_map[p["category"]]
    slug = p["id"]
    signup_lbl = SIGNUP_BADGE.get(p["signup"], p["signup"])
    tier_lbl = TIER_BADGE.get(p["tier"], p["tier"])
    oai = "✅ Yes" if p.get("openai_compatible") else "—"
    anth = "✅ Yes (Claude Code ready)" if p.get("anthropic_compatible") else "—"
    card = "Yes" if p.get("card_required") else "No"

    lines = [
        f"# {p['name']}",
        "",
        f"**Category:** [{cat_info[2]}](../categories/{cat_info[1]}) &nbsp;·&nbsp; **Tier:** {tier_lbl} &nbsp;·&nbsp; **Sign-up:** {signup_lbl} &nbsp;·&nbsp; **Last verified:** `{p['verified_at']}`",
        "",
        "## Overview",
        "",
        f"- **Official URL:** [{p['url']}]({p['url']})",
        f"- **Free offer (EN):** {esc(p['free_offer'])}",
    ]
    if p.get("free_offer_ru"):
        lines.append(f"- **Бесплатно (RU):** {esc(p['free_offer_ru'])}")
    lines.extend([
        f"- **Limits & Quotas:** {esc(p.get('limits') or 'See official dashboard')}",
        f"- **Credit card required:** {card}",
        f"- **OpenAI-compatible API:** {oai}",
        f"- **Native Anthropic API:** {anth}",
    ])
    if p.get("api_base"):
        lines.append(f"- **OpenAI Base URL:** `{p['api_base']}`")
    if p.get("anthropic_base"):
        lines.append(f"- **Anthropic Base URL:** `{p['anthropic_base']}`")
    if p.get("models_sample"):
        models_str = ", ".join(f"`{m}`" for m in p["models_sample"])
        lines.append(f"- **Verified sample models:** {models_str}")
    if p.get("caveat"):
        lines.extend(["", "> [!NOTE]", f"> **Honest caveat:** {esc(p['caveat'])}"])

    if p.get("api_base") and p.get("openai_compatible"):
        sample_model = (p.get("models_sample") or ["<model-id>"])[0]
        key_val = "free" if p["signup"] == "no_account" else "YOUR_FREE_API_KEY"
        lines.extend([
            "",
            "## Quickstart (OpenAI-Compatible)",
            "",
            "### curl",
            "",
            "```bash",
            f"curl -sS {p['api_base'].rstrip('/')}/chat/completions \\",
            '  -H "Content-Type: application/json" \\',
            f'  -H "Authorization: Bearer {key_val}" \\',
            f"  -d '{{\"model\": \"{sample_model}\", \"messages\": [{{\"role\": \"user\", \"content\": \"Hello!\"}}]}}'",
            "```",
            "",
            "### Python (`openai` SDK)",
            "",
            "```python",
            "from openai import OpenAI",
            "",
            f'client = OpenAI(base_url="{p["api_base"]}", api_key="{key_val}")',
            "resp = client.chat.completions.create(",
            f'    model="{sample_model}",',
            '    messages=[{"role": "user", "content": "Hello!"}],',
            ")",
            "print(resp.choices[0].message.content)",
            "```",
        ])

    if p.get("anthropic_base") and p.get("anthropic_compatible"):
        sample_model = (p.get("models_sample") or ["<model-id>"])[0]
        lines.extend([
            "",
            "## Claude Code Setup (Native Anthropic Endpoint)",
            "",
            "```bash",
            f'export ANTHROPIC_BASE_URL="{p["anthropic_base"]}"',
            'export ANTHROPIC_AUTH_TOKEN="YOUR_FREE_API_KEY"',
            f'export ANTHROPIC_MODEL="{sample_model}"',
            "claude",
            "```",
        ])

    lines.extend([
        "",
        "---",
        "",
        f"[← All Flagship Providers](README.md) · [{cat_info[2]}](../categories/{cat_info[1]}) · [🏠 Home](../README.md)",
        "",
    ])
    return "\n".join(lines)


def build_category_page(
    cat_key: str,
    fname: str,
    title_en: str,
    title_ru: str,
    desc: str,
    items: list[dict[str, Any]],
    verified_at: str,
) -> str:
    no_card_n = sum(not x.get("card_required", False) for x in items)
    keyless_n = sum(x.get("signup") == "no_account" for x in items)
    lines = [
        f"# {title_en}",
        f"<sub>{title_ru}</sub>",
        "",
        f"{desc}",
        "",
        f"**{len(items)} live-verified entries** · **{no_card_n} no credit card** · **{keyless_n} keyless/no-account** · Last verified: `{verified_at}`",
        "",
        "[🏠 Home](../README.md) · [🇷🇺 Русская версия](../README.ru.md) · [🔑 Flagship Providers](../providers/README.md) · [🪦 Graveyard](../changelog/graveyard.md)",
        "",
        "---",
        "",
        "| Provider | Tier | Sign-up | What's Free | Limits / Specs | Caveat |",
        "|---|---|---|---|---|---|",
    ]
    for x in items:
        if x.get("flagship"):
            name_cell = f"⭐ **[{esc(x['name'])}](../providers/{x['id']}.md)** ([site]({x['url']}))"
        else:
            name_cell = f"**[{esc(x['name'])}]({x['url']})**"
        tier_cell = TIER_BADGE.get(x["tier"], x["tier"])
        sign_cell = SIGNUP_BADGE.get(x["signup"], x["signup"])
        offer_cell = clip(x["free_offer"], 150)
        lim_cell = clip(x.get("limits") or "—", 110)
        cav_cell = clip(x.get("caveat") or "—", 110)
        lines.append(f"| {name_cell} | {tier_cell} | {sign_cell} | {offer_cell} | {lim_cell} | {cav_cell} |")

    lines.extend([
        "",
        "---",
        "",
        f"<sub>Curated by <a href=\"https://t.me/AlStack\">иишко (@AlStack)</a> · Found a broken link or changed tier? <a href=\"../CONTRIBUTING.md\">Open a PR or Issue</a>.</sub>",
        "",
    ])
    return "\n".join(lines)


def build_provider_index(title: str, subtitle: str, items: list[dict[str, Any]], verified_at: str) -> str:
    lines = [
        f"# {title}",
        "",
        subtitle,
        "",
        f"**{len(items)} live-verified entries** · Last verified: `{verified_at}`",
        "",
        "[🏠 Home](../README.md) · [🔑 All Flagships](README.md) · [🔓 Keyless](keyless.md) · [💳 No Card](no-card.md) · [🤖 Anthropic / Claude Code](anthropic-compatible.md) · [🟢 Permanent Free](permanent-free.md)",
        "",
        "---",
        "",
        "| Provider | Tier | Sign-up | Base URL | What's Free | Limits |",
        "|---|---|---|---|---|---|",
    ]
    for x in items:
        if x.get("flagship"):
            name_cell = f"⭐ **[{esc(x['name'])}]({x['id']}.md)** ([site]({x['url']}))"
        else:
            name_cell = f"**[{esc(x['name'])}]({x['url']})**"
        base_cell = f"`{x['anthropic_base'] or x['api_base']}`" if (x.get("anthropic_base") or x.get("api_base")) else "—"
        lines.append(
            f"| {name_cell} | {TIER_BADGE.get(x['tier'], x['tier'])} | {SIGNUP_BADGE.get(x['signup'], x['signup'])} | {base_cell} | {clip(x['free_offer'], 140)} | {clip(x.get('limits') or '—', 95)} |"
        )
    lines.append("")
    return "\n".join(lines)


def build_readme_en(providers: list[dict[str, Any]], graveyard: list[dict[str, str]], verified_at: str, by_cat: dict[str, list[dict[str, Any]]]) -> str:
    n_total = len(providers)
    n_nocard = sum(not p.get("card_required", False) for p in providers)
    n_keyless = sum(p.get("signup") == "no_account" for p in providers)
    n_anth = sum(bool(p.get("anthropic_compatible")) for p in providers)
    n_flag = sum(bool(p.get("flagship")) for p in providers)
    n_grave = len(graveyard)

    flag_llms = [p for p in providers if p.get("flagship") and p["category"] == "llm_apis"]
    perm_keyless = [p for p in flag_llms if p["tier"] in ("keyless", "permanent")]
    renew_trial = [p for p in flag_llms if p["tier"] in ("renewable", "trial")]
    anth_flag = [p for p in providers if p.get("flagship") and p.get("anthropic_compatible") and p.get("anthropic_base")]

    def llm_row(p: dict[str, Any]) -> str:
        oai = "✅" if p.get("openai_compatible") else "—"
        anth = "✅" if p.get("anthropic_compatible") else "—"
        models_txt = ", ".join(p.get("models_sample", [])[:3]) or "—"
        return (
            f"| **[{esc(p['name'])}](providers/{p['id']}.md)** | {clip(p['free_offer'], 115)} | "
            f"{clip(p.get('limits') or '—', 75)} | {SIGNUP_BADGE.get(p['signup'], p['signup'])} | {oai} | {anth} | `{clip(models_txt, 50)}` |"
        )

    cat_rows = []
    for ckey, cfile, ctitle_en, _, cdesc in CATEGORIES:
        citems = by_cat.get(ckey, [])
        nc = sum(not x.get("card_required", False) for x in citems)
        cat_rows.append(f"| **[{ctitle_en}](categories/{cfile})** | **{len(citems)}** | {nc} | {cdesc} |")

    anth_rows = []
    for p in anth_flag[:10]:
        anth_rows.append(f"| [{esc(p['name'])}](providers/{p['id']}.md) | `{p['anthropic_base']}` | {clip(p.get('limits') or p['free_offer'], 90)} |")

    return f"""<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.png">
  <img alt="Awesome Free AI APIs by иишко (@AlStack): {n_total:,} live-verified free AI APIs, gateways, coding agents, sandboxes, and cloud grants" src="assets/banner-light.png" width="100%">
</picture>

<br/>

[![Awesome](https://awesome.re/badge-flat2.svg)](#)
[![Verified Free](https://img.shields.io/badge/verified_free-{n_total:,}-10B981?style=flat-square)](categories/01-llm-apis-and-gateways.md)
[![No Card](https://img.shields.io/badge/no_credit_card-{n_nocard:,}-10B981?style=flat-square)](providers/no-card.md)
[![Keyless](https://img.shields.io/badge/keyless_$0-{n_keyless}-06B6D4?style=flat-square)](providers/keyless.md)
[![Claude Code](https://img.shields.io/badge/Claude_Code_ready-{n_anth}-D97757?style=flat-square)](providers/anthropic-compatible.md)
[![Last Verified](https://img.shields.io/badge/last_verified-{verified_at.replace('-', '--')}-0F766E?style=flat-square)](CHANGELOG.md)
[![License: MIT](https://img.shields.io/badge/license-MIT-1E293B?style=flat-square)](LICENSE)

[![Telegram @AlStack](https://img.shields.io/badge/Telegram-@AlStack_(иишко)-26A5E4?style=for-the-badge&logo=telegram&logoColor=white)](https://t.me/AlStack)
[![Free API @iishkoai](https://img.shields.io/badge/Free_AI_Bot-@iishkoai-10B981?style=for-the-badge&logo=telegram&logoColor=white)](https://t.me/iishkoai)
[![Русская версия](https://img.shields.io/badge/🇷🇺_Читать_на_русском-README.ru.md-1E293B?style=for-the-badge)](README.ru.md)

**[🔑 Flagship Providers](providers/README.md)** &nbsp;·&nbsp;
**[📂 All 14 Categories](#-full-directory-14-categories)** &nbsp;·&nbsp;
**[🔓 Keyless ($0)](providers/keyless.md)** &nbsp;·&nbsp;
**[🤖 Claude Code](guides/claude-code-with-free-models.md)** &nbsp;·&nbsp;
**[🚀 Quickstart](guides/quickstart.md)** &nbsp;·&nbsp;
**[🔁 Failover](guides/failover-and-rate-limits.md)** &nbsp;·&nbsp;
**[💻 Local & OSS](local/README.md)** &nbsp;·&nbsp;
**[🪦 Graveyard](changelog/graveyard.md)**

<sub>⭐ Star this repository if it saves you money on API bills. Maintained daily by <a href="https://t.me/AlStack"><b>иишко (@AlStack)</b></a> — live-checked free AI APIs, credits &amp; developer tools with zero fluff.</sub>

</div>

---

## ⚡ What is this?

The largest **live HTTP-verified** directory of free AI APIs, keyless inference gateways, coding agents, sandboxes, search/OCR parsers, media APIs, free VPS/GPU cloud tiers, and open-source/startup grants — built with clean machine-readable JSON/CSV exports, `llms.txt`, and runnable failover code.

- 🔑 **`{n_total:,}` live-verified free services** across **14 categories** — **`{n_nocard:,}` require NO credit card** and **`{n_keyless}` work keyless / zero sign-up**.
- ⭐ **`{n_flag}` hand-audited Flagship guides** with exact Base URLs, model IDs, real limits, curl, Python, and Claude Code configs.
- 🤖 **`{n_anth}` native Anthropic-compatible providers** that plug straight into **Claude Code** (`ANTHROPIC_BASE_URL`).
- 🔁 **Failover-ready:** runnable Python + LiteLLM routers in [`examples/`](examples/README.md) that rotate automatically on HTTP `429` or `5xx`.
- 🧹 **Zero trash, zero dead links, zero QQ/Linux.do traps:** every entry was live-checked on `{verified_at}`. Affiliate links, pay-as-you-go bluffs, silent email-whitelist relays, and dead freebies are purged or documented honestly in [`changelog/graveyard.md`](changelog/graveyard.md).
- 🤖 **Agent-ready data:** query [`data/catalog.json`](data/catalog.json), [`data/catalog.csv`](data/catalog.csv), or [`llms.txt`](llms.txt) directly from Claude Code, Cursor, OpenCode, or scripts.

> [!TIP]
> **Fastest 10-second test (zero signup):** run `bash examples/curl/keyless.sh` using [`api.free.ai`](providers/free-ai-api.md) or grab free no-card keys from [Google AI Studio](providers/google-ai-studio-gemini-api.md), [Groq](providers/groq.md), [OpenRouter](providers/openrouter.md), and [WowRouter](providers/wowrouter.md) (244 `:free` models), then run [`examples/python/failover_router.py`](examples/python/failover_router.py).

---

## 🧭 Pick your path

| I want… | Start here | Next step |
|---|---|---|
| 🚀 **A working free API call in 2 minutes** | [Quickstart](guides/quickstart.md) | [Decision matrix](guides/choosing-a-provider.md) |
| 🔓 **Zero sign-up / keyless endpoints right now** | [Keyless providers ({n_keyless})](providers/keyless.md) | [`examples/curl/keyless.sh`](examples/curl/keyless.sh) |
| 🤖 **Free models inside Claude Code** | [Claude Code guide](guides/claude-code-with-free-models.md) | [Anthropic-compatible ({n_anth})](providers/anthropic-compatible.md) |
| 🛠️ **Cursor / OpenCode / Cline / Roo Code / Aider** | [Coding tools config](guides/coding-tools.md) | [All 91 Coding Agents](categories/02-coding-agents-and-ides.md) |
| 🔁 **Never hit HTTP 429 rate limits** | [Failover guide](guides/failover-and-rate-limits.md) | [`examples/python/failover_router.py`](examples/python/failover_router.py) |
| 🔎 **AI Web Search, Scraping & PDF/OCR ($0–$150)** | [Scrapers, Search & OCR ({len(by_cat['scrapers_search'])})](categories/05-scrapers-search-and-mcp.md) | [Keenable (100K/mo)](providers/keenable-search-api.md) · [Unstructured ($150)](providers/unstructured-api.md) |
| 🎁 **Big No-Card Credit Bundles & OSS Grants** | [No-card trials ({len(by_cat['nocard_trials'])})](categories/03-no-card-trials-and-credits.md) | [OSS & Startup Grants ({len(by_cat['cloud_grants'])})](categories/04-startup-and-cloud-grants.md) |
| 💻 **100% Private & Unlimited Offline** | [Local & Self-Hosted](local/README.md) | [50 OSS Gateways & Routers](categories/14-oss-routers-and-local.md) |

---

## 🏆 Best Picks by Need

| Need | Top Verified Pick | Sign-up | Highlight |
|---|---|---|---|
| **Most `:free` models behind 1 key** | [WowRouter](providers/wowrouter.md) · [UnoRouter](providers/unorouter.md) | No card | 244 `:free` models (1,000 RPM) · 128 `:free` (OpenAI+Anthropic+Gemini) |
| **Best all-rounder (1M ctx, vision, audio)** | [Google AI Studio](providers/google-ai-studio-gemini-api.md) | No card | Gemini Flash & Flash-Lite permanently free |
| **Fastest tokens/sec** | [Groq](providers/groq.md) · [Inception Labs](providers/inception-labs-mercury.md) | No card | LPU GPT-OSS 120B / Llama 70B · 100M free Mercury diffusion tokens |
| **Zero-signup / keyless right now** | [Free.ai](providers/free-ai-api.md) · [BlockRun](providers/blockrun.md) · [Kilo](providers/kilo-ai-gateway.md) | No account | Instant `/v1/chat/completions` with zero key |
| **Claude Code native `/v1/messages`** | [Z.AI](providers/z-ai-glm-api.md) · [Free AI Pool](providers/free-ai-pool.md) · [OpenRouter](providers/openrouter.md) | No card | GLM Flash forever · 100M DeepSeek/mo · OpenRouter `:free` |
| **Weekly renewable frontier credits** | [SponsoredTokens](providers/sponsoredtokens.md) · [Vercel AI Gateway](providers/vercel-ai-gateway.md) | No card | $5–$130/wk (incl. Tier-1 Opus/Astra/Neon via refs) · $5/mo Vercel |
| **EU hosting / GDPR** | [OVHcloud AI](providers/ovhcloud-ai-endpoints.md) · [Scaleway](providers/scaleway-generative-apis.md) · [Regolo](providers/regolo-ai.md) | No card | 25+ EU models · 1M free tokens · 1M tokens/day for 30 days |
| **AI Search & PDF/OCR for RAG** | [Keenable](providers/keenable-search-api.md) · [Unstructured](providers/unstructured-api.md) · [Reducto](providers/reducto.md) | No card | 100K searches/mo · $150 OCR/PDF · $150 table/chart extraction |
| **Free Embeddings & Rerankers** | [Voyage AI](providers/voyage-ai.md) · [Cohere](providers/cohere.md) · [Jina AI](providers/jina-ai-embeddings-reader.md) | No card | 200M free tokens/model · 1,000 calls/mo · Reader + Embeddings |
| **Biggest No-Card GPU & Cloud Bundles** | [AceCloud](providers/acecloud-gpu-cloud-trial.md) · [Nebius Builders](providers/nebius-ai-builder-program.md) · [Anyscale](providers/anyscale.md) | No card | ~$200 (30d GPU) · $125+ bundle · $100 Ray compute |

---

## 🟢 Flagship Keyless & Permanent Free LLM APIs ({len(perm_keyless)})

Ongoing free tiers and keyless endpoints that reset automatically. Every link opens a full page with Base URL, model IDs, and copy-paste snippets.

| Provider | What's Free | Limits | Sign-up | OpenAI | Anthropic | Sample Models |
|---|---|---|---|---|---|---|
{chr(10).join(llm_row(p) for p in perm_keyless)}

<sub>See all **{len(by_cat['llm_apis'])}** verified LLM APIs & gateways in [`categories/01-llm-apis-and-gateways.md`](categories/01-llm-apis-and-gateways.md).</sub>

## 🔁 Flagship Renewable Credits & Trial Gateways ({len(renew_trial)})

| Provider | What's Free | Limits | Sign-up | OpenAI | Anthropic | Sample Models |
|---|---|---|---|---|---|---|
{chr(10).join(llm_row(p) for p in renew_trial)}

---

## 📂 Full Directory (14 Categories · {n_total:,} Live-Verified Entries)

Every single category file below is generated from [`data/catalog.json`](data/catalog.json) with live HTTP verification as of `{verified_at}`.

| Category | Live Entries | No Card | What's Inside |
|---|---:|---:|---|
{chr(10).join(cat_rows)}

---

## 🤖 Free Models in Claude Code

Claude Code talks directly to the Anthropic Messages API. Point it at any verified native Anthropic endpoint below:

```bash
export ANTHROPIC_BASE_URL="https://api.z.ai/api/anthropic"
export ANTHROPIC_AUTH_TOKEN="your-free-key"
export ANTHROPIC_MODEL="glm-4.7-flash"
claude
```

| Provider | `ANTHROPIC_BASE_URL` | Free Allowance |
|---|---|---|
{chr(10).join(anth_rows)}

Need OpenAI-only providers (Groq, WowRouter, Google AI Studio) or local Ollama inside Claude Code? Follow [`guides/claude-code-with-free-models.md`](guides/claude-code-with-free-models.md) or browse [all {n_anth} Anthropic-compatible providers →](providers/anthropic-compatible.md).

---

## 📚 Guides & Runnable Code

| Guide / Example | Description |
|---|---|
| [🚀 Quickstart](guides/quickstart.md) | Working free API call in 2 minutes (curl, Python, Node.js) |
| [🤖 Claude Code with Free Models](guides/claude-code-with-free-models.md) | Native Anthropic endpoints, LiteLLM bridge, OSS grants, offline mode |
| [🛠️ Coding Tools Setup](guides/coding-tools.md) | Ready configs for OpenCode, Cline, Roo Code, Cursor, Codex CLI, Aider |
| [🔁 Failover & Rate Limits](guides/failover-and-rate-limits.md) | 4-layer zero-downtime free stack + HTTP 429 rotation strategy |
| [🧭 Choosing a Provider](guides/choosing-a-provider.md) | Decision matrix by speed, context, EU/GDPR, search, RAG, and grants |
| [🔒 Privacy & Commercial Use](guides/privacy-and-commercial-use.md) | Prompt logging, ZDR switches, and commercial rules |
| [💻 Local & Self-Hosted](local/README.md) | Ollama, LM Studio, llama.cpp, vLLM + 50 OSS gateways & key vaults |
| [🧪 Examples](examples/README.md) | Copy-paste `failover_router.py`, `streaming.py`, `basic.mjs`, `keyless.sh`, LiteLLM YAML |
| [❓ FAQ](guides/faq.md) | Verification rules, 429/403 troubleshooting, and `llms.txt` agent usage |

---

## 🪦 The Graveyard ({n_grave} Confirmed Ended / Blocked)

Free tiers die fast — we track dead offers honestly instead of leaving stale links in the main catalog. Recently retired or purged: **Hetzner Inference API**, **Mistral 1B/mo**, **Cerebras Keyless 1M/day**, **Atlassian Rovo Dev CLI**, **Chutes Free**, **Eden AI Free Credits**, **HollowAPI**, plus silent email-whitelist and QQ/Linux.do-locked relays.

👉 **[Read the full Graveyard & working replacements →](changelog/graveyard.md)**

---

## 🌐 Built & Maintained by иишко (@AlStack)

| Project | What You Get |
|---|---|
| **[иишко (@AlStack)](https://t.me/AlStack)** | Daily hand-verified free AI APIs, fresh credit drops, sandboxes, and zero-card cloud loopholes |
| **[@iishkoai](https://t.me/iishkoai)** | Unified AI bot & free-access aggregator for top frontier models |
| **[Community Chat](https://t.me/+h3Su0z0zl-M3NWNi)** | Live feedback, new gateway discoveries, and bug reports from real builders |

---

## 🙌 Contribute & License

Found a new free AI API, changed rate limit, or dead link? Edit [`data/catalog.json`](data/catalog.json), run `python3 scripts/build.py && python3 scripts/validate.py`, and open a PR — see [CONTRIBUTING.md](CONTRIBUTING.md).

Licensed under **[MIT](LICENSE)**. See [DISCLAIMER.md](DISCLAIMER.md) before sending production or sensitive data to any third-party free tier.

<div align="center">

**[🏠 Home](README.md)** · **[🇷🇺 Русская версия](README.ru.md)** · **[🔑 Flagships](providers/README.md)** · **[📂 Categories](#-full-directory-14-categories)** · **[🤖 Claude Code](guides/claude-code-with-free-models.md)** · **[💻 Local](local/README.md)** · **[🪦 Graveyard](changelog/graveyard.md)**

<sub>Maintained by <a href="https://t.me/AlStack">иишко (@AlStack)</a> · Last live verification: <code>{verified_at}</code> · Machine-readable: <a href="data/catalog.json">catalog.json</a> · <a href="data/catalog.csv">catalog.csv</a> · <a href="llms.txt">llms.txt</a></sub>

</div>
"""


def build_readme_ru(providers: list[dict[str, Any]], graveyard: list[dict[str, str]], verified_at: str, by_cat: dict[str, list[dict[str, Any]]]) -> str:
    n_total = len(providers)
    n_nocard = sum(not p.get("card_required", False) for p in providers)
    n_keyless = sum(p.get("signup") == "no_account" for p in providers)
    n_anth = sum(bool(p.get("anthropic_compatible")) for p in providers)
    n_flag = sum(bool(p.get("flagship")) for p in providers)
    n_grave = len(graveyard)

    flag_llms = [p for p in providers if p.get("flagship") and p["category"] == "llm_apis"]
    perm_keyless = [p for p in flag_llms if p["tier"] in ("keyless", "permanent")]
    renew_trial = [p for p in flag_llms if p["tier"] in ("renewable", "trial")]

    def llm_row_ru(p: dict[str, Any]) -> str:
        oai = "✅" if p.get("openai_compatible") else "—"
        anth = "✅" if p.get("anthropic_compatible") else "—"
        offer = p.get("free_offer_ru") or p["free_offer"]
        return (
            f"| **[{esc(p['name'])}](providers/{p['id']}.md)** | {clip(offer, 120)} | "
            f"{clip(p.get('limits') or '—', 75)} | {SIGNUP_BADGE_RU.get(p['signup'], p['signup'])} | {oai} | {anth} |"
        )

    cat_rows = []
    for ckey, cfile, _, ctitle_ru, _ in CATEGORIES:
        citems = by_cat.get(ckey, [])
        nc = sum(not x.get("card_required", False) for x in citems)
        cat_rows.append(f"| **[{ctitle_ru}](categories/{cfile})** | **{len(citems)}** | {nc} |")

    return f"""<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.png">
  <img alt="Awesome Free AI APIs от иишко (@AlStack): {n_total:,} проверенных бесплатных AI API, шлюзов, агентов, песочниц и облачных грантов" src="assets/banner-light.png" width="100%">
</picture>

<br/>

[![Stars](https://img.shields.io/github/stars/7shdcd77cb-ship-it/awesome-free-ai-apis?style=flat-square&logo=github&color=10B981)](https://github.com/7shdcd77cb-ship-it/awesome-free-ai-apis/stargazers)
[![Verified Free](https://img.shields.io/badge/проверено_живых-{n_total:,}-10B981?style=flat-square)](categories/01-llm-apis-and-gateways.md)
[![No Card](https://img.shields.io/badge/без_карты-{n_nocard:,}-10B981?style=flat-square)](providers/no-card.md)
[![Keyless](https://img.shields.io/badge/без_ключа_$0-{n_keyless}-06B6D4?style=flat-square)](providers/keyless.md)
[![Claude Code](https://img.shields.io/badge/Claude_Code-{n_anth}-D97757?style=flat-square)](providers/anthropic-compatible.md)
[![Last Verified](https://img.shields.io/badge/проверено-{verified_at.replace('-', '--')}-0F766E?style=flat-square)](CHANGELOG.md)

[![Канал @AlStack](https://img.shields.io/badge/Telegram-@AlStack_(иишко)-26A5E4?style=for-the-badge&logo=telegram&logoColor=white)](https://t.me/AlStack)
[![Бот @iishkoai](https://img.shields.io/badge/Бесплатное_API-@iishkoai-10B981?style=for-the-badge&logo=telegram&logoColor=white)](https://t.me/iishkoai)
[![English Version](https://img.shields.io/badge/🇬🇧_English_Version-README.md-1E293B?style=for-the-badge)](README.md)

**[🔑 Флагманские API](providers/README.md)** &nbsp;·&nbsp;
**[📂 Все 14 разделов](#-полный-каталог-14-категорий)** &nbsp;·&nbsp;
**[🔓 Без регистрации](providers/keyless.md)** &nbsp;·&nbsp;
**[🤖 Claude Code](guides/claude-code-with-free-models.md)** &nbsp;·&nbsp;
**[🔁 Ротатор 429](examples/python/failover_router.py)** &nbsp;·&nbsp;
**[🪦 Кладбище](changelog/graveyard.md)**

<sub>⭐ Поставь звезду репозиторию, если база сэкономила тебе деньги. Собрано и проверено вручную командой <a href="https://t.me/AlStack"><b>иишко (@AlStack)</b></a>.</sub>

</div>

---

## ⚡ Что внутри

Самая большая **живая база бесплатных AI API, шлюзов, кодинг-агентов, песочниц, парсеров, медиа-генераторов, бесплатных VPS/GPU и облачных грантов** — без мусора, реферальных хвостов и мёртвых китайских релеев.

- 🔑 **`{n_total:,}` живых сервисов** в **14 категориях** — **`{n_nocard:,}` без привязки карты**, **`{n_keyless}` работают вообще без аккаунта и ключа**.
- ⭐ **`{n_flag}` детальных карточек флагманов** с точными Base URL, моделями, лимитами и готовым кодом (`curl`, Python, Claude Code).
- 🤖 **`{n_anth}` провайдеров с нативным Anthropic API** — втыкаются напрямую в **Claude Code** без прокси.
- 🧹 **Жёсткая чистка перед релизом ({verified_at}):** вырезаны все мёртвые домены, припаркованные заглушки, pay-as-you-go без бесплатного тарифа, QQ/Linux.do-ловушки и китайские релеи с тихим белым списком почт. Всё умершее вынесено честно на [кладбище](changelog/graveyard.md) с рабочими заменами.
- 📦 **Удобно и людям, и агентам:** всё продублировано в [`data/catalog.json`](data/catalog.json), [`data/catalog.csv`](data/catalog.csv) и [`llms.txt`](llms.txt).

> [!TIP]
> **Быстрый тест за 10 секунд без регистрации:** запусти `bash examples/curl/keyless.sh` (идёт в [`api.free.ai`](providers/free-ai-api.md)) или забери 3–4 бесплатных ключа в [Google AI Studio](providers/google-ai-studio-gemini-api.md), [Groq](providers/groq.md), [WowRouter](providers/wowrouter.md) (244 `:free` модели) и [OpenRouter](providers/openrouter.md) и гоняй через авто-ротатор [`examples/python/failover_router.py`](examples/python/failover_router.py).

---

## 🟢 Топ постоянных и keyless LLM API ({len(perm_keyless)})

Надёжные постоянные бесплатные лимиты и эндпоинты без ключа. Клик по названию открывает карточку с Base URL и примерами кода.

| Сервис | Что дают бесплатно | Лимиты | Вход | OpenAI | Anthropic |
|---|---|---|---|---|---|
{chr(10).join(llm_row_ru(p) for p in perm_keyless)}

## 🔁 Топ обновляемых кредитов и триалов ({len(renew_trial)})

| Сервис | Что дают бесплатно | Лимиты | Вход | OpenAI | Anthropic |
|---|---|---|---|---|---|
{chr(10).join(llm_row_ru(p) for p in renew_trial)}

---

## 📂 Полный каталог (14 категорий · {n_total:,} проверенных записей)

| Категория | Живых записей | Без карты |
|---|---:|---:|
{chr(10).join(cat_rows)}

---

## 🤖 Бесплатные модели в Claude Code за 10 секунд

```bash
export ANTHROPIC_BASE_URL="https://api.z.ai/api/anthropic"
export ANTHROPIC_AUTH_TOKEN="твой-бесплатный-ключ"
export ANTHROPIC_MODEL="glm-4.7-flash"
claude
```

Полный список всех `{n_anth}` Anthropic-совместимых провайдеров (Z.AI, Free AI Pool на 100M DeepSeek/мес, UnoRouter 128 `:free`, OpenRouter, SponsoredTokens, FreeInference, Token Harbor, Langdock) и настройка через LiteLLM: **[guides/claude-code-with-free-models.md](guides/claude-code-with-free-models.md)**.

---

## 🪦 Кладбище ({n_grave} подтверждённых смертей и блокировок)

Мы не держим мёртвые ссылки ради красивого числа. Все закрытые лимиты (Hetzner Inference, Mistral 1B/мес, Cerebras keyless 1M/день, Atlassian Rovo Dev, Chutes Free, Eden AI, HollowAPI и китайские релеи с блокировкой Gmail/QQ-локом) вынесены отдельно с живыми альтернативами: **[changelog/graveyard.md](changelog/graveyard.md)**.

---

## 🖤 Экосистема иишко

- **[иишко (@AlStack)](https://t.me/AlStack)** — свежие бесплатные AI API, кредиты без карт, песочницы и рабочие связки каждый день
- **[Чат иишко](https://t.me/+h3Su0z0zl-M3NWNi)** — обсуждение шлюзов, баг-репорты и новые находки
- **[@iishkoai](https://t.me/iishkoai)** — бот и единое бесплатное API к топовым моделям

<sub>Проверено живым HTTP-проходом: <code>{verified_at}</code> · Лицензия: <a href="LICENSE">MIT</a> · Нашли новый абуз или умерший лимит? <a href="CONTRIBUTING.md">Открывайте PR или Issue</a>.</sub>
"""


def build_graveyard_md(graveyard: list[dict[str, str]], verified_at: str) -> str:
    lines = [
        "# 🪦 Free Tier Graveyard",
        "",
        "Free AI tiers die, shrink, or add card/QQ walls fast. We track ended and blocked offers honestly here — with live replacements — so the main catalog stays clean.",
        "",
        f"**{len(graveyard)} confirmed ended / blocked entries** · Last updated: `{verified_at}`",
        "",
        "[🏠 Home](../README.md) · [🇷🇺 Русская версия](../README.ru.md) · [🔑 Live Flagship Providers](../providers/README.md)",
        "",
        "---",
        "",
        "| Provider / Group | Ended / Purged | Reason | Working Replacement |",
        "|---|---|---|---|",
    ]
    for g in graveyard:
        lines.append(f"| **{esc(g['name'])}** | `{g['ended']}` | {esc(g['reason'])} | {esc(g['replacement'])} |")
    lines.append("")
    return "\n".join(lines)


def build_llms_txt(providers: list[dict[str, Any]], verified_at: str, by_cat: dict[str, list[dict[str, Any]]]) -> str:
    lines = [
        "# Awesome Free AI APIs (by иишко / @AlStack)",
        f"> {len(providers)} live-verified free AI APIs, keyless gateways, coding agents, sandboxes, scrapers, media APIs, free VPS/GPU tiers, and cloud grants (verified {verified_at}).",
        "",
        "## Machine-Readable Data",
        "- Full JSON catalog: data/catalog.json",
        "- Flat CSV catalog: data/catalog.csv",
        "- Confirmed dead/blocked tiers: data/graveyard.json",
        "",
        "## Categories",
    ]
    for ckey, cfile, ctitle_en, _, cdesc in CATEGORIES:
        lines.append(f"- categories/{cfile}: {ctitle_en} ({len(by_cat.get(ckey, []))} entries) — {cdesc}")
    lines.extend(["", "## Top Flagship Free LLM & Search APIs"])
    for p in providers:
        if not p.get("flagship"):
            continue
        base = f" | base_url={p['api_base']}" if p.get("api_base") else ""
        anth = f" | anthropic_url={p['anthropic_base']}" if p.get("anthropic_base") else ""
        lines.append(f"- {p['name']} ({p['url']}){base}{anth}: {p['free_offer']} [card={p['card_required']}, signup={p['signup']}]")
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    catalog = json.loads((DATA_DIR / "catalog.json").read_text(encoding="utf-8"))
    grave_data = json.loads((DATA_DIR / "graveyard.json").read_text(encoding="utf-8"))
    providers: list[dict[str, Any]] = catalog["providers"]
    graveyard: list[dict[str, str]] = grave_data["entries"]
    verified_at = catalog["verified_at"]

    cat_map = {c[0]: c for c in CATEGORIES}
    by_cat: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for p in providers:
        by_cat[p["category"]].append(p)

    # 1. Category pages
    CAT_DIR.mkdir(parents=True, exist_ok=True)
    for ckey, cfile, ctitle_en, ctitle_ru, cdesc in CATEGORIES:
        md = build_category_page(ckey, cfile, ctitle_en, ctitle_ru, cdesc, by_cat.get(ckey, []), verified_at)
        (CAT_DIR / cfile).write_text(md, encoding="utf-8")

    # 2. Provider deep-dive pages & filtered indexes
    PROV_DIR.mkdir(parents=True, exist_ok=True)
    flagships = [p for p in providers if p.get("flagship")]
    for p in flagships:
        (PROV_DIR / f"{p['id']}.md").write_text(build_provider_page(p, cat_map), encoding="utf-8")

    (PROV_DIR / "README.md").write_text(
        build_provider_index("🔑 Flagship Free AI Providers", "Hand-audited flagship LLM gateways, keyless APIs, search/RAG platforms, coding agents, and major grants — each with its own setup page.", flagships, verified_at),
        encoding="utf-8",
    )
    (PROV_DIR / "no-card.md").write_text(
        build_provider_index("💳 No-Credit-Card Providers", "Every live-verified provider in the catalog requiring zero credit card (top LLM & flagship entries shown first).", [p for p in providers if not p.get("card_required", False)][:350], verified_at),
        encoding="utf-8",
    )
    (PROV_DIR / "keyless.md").write_text(
        build_provider_index("🔓 Keyless & Zero-Signup Free APIs", "Endpoints and tools you can call right now with zero account registration.", [p for p in providers if p.get("signup") == "no_account"], verified_at),
        encoding="utf-8",
    )
    (PROV_DIR / "anthropic-compatible.md").write_text(
        build_provider_index("🤖 Native Anthropic-Compatible Providers (Claude Code Ready)", "Free endpoints speaking the Anthropic Messages API (`/v1/messages`) natively.", [p for p in providers if p.get("anthropic_compatible")], verified_at),
        encoding="utf-8",
    )
    (PROV_DIR / "permanent-free.md").write_text(
        build_provider_index("🟢 Permanent Free Tiers", "Ongoing free APIs and platforms whose quotas reset rather than expiring after a one-time trial.", [p for p in providers if p.get("tier") in ("permanent", "keyless")], verified_at),
        encoding="utf-8",
    )

    # 3. Graveyard & Changelog
    CL_DIR.mkdir(parents=True, exist_ok=True)
    (CL_DIR / "graveyard.md").write_text(build_graveyard_md(graveyard, verified_at), encoding="utf-8")
    (ROOT / "CHANGELOG.md").write_text(
        f"# Changelog\n\n## v1.0.0 — {verified_at}\n\n"
        f"- Initial public release curated by **[иишко (@AlStack)](https://t.me/AlStack)**.\n"
        f"- **{len(providers):,} live HTTP-verified** free AI APIs, gateways, coding agents, sandboxes, scrapers, media APIs, free VPS/GPU tiers, proxies, utilities, and cloud grants across 14 categories.\n"
        f"- **{len(flagships)} dedicated flagship provider pages** with Base URLs, model IDs, curl/Python snippets, and Claude Code native configs.\n"
        f"- Bilingual hubs (`README.md` + `README.ru.md`), `data/catalog.json`, `data/catalog.csv`, `llms.txt`, runnable failover router, and automated link/hygiene validation.\n"
        f"- Purged 247 dead, parked, paid-only, QQ-locked, and email-whitelist-blocked relays into [`changelog/graveyard.md`](changelog/graveyard.md).\n",
        encoding="utf-8",
    )

    # 4. README.md, README.ru.md, llms.txt
    (ROOT / "README.md").write_text(build_readme_en(providers, graveyard, verified_at, by_cat), encoding="utf-8")
    (ROOT / "README.ru.md").write_text(build_readme_ru(providers, graveyard, verified_at, by_cat), encoding="utf-8")
    (ROOT / "llms.txt").write_text(build_llms_txt(providers, verified_at, by_cat), encoding="utf-8")

    # 5. Re-export clean CSV
    cols = ["id", "name", "category", "tier", "url", "api_base", "anthropic_base", "free_offer", "limits", "signup", "card_required", "openai_compatible", "anthropic_compatible", "caveat", "flagship", "http_status", "verified_at"]
    with open(DATA_DIR / "catalog.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for p in providers:
            w.writerow({k: p.get(k, "") for k in cols})

    print(f"[build.py] Built README.md, README.ru.md, llms.txt, {len(CATEGORIES)} categories, {len(flagships)} flagship pages, graveyard ({len(graveyard)}), and CSV for {len(providers):,} live entries.")


if __name__ == "__main__":
    main()
