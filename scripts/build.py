#!/usr/bin/env python3
"""Deterministic 9-department repository builder for Awesome Free AI & Dev APIs.

Reads data/catalog.json and data/graveyard.json and generates:
  - README.md (flagship English hub)
  - README.ru.md (flagship Russian hub)
  - departments/<01..09>/README.md + <subcat>.md (all 9 departments & 29 sub-catalogs)
  - providers/README.md, no-card.md, keyless.md, anthropic-compatible.md, permanent-free.md, <id>.md
  - changelog/graveyard.md & CHANGELOG.md
  - data/by_department/<dept>.json + data/catalog.csv + llms.txt

Usage:
    python3 scripts/build.py
"""
from __future__ import annotations

import csv
import json
import shutil
from collections import defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DEPT_DIR = ROOT / "departments"
PROV_DIR = ROOT / "providers"
CL_DIR = ROOT / "changelog"

REPO_URL = "https://github.com/7shdcd77cb-ship-it/awesome-free-ai-apis"
REPO_SLUG = "7shdcd77cb-ship-it/awesome-free-ai-apis"

# (dept_id, title_en, title_ru, desc_en, [(subcat_id, sub_title_en, sub_title_ru, sub_desc)])
DEPARTMENTS: list[tuple[str, str, str, str, list[tuple[str, str, str, str]]]] = [
    (
        "01-llm-inference",
        "🧠 LLM Inference & Multi-Model Gateways",
        "🧠 LLM API и мультимодельные шлюзы",
        "OpenAI & Anthropic-compatible inference APIs, keyless endpoints, `:free` routers, permanent free tiers, and embeddings.",
        [
            ("keyless-and-permanent", "Keyless & Permanent Free LLM APIs", "Keyless и постоянные бесплатные LLM API", "Zero-account endpoints and ongoing free LLM tiers whose quotas reset automatically."),
            ("renewable-and-gateways", "Renewable Credits & Multi-Model Gateways", "Обновляемые кредиты и мультимодельные роутеры", "Daily/weekly/monthly renewing allowances and multi-model gateways behind one key."),
            ("trials-and-regional", "Trial Credits & Sovereign / Regional Clouds", "Стартовые триалы и региональные AI-облака", "One-time token/credit trials plus EU, APAC, and sovereign developer LLM clouds."),
            ("embeddings-and-rerank", "Embeddings, Rerankers & Moderation", "Эмбеддинги, реранкеры и модерация", "Free vector embedding models, RAG rerankers, classification, and guardrail APIs."),
        ],
    ),
    (
        "02-parsing-scraping-search",
        "🔎 Parsing, Web Scraping, SERP, OCR & Proxies",
        "🔎 Парсинг, скрапинг, SERP, OCR и прокси",
        "Everything needed for $0 web data pipelines: AI search, SERP JSON, anti-bot scrapers, headless browsers, PDF/OCR, social feeds, proxies & WHOIS/DNS.",
        [
            ("ai-search-and-serp", "AI Web Search, Grounding & SERP APIs", "AI-поиск, SERP и SEO-аналитика", "Live web search, Google/Bing SERP JSON, grounding APIs, and SEO/keyword data."),
            ("scrapers-and-headless", "Web Scrapers, Anti-Bot & Headless Browsers", "Скраперы, антибот-шлюзы и headless-браузеры", "HTML-to-Markdown extractors, JS-rendering scrapers, cloud browsers, screenshots & web-to-JSON."),
            ("pdf-ocr-and-documents", "PDF, OCR, Tables & Document Parsing", "Парсинг PDF, таблиц, OCR и документов", "Turn complex PDFs, scanned invoices, charts, and office docs into clean RAG-ready JSON/Markdown."),
            ("social-news-and-feeds", "Social, News, Jobs, Transcripts & RSS APIs", "Соцсети, новости, вакансии, транскрипты и RSS", "Keyless & free APIs for X/Twitter, Reddit, Bluesky, HN, YouTube transcripts, news, remote jobs & archives."),
            ("proxies-and-unblockers", "Free Proxies, Tunnels, IP, DNS & WHOIS", "Бесплатные прокси, туннели, IP, DNS и WHOIS", "Free proxy pools, local-to-public tunnels, IP geolocation, ASN, WHOIS/RDAP, and cert transparency."),
        ],
    ),
    (
        "03-coding-agents-ide",
        "💻 Coding Agents, AI Coworkers, CLIs & IDEs",
        "💻 Кодинг-агенты, AI-сотрудники (типа Viktor), CLI и IDE",
        "Autonomous cloud-computer AI coworkers ($50–$100 free credits), terminal coding agents, AI IDEs, app builders & PR review bots.",
        [
            ("cli-and-terminal", "Terminal & CLI Coding Agents", "Терминальные и CLI кодинг-агенты", "Autonomous coding agents running straight in your terminal with free daily/monthly quotas."),
            ("ides-and-editors", "AI IDEs, Editors & Autocomplete Extensions", "AI-IDE, редакторы и плагины автодополнения", "AI-native editors and VS Code / JetBrains extensions with permanent free tiers."),
            ("app-builders-and-review", "AI Coworkers, App Builders & PR Review", "AI-сотрудники (типа Viktor), билдеры и PR-ревью", "Autonomous AI coworkers with cloud computers (Viktor, Lindy, Manus, Dust, Tasklet), full-stack app generators & PR review bots."),
        ],
    ),
    (
        "04-multimodal-media",
        "🎨 Multimodal Media (Audio, Image, Video & 3D)",
        "🎨 Мультимодалка (Аудио, Картинки, Видео и 3D)",
        "Speech-to-text, expressive TTS, voice agents, music, FLUX/SDXL image generation, vision, video synthesis, avatars & 3D models.",
        [
            ("audio-tts-stt-music", "Audio, TTS, STT, Voice Agents & Music", "Аудио, TTS, STT, голосовые агенты и музыка", "Whisper/Nova transcription, realistic TTS, voice cloning, real-time voice agents, and AI music."),
            ("image-and-vision", "Image Generation, Upscalers, Vision & Stock", "Генерация картинок, апскейл, Vision и стоки", "FLUX/SDXL APIs, background removal, upscaling, object detection, avatars, and free stock media."),
            ("video-and-3d", "Video Generation, Lip-Sync, Avatars & 3D", "Генерация видео, липсинк, аватары и 3D", "Text-to-video, image-to-video, AI avatars, video understanding, and 3D mesh generation."),
        ],
    ),
    (
        "05-compute-vps-sandboxes",
        "🖥️ Compute, Agent Sandboxes, VPS & GPU Cloud",
        "🖥️ Вычисления, песочницы, VPS и GPU-облака",
        "Isolated Firecracker/Docker sandboxes for AI agents, cloud browsers, always-free VPS/PaaS hosting, and free GPU notebooks/serverless.",
        [
            ("agent-sandboxes-microvms", "Agent Sandboxes, MicroVMs & Computer-Use", "Песочницы для агентов, MicroVM и Computer-Use", "Fast isolated code execution sandboxes, compilers, and cloud desktop environments."),
            ("free-vps-and-paas", "Always-Free VPS, Docker PaaS & Edge Hosting", "Бесплатные VPS, Docker PaaS и Edge-хостинг", "Permanent free VMs, container hosting, serverless functions, and static/edge platforms."),
            ("gpu-and-serverless-compute", "Free GPUs, Notebooks & Serverless Compute", "Бесплатные GPU, ноутбуки и Serverless Compute", "Recurring GPU credits, T4/P100/H200 notebook runtimes, and serverless GPU inference hosts."),
        ],
    ),
    (
        "06-cloud-credits-and-grants",
        "🏛️ No-Card Credit Bundles, Startup & OSS Grants",
        "🏛️ Триал-бандлы без карты и гранты ($1K–$150K)",
        "High-value $25–$500 no-card starter credit bundles plus $1,000–$150,000 official startup, open-source, student & research grants.",
        [
            ("nocard-credit-bundles", "No-Card Credit Bundles & Cloud Trials", "Кредитные бандлы и облачные триалы без карты", "Generous cloud, GPU, and API trial credit packages accessible with zero credit card."),
            ("startup-oss-research-grants", "Startup, OSS, Student & Research Grants", "Гранты для стартапов, OSS, студентов и науки", "Official compute and frontier-model grants from Anthropic, Azure, OVH, GCP, AWS, GitHub & more."),
        ],
    ),
    (
        "07-backend-data-infra",
        "🛠️ Backend, Databases, Vector DBs, Auth, Mail & MCP",
        "🛠️ Бэкенд, БД, векторки, Auth, почта и MCP",
        "Serverless Postgres/SQLite/Redis, vector databases, AI agent memory, transactional email, auth, object storage, observability & remote MCP.",
        [
            ("databases-and-vectors", "Serverless SQL/NoSQL, Vector DBs & AI Memory", "Serverless БД, векторные базы и память агентов", "Forever-free Postgres, SQLite edge, Redis, Qdrant/Pinecone/Milvus, and agent memory layers."),
            ("email-auth-and-messaging", "Email, Inbound Mail, Auth, SMS & Realtime", "Почта, Auth, SMS, WebSockets и уведомления", "Transactional email APIs, temp/inbound agent mail, auth providers, push notifications & WebRTC."),
            ("storage-cdn-and-edge", "Object Storage, CDN, DNS, SSL & Media Pipelines", "Объектное хранилище, CDN, DNS, SSL и конвертеры", "Zero-egress S3 storage, dynamic DNS, ACME SSL, file/PDF conversion, and media CDNs."),
            ("monitoring-mcp-and-utils", "Hosted MCP, Observability, Secrets, Security & Utils", "Hosted MCP, мониторинг, секреты, AppSec и утилиты", "Remote MCP servers, LLM tracing, error tracking, analytics, secrets vaults, webhooks & testing APIs."),
        ],
    ),
    (
        "08-public-data-osint-finance",
        "🌍 Public Data, Finance, Crypto, Maps, Science & OSINT",
        "🌍 Открытые данные, финансы, крипта, карты, наука и OSINT",
        "Permanent keyless & free-key APIs for DeFi, stocks, FX, weather, maps, threat intel, academic papers, government data & API directories.",
        [
            ("finance-crypto-and-markets", "Crypto, DeFi, Blockchain RPC, Stocks & FX", "Крипта, DeFi, блокчейн RPC, акции и курсы валют", "Real-time market data, DeFi TVL, DEX pairs, free RPC nodes, stocks, SEC EDGAR, and ECB FX."),
            ("geo-maps-weather-and-osint", "Maps, Geocoding, Weather, NLP & Threat Intel", "Карты, геокодинг, погода, перевод и Threat Intel", "OpenStreetMap geocoding, routing, weather, air quality, translation, and malware/OSINT threat feeds."),
            ("academic-science-and-gov", "Science, Space, Biomedical, Gov & Packages", "Наука, космос, медицина, госданные и реестры пакетов", "arXiv, PubMed, OpenAlex, NASA, Copernicus satellite, legal/gov portals, PyPI/npm/OSV metadata."),
            ("directories-and-trackers", "Public API Directories, Culture & Benchmarks", "Каталоги API, медиа-базы и бенчмарки LLM", "Curated public-API trackers, live LLM leaderboards, books, movies, anime, games, and museum APIs."),
        ],
    ),
    (
        "09-local-and-selfhosted-oss",
        "🔓 Local AI Runners & Self-Hosted OSS Gateways/Scrapers",
        "🔓 Локальные движки и Self-Hosted OSS шлюзы/парсеры",
        "Zero-cost, unlimited open-source GitHub repositories: local LLM/audio servers, multi-provider free-key rotators, stealth browsers & OCR.",
        [
            ("local-runners", "Local LLM, VLM, TTS, STT & Image Servers", "Локальные серверы LLM, VLM, TTS, STT и картинок", "Run frontier open models privately on your GPU or Apple Silicon with OpenAI-compatible localhost APIs."),
            ("oss-gateways-and-tools", "OSS Multi-Provider Routers, Scrapers, OCR & Monitors", "OSS-роутеры, скраперы, антибот-браузеры, OCR и мониторинг", "Self-hosted LLM proxies, free-key rotators, Crawl4AI/Scrapling/Camoucat, Docling/MinerU, SearXNG & status pages."),
        ],
    ),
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


def clip(text: str, limit: int = 155) -> str:
    s = esc(text)
    return s if len(s) <= limit else s[: limit - 1].rstrip() + "…"


def build_subcat_page(
    dept_id: str,
    dept_title_en: str,
    sub_id: str,
    sub_title_en: str,
    sub_title_ru: str,
    sub_desc: str,
    items: list[dict[str, Any]],
    verified_at: str,
) -> str:
    no_card = sum(not x.get("card_required", False) for x in items)
    keyless = sum(x.get("signup") == "no_account" for x in items)
    lines = [
        f"# {sub_title_en}",
        f"<sub>{sub_title_ru}</sub>",
        "",
        sub_desc,
        "",
        f"**{len(items)} live-verified entries** · **{no_card} no card** · **{keyless} keyless** · Verified `{verified_at}`",
        "",
        f"[← {dept_title_en}](README.md) · [🏠 Home](../../README.md) · [🇷🇺 Русская версия](../../README.ru.md) · [🔑 Flagships](../../providers/README.md)",
        "",
        "---",
        "",
        "| Provider | Tier | Sign-up | What's Free | Limits / Specs | Caveat |",
        "|---|---|---|---|---|---|",
    ]
    for x in items:
        if x.get("flagship"):
            name_cell = f"⭐ **[{esc(x['name'])}](../../providers/{x['id']}.md)** ([site]({x['url']}))"
        else:
            name_cell = f"**[{esc(x['name'])}]({x['url']})**"
        extra = f" ⭐{x['stars']:,}" if x.get("stars") else ""
        lines.append(
            f"| {name_cell}{extra} | {TIER_BADGE.get(x['tier'], x['tier'])} | {SIGNUP_BADGE.get(x['signup'], x['signup'])} | "
            f"{clip(x['free_offer'], 145)} | {clip(x.get('limits') or '—', 100)} | {clip(x.get('caveat') or '—', 100)} |"
        )
    lines.extend([
        "",
        "---",
        f"<sub>Maintained by <a href=\"https://t.me/AlStack\">иишко (@AlStack)</a> · Found a broken link or changed limit? <a href=\"../../CONTRIBUTING.md\">Open a PR or Issue</a>.</sub>",
        "",
    ])
    return "\n".join(lines)


def build_dept_readme(
    dept_id: str,
    title_en: str,
    title_ru: str,
    desc_en: str,
    subs: list[tuple[str, str, str, str]],
    by_sub: dict[str, list[dict[str, Any]]],
    verified_at: str,
) -> str:
    all_items = [x for sid, *_ in subs for x in by_sub.get(sid, [])]
    no_card = sum(not x.get("card_required", False) for x in all_items)
    keyless = sum(x.get("signup") == "no_account" for x in all_items)
    flagships = [x for x in all_items if x.get("flagship")]

    lines = [
        f"# {title_en}",
        f"<sub>{title_ru}</sub>",
        "",
        desc_en,
        "",
        f"**{len(all_items):,} live-verified entries** · **{no_card:,} no credit card** · **{keyless} keyless** · Last verified `{verified_at}`",
        "",
        "[🏠 Home](../../README.md) · [🇷🇺 Русская версия](../../README.ru.md) · [🔑 Flagships](../../providers/README.md) · [🪦 Graveyard](../../changelog/graveyard.md)",
        "",
        "---",
        "",
        "## 📂 Sections in This Department",
        "",
        "| Section | Live Entries | No Card | Keyless | What's Inside |",
        "|---|---:|---:|---:|---|",
    ]
    for sid, st_en, _, sdesc in subs:
        sitems = by_sub.get(sid, [])
        s_nc = sum(not x.get("card_required", False) for x in sitems)
        s_kl = sum(x.get("signup") == "no_account" for x in sitems)
        lines.append(f"| **[{st_en}]({sid}.md)** | **{len(sitems)}** | {s_nc} | {s_kl} | {sdesc} |")

    if flagships:
        lines.extend([
            "",
            f"## ⭐ Top Flagship Picks ({len(flagships)})",
            "",
            "| Provider | Sign-up | What's Free | Limits |",
            "|---|---|---|---|",
        ])
        for p in flagships[:20]:
            lines.append(
                f"| **[{esc(p['name'])}](../../providers/{p['id']}.md)** | {SIGNUP_BADGE.get(p['signup'], p['signup'])} | "
                f"{clip(p['free_offer'], 135)} | {clip(p.get('limits') or '—', 85)} |"
            )

    lines.extend([
        "",
        f"📦 Machine-readable export for this department: [`data/by_department/{dept_id}.json`](../../data/by_department/{dept_id}.json)",
        "",
    ])
    return "\n".join(lines)


def build_provider_page(p: dict[str, Any], dept_map: dict[str, tuple[str, str, str, str, list]]) -> str:
    dept = dept_map[p["department"]]
    signup_lbl = SIGNUP_BADGE.get(p["signup"], p["signup"])
    tier_lbl = TIER_BADGE.get(p["tier"], p["tier"])
    oai = "✅ Yes" if p.get("openai_compatible") else "—"
    anth = "✅ Yes (Claude Code ready)" if p.get("anthropic_compatible") else "—"
    card = "Yes" if p.get("card_required") else "No"

    lines = [
        f"# {p['name']}",
        "",
        f"**Department:** [{dept[1]}](../departments/{dept[0]}/README.md) &nbsp;·&nbsp; **Tier:** {tier_lbl} &nbsp;·&nbsp; **Sign-up:** {signup_lbl} &nbsp;·&nbsp; **Last verified:** `{p['verified_at']}`",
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
        lines.append(f"- **API Base URL:** `{p['api_base']}`")
    if p.get("anthropic_base"):
        lines.append(f"- **Anthropic Base URL:** `{p['anthropic_base']}`")
    if p.get("models_sample"):
        lines.append(f"- **Verified sample models:** " + ", ".join(f"`{m}`" for m in p["models_sample"]))
    if p.get("caveat"):
        lines.extend(["", "> [!NOTE]", f"> **Honest caveat:** {esc(p['caveat'])}"])

    if p.get("api_base") and p.get("openai_compatible"):
        sample_model = (p.get("models_sample") or ["<model-id>"])[0]
        key_val = "free" if p["signup"] == "no_account" else "YOUR_FREE_API_KEY"
        lines.extend([
            "",
            "## Quickstart (OpenAI-Compatible)",
            "",
            "```bash",
            f"curl -sS {p['api_base'].rstrip('/')}/chat/completions \\",
            '  -H "Content-Type: application/json" \\',
            f'  -H "Authorization: Bearer {key_val}" \\',
            f"  -d '{{\"model\": \"{sample_model}\", \"messages\": [{{\"role\": \"user\", \"content\": \"Hello!\"}}]}}'",
            "```",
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
        f"[← All Flagships](README.md) · [{dept[1]}](../departments/{dept[0]}/README.md) · [🏠 Home](../README.md)",
        "",
    ])
    return "\n".join(lines)


def build_provider_index(title: str, subtitle: str, items: list[dict[str, Any]], verified_at: str) -> str:
    lines = [
        f"# {title}",
        "",
        subtitle,
        "",
        f"**{len(items):,} live-verified entries** · Last verified: `{verified_at}`",
        "",
        "[🏠 Home](../README.md) · [🔑 All Flagships](README.md) · [🔓 Keyless](keyless.md) · [💳 No Card](no-card.md) · [🤖 Anthropic / Claude Code](anthropic-compatible.md) · [🟢 Permanent Free](permanent-free.md)",
        "",
        "---",
        "",
        "| Provider | Department | Tier | Sign-up | Base URL | What's Free |",
        "|---|---|---|---|---|---|",
    ]
    for x in items:
        if x.get("flagship"):
            name_cell = f"⭐ **[{esc(x['name'])}]({x['id']}.md)** ([site]({x['url']}))"
        else:
            name_cell = f"**[{esc(x['name'])}]({x['url']})**"
        base_cell = f"`{x['anthropic_base'] or x['api_base']}`" if (x.get("anthropic_base") or x.get("api_base")) else "—"
        lines.append(
            f"| {name_cell} | [`{x['department']}`](../departments/{x['department']}/README.md) | {TIER_BADGE.get(x['tier'], x['tier'])} | "
            f"{SIGNUP_BADGE.get(x['signup'], x['signup'])} | {base_cell} | {clip(x['free_offer'], 135)} |"
        )
    lines.append("")
    return "\n".join(lines)


# [picture, English caption, Russian caption]
FIRST_SCREEN = [  # rows at the very top of both READMEs, each with the width of one picture
    (100, [("assets/iishkorouter-dashboard.png", "Router: who answers on each line", "Роутер: кто отвечает на каждой линии")]),
    (49, [
        ("docs/v36_hub.png", "All 25 tools of the router", "Все 25 инструментов роутера"),
        ("assets/screens/site-dark.png", "The catalog website", "Сайт каталога"),
    ]),
    (23, [
        ("assets/screens/phone-overview.png", "The router on a phone", "Роутер на телефоне"),
        ("assets/screens/phone-tools.png", "The tools on a phone", "Инструменты на телефоне"),
        ("assets/screens/phone-limits.png", "The limits on a phone, demo data", "Лимиты на телефоне, данные тестовые"),
        ("assets/screens/phone-site.png", "The website on a phone", "Сайт на телефоне"),
    ]),
]
GALLERY = [  # the rest, two in a row, further down
    ("assets/screens/dashboard-light.png", "The router in the light theme", "Роутер в светлой теме"),
    ("assets/screens/site-light.png", "The website in the light theme", "Сайт в светлой теме"),
    ("assets/screens/combos.png", "Combos: which gateways stand behind a name", "Комбо: какие шлюзы стоят за именем"),
    ("assets/screens/limits.png", "Limits and savings, demo data", "Лимиты и экономия, данные тестовые"),
    ("assets/screens/catalog.png", "The catalog inside the router", "Каталог внутри роутера"),
    ("docs/v35_configs.png", "Setup of 16 apps in one click", "Настройка 16 программ в один клик"),
]


def first_screen(lang: str) -> str:
    """The pictures a visitor sees before any text. Plain images, because a table on GitHub adds borders."""
    rows = []
    for width, pictures in FIRST_SCREEN:
        row = "\n".join(f'<img alt="{ru if lang == "ru" else en}" src="{path}" width="{width}%">' for path, en, ru in pictures)
        rows.append(f"<p>\n{row}\n</p>")
    return "\n".join(rows)


def gallery(lang: str) -> str:
    rows = ["<table>"]
    for i in range(0, len(GALLERY), 2):
        cells = []
        for path, en, ru in GALLERY[i : i + 2]:
            caption = ru if lang == "ru" else en
            cells.append(f'<td width="50%" align="center"><img alt="{caption}" src="{path}" width="100%"><br/><sub>{caption}</sub></td>')
        rows.append("<tr>" + "".join(cells) + "</tr>")
    rows.append("</table>\n")
    return "\n".join(rows)


UNRELEASED = """## Unreleased

**What works differently**

- **`/v1` asks strangers for a key.** Requests through a tunnel, from another device or from a website need an access key. Programs on the same computer still need nothing. See [Who May Use Your Router](iishkorouter/README.md#who-may-use-your-router).
- **The `systemd` unit belongs to your account, not to root.** Remove the old one with `sudo systemctl disable --now iishkorouter`, then follow option C in the README.
- **Keys of OpenAI, Anthropic, Mistral, DeepSeek, xAI and other paid vendors** can be added. They are used only for the vendor's own models, never by `auto/*`.
- **The Web-Cookie tab is gone:** it had no providers behind it. The token of the `gh` CLI is no longer imported.
- **A service leaves the catalog only after several failed audits in a row:** two if it answers with an error page, five if it is silent. A site that refuses the robot with 403, 429 or 451 is alive and stays. Until then it only drops out of the tops. 39 services that had been removed after a single failed check are back.

**New**

- **What's new:** every nightly audit writes which services were added, removed or changed their limits, for the website and as [RSS](https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/feed.xml).
- **Website:** sorting, filters in the address so that a search can be shared, a card with the catch, the base URL and a ready `curl`, and "My stack" that exports a `.env`. It loads a smaller file and opens faster on a phone.

- **Router, the route in the request:** `:fast`, `:best` and `:online` after the name of a combo, and the OpenRouter fields `models` and `provider`. See [Choose the Route in the Request](iishkorouter/README.md#choose-the-route-in-the-request).
- **Router, strategies:** `quota-aware` and `last-good`.
- **Router, access keys with limits:** requests per minute, requests and tokens per day, an end date.
- **Router, dashboard:** drawn as a metro map. A combo is a line, a gateway is a station, and a request rides along the line as a train, so you see who refused and who answered. The first page also lists all 25 tools, usage for a day, a week or a month, and how many free requests are left today. It works on a phone, where it used to have no menu.\n- **Catalog, from your issues:** Jarbird (#4) and Altworthy MCP (#3).\n- **Dependabot** updates the GitHub Actions once a month (#2).\n- **Pictures:** new banners and preview, and 13 screenshots in both READMEs: the dashboard, the website and the phone. The first seven stand at the very top.\n- **Film:** 29 seconds about the router with sound, in Russian and English, made in code with Remotion, also as a vertical version for phones. Its source is in [`video/`](video/README.md).

**Fixed**

- Nine closed free tiers are out of the catalog, the tops and the built-in combos: GitHub Models, Gemini CLI with a Google login, Qwen Code OAuth, Inception Mercury, Chutes, Arli AI, CheapLLM, Hanzo, Runcrate. The limits of Groq are the current ones. `validate.py` now fails if a buried service comes back or an entry says itself that it is over.
- Ten services were listed twice.
- 1-click setup and its rollback keep what was in your IDE configs, comments included.
- The token saver no longer cuts fresh files and tables, and it can be switched off for Claude Code.
- Claude Code, Codex and Gemini requests go through the same settings, limits, cache and logs as OpenAI ones.
- Gemini CLI can use tools through the router, and Codex can make several calls in one turn.
- Claude Code, Codex and Gemini CLI see how full the context is, so they shorten a long session in time. They used to get 0 tokens. OpenCode gets an estimate if the gateway does not count.
- An answer that breaks off in the middle is an error for the client, the logs and the circuit breaker. It used to look finished.
- A gateway that opens a stream with `200 OK` and then sends a web page or an error no longer stops the chain: the next one is asked.
- `auto/fastest` and the other speed rankings compare response times. They used to compare the HTTP status, which is 200 for everybody.
- A model that is gone or a prompt that is too long no longer switches off the whole provider.
- The word "raw" in a prompt no longer sends it to the uncensored pool.
- Model names from a gateway can no longer run code in the dashboard.
- The dashboard, the log console and the status page show measured numbers, failures included.
- All catalog tools of the MCP server are installed by `install.sh` and Docker, and "no card" leaves out services that need a card.

"""


def top_order(p: dict[str, Any]) -> tuple[bool, int, str]:
    """Best score first; services that answer the robot with 403 go last."""
    blocked = p.get("audit_status") in ("waf_403", "unreachable") or p.get("api_probe_status") == "api_403_blocked"
    return blocked, -(p.get("abuz_score") or 0), p["name"].lower()


def build_readme_en(providers: list[dict[str, Any]], graveyard: list[dict[str, str]], verified_at: str, by_dept: dict[str, list[dict[str, Any]]]) -> str:
    n_total = len(providers)
    n_nocard = sum(not p.get("card_required", False) for p in providers)
    n_keyless = sum(p.get("signup") == "no_account" for p in providers)
    n_keyless_direct = sum(
        p.get("signup") == "no_account"
        and p.get("department") != "09-local-and-selfhosted-oss"
        and p.get("api_probe_status") in ("api_200_json", "api_200")
        for p in providers
    )
    n_anth = sum(bool(p.get("anthropic_compatible")) for p in providers)
    n_parsing = len(by_dept.get("02-parsing-scraping-search", []))
    n_flag = sum(bool(p.get("flagship")) for p in providers)
    n_grave = len(graveyard)

    flag_llms = sorted((p for p in providers if p.get("flagship") and p["department"] == "01-llm-inference"), key=top_order)
    perm_keyless = [p for p in flag_llms if p["tier"] in ("keyless", "permanent")]
    renew_trial = [p for p in flag_llms if p["tier"] in ("renewable", "trial")]
    anth_flag = [p for p in providers if p.get("flagship") and p.get("anthropic_compatible") and p.get("anthropic_base")]

    def llm_row(p: dict[str, Any]) -> str:
        oai = "✅" if p.get("openai_compatible") else "—"
        anth = "✅" if p.get("anthropic_compatible") else "—"
        models_txt = ", ".join(p.get("models_sample", [])[:3]) or "—"
        return (
            f"| **[{esc(p['name'])}](providers/{p['id']}.md)** | {clip(p['free_offer'], 110)} | "
            f"{clip(p.get('limits') or '—', 72)} | {SIGNUP_BADGE.get(p['signup'], p['signup'])} | {oai} | {anth} | `{clip(models_txt, 46)}` |"
        )

    dept_rows = []
    for did, dt_en, _, ddesc, subs in DEPARTMENTS:
        ditems = by_dept.get(did, [])
        nc = sum(not x.get("card_required", False) for x in ditems)
        kl = sum(x.get("signup") == "no_account" for x in ditems)
        sub_links = " · ".join(f"[{st_en.split('&')[0].split(',')[0].strip()}](departments/{did}/{sid}.md)" for sid, st_en, *_ in subs)
        dept_rows.append(f"| **[{dt_en}](departments/{did}/README.md)** | **{len(ditems):,}** | {nc:,} | {kl} | {sub_links} |")

    anth_rows = [
        f"| [{esc(p['name'])}](providers/{p['id']}.md) | `{p['anthropic_base']}` | {clip(p.get('limits') or p['free_offer'], 90)} |"
        for p in anth_flag[:10]
    ]

    n_media = len(by_dept.get("04-multimodal-media", []))
    n_agents = len(by_dept.get("03-coding-agents-ide", []))
    perm_top = perm_keyless[:10]
    perm_rest = perm_keyless[10:]
    renew_top = renew_trial[:10]
    renew_rest = renew_trial[10:]

    perm_more = ""
    if perm_rest:
        perm_more = (
            f"\n<details>\n<summary><b>Show {len(perm_rest)} more keyless & permanent flagship LLM APIs…</b></summary>\n\n"
            "| Provider | What's Free | Limits | Sign-up | OpenAI | Anthropic | Sample Models |\n"
            "|---|---|---|---|---|---|---|\n"
            + "\n".join(llm_row(p) for p in perm_rest)
            + "\n\n</details>\n"
        )

    renew_more = ""
    if renew_rest:
        renew_more = (
            f"\n<details>\n<summary><b>Show {len(renew_rest)} more renewable & trial flagship gateways…</b></summary>\n\n"
            "| Provider | What's Free | Limits | Sign-up | OpenAI | Anthropic | Sample Models |\n"
            "|---|---|---|---|---|---|---|\n"
            + "\n".join(llm_row(p) for p in renew_rest)
            + "\n\n</details>\n"
        )

    return f"""<div align="center">

{first_screen("en")}

<sub>The router dashboard, its tools, the website and the phone version. The numbers on the limits screen are demo data.</sub>

<sub>▶ <a href="https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/"><b>Live Website</b></a> &nbsp;·&nbsp; <a href="https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/iishkorouter-demo-en.mp4"><b>🎬 Film with sound (29 s)</b></a> &nbsp;·&nbsp; <a href="https://t.me/iishkoai"><b>✨ @iishkoai (All Free in TG)</b></a> &nbsp;·&nbsp; <a href="iishkorouter/README.md"><b>⚡ iishkoRouter v4.1</b></a> &nbsp;·&nbsp; <a href="TOP-FOR-ABUZ.md"><b>🏆 Top for Abuz 2.0</b></a> &nbsp;·&nbsp; <a href="https://t.me/Iishkorouterbot"><b>🤖 @Iishkorouterbot</b></a></sub>

<a href="https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/">
  <img alt="iishkoRouter v4.1 & Awesome Free AI APIs by иишко (@AlStack): {n_total:,} free APIs, {n_keyless_direct} direct 200-OK keyless APIs, 6 live keyless LLM gateways. In the film a request rides a metro line past a gateway that refuses to one that answers" src="assets/film-en.gif" width="100%">
</a>

<br/><br/>

[![Stars](https://img.shields.io/github/stars/{REPO_SLUG}?style=flat-square&logo=github&labelColor=09090B&color=27272A)]({REPO_URL}/stargazers)
[![Catalog](https://img.shields.io/badge/catalog_entries-{n_total:,}-09090B?style=flat-square&labelColor=18181B)](#-9-departments--full-directory)
[![No Card](https://img.shields.io/badge/no_card-{n_nocard:,}-09090B?style=flat-square&labelColor=18181B)](providers/no-card.md)
[![Direct 200-OK Keyless APIs](https://img.shields.io/badge/direct_200_keyless_APIs-{n_keyless_direct:,}-09090B?style=flat-square&labelColor=18181B)](VERIFICATION.md#brutally-honest-keyless-breakdown-no-hype-real-probes)
[![iishkoRouter v4.1](https://img.shields.io/badge/iishkoRouter-v4.1_(6_live_keyless_·_16_IDEs)-2563EB?style=flat-square&labelColor=09090B)](iishkorouter/README.md)
[![Photo & Media](https://img.shields.io/badge/photo_%26_media-{n_media:,}-09090B?style=flat-square&labelColor=18181B)](departments/04-multimodal-media/README.md)
[![Parsing & SERP](https://img.shields.io/badge/parsing_%26_SERP-{n_parsing:,}-09090B?style=flat-square&labelColor=18181B)](departments/02-parsing-scraping-search/README.md)
[![Claude Code](https://img.shields.io/badge/Claude_Code-{n_anth}-09090B?style=flat-square&labelColor=18181B)](providers/anthropic-compatible.md)
[![Auto-Audit](https://img.shields.io/github/actions/workflow/status/{REPO_SLUG}/checks.yml?branch=main&style=flat-square&label=CI_%26_audit&labelColor=09090B&color=27272A&logo=github)]({REPO_URL}/actions/workflows/checks.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-09090B?style=flat-square&labelColor=18181B)](LICENSE)

<br/>

[![Free AI Bot @iishkoai](https://img.shields.io/badge/All_Models_Free-@iishkoai-2563EB?style=for-the-badge&logo=telegram&logoColor=white)](https://t.me/iishkoai)
[![Live Web Explorer](https://img.shields.io/badge/Live_Website-{n_total:,}_APIs-FFFFFF?style=for-the-badge&logo=vercel&logoColor=09090B)](https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/)
[![Telegram Bot @Iishkorouterbot](https://img.shields.io/badge/Helper_Bot-@Iishkorouterbot-09090B?style=for-the-badge&logo=telegram&logoColor=white)](https://t.me/Iishkorouterbot)
[![Telegram @AlStack](https://img.shields.io/badge/Channel-@AlStack_(иишко)-18181B?style=for-the-badge&logo=telegram&logoColor=white)](https://t.me/AlStack)
[![Русская версия](https://img.shields.io/badge/Русская_версия-README.ru.md-27272A?style=for-the-badge)](README.ru.md)

<br/>

**[✨ @iishkoai (Free Bot)](https://t.me/iishkoai)** &nbsp;·&nbsp;
**[⚡ iishkoRouter v4.1 (16 Auto-Configs)](iishkorouter/README.md)** &nbsp;·&nbsp;
**[🏆 Top for Abuz 2.0](TOP-FOR-ABUZ.md)** &nbsp;·&nbsp;
**[🔓 Uncensored Hub](guides/uncensored-free-models.md)** &nbsp;·&nbsp;
**[🔌 MCP Server](mcp_server/README.md)** &nbsp;·&nbsp;
**[🧠 Live Website](https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/)** &nbsp;·&nbsp;
**[📡 24h Live Status](STATUS.md)** &nbsp;·&nbsp;
**[✅ Honest Audit](VERIFICATION.md)**

<sub>⭐ Star this repo if it cuts your API &amp; cloud bills to $0 · Curated &amp; truth-audited daily by <a href="https://t.me/AlStack"><b>иишко (@AlStack)</b></a></sub>

</div>

---

## ⚡ Connect Claude Code / Cursor / Codex in 1 Minute — Automatic Free-Tier Failover (`iishkoRouter v4.1`)

When a free tier hits its rate limit, **`iishkoRouter v4.1`** automatically rotates to the next healthy key or provider on `http://127.0.0.1:20128`.

- **Honest live numbers (same snapshot, see [`VERIFICATION.md`](VERIFICATION.md)):** **`6` live-verified zero-key LLM chat gateways** ready immediately in `auto/keyless` + **`270+` BYOK API-compatible presets** (bring your own free keys for Groq, OpenRouter, NVIDIA NIM, Google AI Studio, Cerebras, Mistral) + **`{n_total:,}` catalog entries** across 9 departments (**`{n_keyless_direct}` direct `200 OK` keyless HTTP APIs**, plus `{n_keyless - n_keyless_direct:,}` zero-signup web tools, REST prefixes, and self-hosted OSS repos).
- **Zero setup option:** use **`@iishkoai`** directly in Telegram.

| How you want to use it | Instant command / link |
|---|---|
| **✨ Zero Setup: Free Bot [`@iishkoai`](https://t.me/iishkoai)** | **[t.me/iishkoai](https://t.me/iishkoai)** — aggregates free API pools automatically inside Telegram: **Claude Opus 5.6, GPT-6.3 Astra, Gemini 4 Carbon, DeepSeek V4.1 Pro, Grok 4.7**, image generation & live web search for **$0** (no keys, no server) |
| **⚡ Self-Hosted Gateway (`iishkoRouter` v4.1)** | `docker compose -f iishkorouter/docker-compose.yml up -d` (or `iishkorouter start --open && iishkorouter setup --all`) — **5 streaming protocols** (`OpenAI`, `Anthropic` with prompt caching & vision, `Codex /v1/responses`, `Gemini`, `MCP`), **16-IDE/CLI 1-Click Auto-Config with `.iishko.bak` backups & rollback**, **3-step Quickstart + collapsed `Advanced` drawer**, **6 live `200 OK` keyless gateways + BYOK multi-key rotation**, empirical 24h stability ranking, localhost-locked CORS/anti-CSRF/SSRF guards & offline CI tests ([docs](iishkorouter/README.md)) |
| **🏆 Top for Abuz 2.0 (S/A-Tier)** | **[`TOP-FOR-ABUZ.md`](TOP-FOR-ABUZ.md)** — ranked leaderboard across all categories by `Abuz Score (0–100)`; sites that answer the robot with `403` are left out |
| **🔓 Uncensored & Abliterated Models (`$0`)** | **[`guides/uncensored-free-models.md`](guides/uncensored-free-models.md)** + dedicated **Uncensored tab** (`auto/uncensored`: Venice 1.2, DeepSeek V4.1 Raw, GLM-5.4 Heretic, Dolphin Venice, Hermes 4 405B + Ollama) |
| **🔌 Connect Any AI Agent via MCP** | `claude mcp add iishko-abuz -- python3 mcp_server/iishko_mcp.py` — stdio + HTTP MCP exposing `recommend_stack`, `build_starter_pack`, `find_abuz`, `live_validate_api`, & `list_hf_spaces` ([docs](mcp_server/README.md)) |
| **🤖 24/7 Repo Helper Bot (`@Iishkorouterbot`)** | **[t.me/Iishkorouterbot](https://t.me/Iishkorouterbot)** — `/tools` hub, `/verify` 7-layer forensic probe (OpenAI + Anthropic), `/fraud` A vs B check, `/pack` 2027 flagship packs, `/arena` live `$0` battle, `/keyless` live ping monitor, `/config` 16 IDE auto-configs, `/curl` parser, `/match`, `/alerts` |
| **🌐 Flagship Web Explorer & Model Index** | **[7shdcd77cb-ship-it.github.io/awesome-free-ai-apis](https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/)** — search {n_total:,} APIs and the model index with live RPM/RPD limits and Abuz Score |
| **📦 Machine-Readable Data** | [`llms.txt`](llms.txt) &nbsp;·&nbsp; [`.mcp.json`](.mcp.json) &nbsp;·&nbsp; [`data/models_index.json`](data/models_index.json) &nbsp;·&nbsp; [`data/catalog.json`](data/catalog.json) &nbsp;·&nbsp; [`iishkorouter/presets.json`](iishkorouter/presets.json) |

## 📸 More Screenshots

{gallery("en")}
<details>
<summary><b>🖥️ The dashboard in motion and the model authenticity check</b></summary>

<img alt="iishkoRouter dashboard: a metro map where combos are lines and gateways are stations. The preview shows demo traffic" src="assets/iishkorouter-preview.gif" width="100%">
<br/><br/>
<img alt="iishkoRouter v4.1 — 7-Layer Forensic Authenticity Checker" src="docs/v35_authprobe.png" width="100%">

</details>

---

## 🧭 Pick Your Stack

| What you need right now | Start here | Top picks inside |
|---|---|---|
| 🧠 **Free LLM API (OpenAI / Claude Code)** | [LLM Dept ({len(by_dept['01-llm-inference'])})](departments/01-llm-inference/README.md) · [Claude Code Guide](guides/claude-code-with-free-models.md) | Opper (1,215 models), SilvR (`$3.50/day`), OpenRouter `:free`, Groq, Google AI Studio, Z.AI |
| 🎨 **Free Photo, Video, Voice, Music & 3D Gen** | [Photo & Media Guide](guides/free-photo-and-media-gen.md) · [Media Dept ({n_media})](departments/04-multimodal-media/README.md) | Qwen-Image, Raphael AI (FLUX), Veida AI, PixelAPI, WithoutBG, NoBG, Photopea, HeyGen, Deepgram `$200` |
| 🔎 **Free Web Scraping, SERP, OCR & Proxies** | [Parsing Playbook](guides/parsing-and-scraping-stack.md) · [Parsing Dept ({n_parsing})](departments/02-parsing-scraping-search/README.md) | Keenable (100K/mo), FreeSERP, url2md, Crawl4AI, ScrapingAnt, TextIn OCR, StructOCR, IPinfo Lite |
| 🧑‍💻 **Autonomous AI Coworkers (`$100` No Card)** | [AI Coworkers Guide](guides/autonomous-ai-coworkers.md) · [Agents Dept ({n_agents})](departments/03-coding-agents-ide/README.md) | Viktor (`$100`), Dash (`$100`), Appy.AI (`$100`), Tray.ai (`$100`), Siteglade (3 Cloud PCs) |
| 🖥️ **Free Sandboxes, Linux VPS & GPUs** | [Compute Dept ({len(by_dept['05-compute-vps-sandboxes'])})](departments/05-compute-vps-sandboxes/README.md) | Vercel Sandbox, Docker Sandboxes (`$50`), WarpBuild (`$50`), Momentic (`$50/mo`), Oracle Free, Kaggle 30h GPU |
| 🛠️ **Free Analytics, Forms, PDF, Icons, DBs & MCP** | [Backend & Utils Dept ({len(by_dept['07-backend-data-infra'])})](departments/07-backend-data-infra/README.md) | Cloudflare D1, Remote MCPs (Cloudflare/Notion/MS Learn), Descope, PropelAuth, Clarity, Tally, BentoPDF |
| 🌍 **Keyless Finance, OSINT, Science & Gov Data** | [Public Data Dept ({len(by_dept['08-public-data-osint-finance'])})](departments/08-public-data-osint-finance/README.md) | DBnomics (800M), GoPlus, RugCheck, Ransomware.live, CVE.org, Envio HyperSync, DefiLlama, NASA |
| 🏛️ **No-Card Credit Bundles & Startup/OSS Grants** | [Grants Dept ({len(by_dept['06-cloud-credits-and-grants'])})](departments/06-cloud-credits-and-grants/README.md) | Wafer (`$10K`), Router by Ramp (`$500`), Intercom, Framer, Prototype Fund (`€47.5K`), Bpifrance (`€600K`) |
| 🔓 **100% Local AI & Self-Hosted OSS** | [Local & OSS Dept ({len(by_dept['09-local-and-selfhosted-oss'])})](departments/09-local-and-selfhosted-oss/README.md) | `iishkoRouter`, Strata, Paperclip, World Monitor, MemPalace, Obscura, PageIndex, Open WebUI, Scrapling |

---

## 📂 9 Departments — Full Directory ({n_total:,} Live Entries)

Every department lives in its own folder under `departments/` with focused sub-catalogs and a matching JSON slice in `data/by_department/`.

| Department | Live | No Card | Keyless | Sub-Catalogs |
|---|---:|---:|---:|---|
{chr(10).join(dept_rows)}

---

## 🔑 Top Flagship LLM APIs

### Keyless & Permanent Free (Top 10 of {len(perm_keyless)})

| Provider | What's Free | Limits | Sign-up | OpenAI | Anthropic | Sample Models |
|---|---|---|---|---|---|---|
{chr(10).join(llm_row(p) for p in perm_top)}
{perm_more}
### Renewable Credits & Multi-Model Gateways (Top 10 of {len(renew_trial)})

| Provider | What's Free | Limits | Sign-up | OpenAI | Anthropic | Sample Models |
|---|---|---|---|---|---|---|
{chr(10).join(llm_row(p) for p in renew_top)}
{renew_more}
<sub>Browse the full **Abuz Score (0–100)** podium in [`TOP-FOR-ABUZ.md`](TOP-FOR-ABUZ.md), all **{n_flag} flagship setup cards** in [`providers/README.md`](providers/README.md), or all **{len(by_dept['01-llm-inference'])} LLM APIs** in [`departments/01-llm-inference/`](departments/01-llm-inference/README.md).</sub>

---

## 🤖 Free Models in Claude Code

```bash
# Option A: 1-command auto-setup through our local iishkoRouter (with 429 failover + Token Forge)
python3 iishkorouter/cli.py setup claude

# Option B: Direct native Anthropic-compatible endpoint
export ANTHROPIC_BASE_URL="https://api.z.ai/api/anthropic"
export ANTHROPIC_AUTH_TOKEN="your-free-key"
export ANTHROPIC_MODEL="glm-4.7-flash"
claude
```

<details>
<summary><b>Show Top {len(anth_rows)} native Anthropic-compatible endpoints (out of {n_anth} total)…</b></summary>

| Provider | `ANTHROPIC_BASE_URL` | Free Allowance |
|---|---|---|
{chr(10).join(anth_rows)}

Full setup including `iishkoRouter`, LiteLLM bridge, OSS grants & offline mode: **[guides/claude-code-with-free-models.md](guides/claude-code-with-free-models.md)**.

</details>

---

## ✅ Daily Automated Deep Truth Validator v2 (Honest `403`/`401` Scoring)

Once a day a robot opens every link. It sees whether a site and its API answer, not whether the free tier still works:
- **Dual-Layer Deep Prober (`scripts/truth_audit.py`):** Tests **both** landing `url` AND direct `api_base` (detecting real `200 OK JSON` vs `403` Cloudflare WAF vs `401` fake-keyless traps vs parked domains vs sunset notices vs QQ/Linux.do-locked relays).
- **Deterministic `Abuz Score (0–100)` (`S/A/B/C/D`):** Stamped into `data/catalog.json` & `data/models_index.json` daily at `04:00 UTC` via GitHub Actions ([`.github/workflows/checks.yml`](.github/workflows/checks.yml)). Automatically builds **[`TOP-FOR-ABUZ.md`](TOP-FOR-ABUZ.md)** (strictly zero `403`s), quarantines dead links to **[`changelog/graveyard.md`](changelog/graveyard.md)** (`{n_grave}` tracked), and writes the full honest breakdown to **[`VERIFICATION.md`](VERIFICATION.md)**.
- **Check Any Single URL Anytime:** `python3 scripts/truth_audit.py --single https://example.com` or send any URL to **`@Iishkorouterbot`**.

---

## 📚 Guides & Runnable Code

| Guide / Tool | What You Get |
|---|---|
| [🏆 Top for Abuz 2.0](TOP-FOR-ABUZ.md) | S/A-tier highest-scoring APIs across every category |
| [⚡ iishkoRouter v4.1](iishkorouter/README.md) | Self-hosted `$0` AI gateway: 1-line installer, ready combos, token saver, MCP server & dashboard |
| [🌐 Forums, Live HF Spaces & Free TG Bots](guides/forums-tg-bots-and-hf-spaces.md) | 35 `RUNNING` zero-auth HuggingFace Spaces (`gradio_client`), 22 live AI TG bots & NodeSeek/HN gems |
| [🚀 Quickstart](guides/quickstart.md) | First free API call in 2 minutes (curl, Python, Node.js) |
| [🎨 Free Photo, Video, Audio & 3D Gen](guides/free-photo-and-media-gen.md) | Zero-card FLUX/Qwen-Image gen, 4K upscalers, bg-remove, SVG, video, voice & 3D |
| [🔎 Parsing & Scraping Playbook](guides/parsing-and-scraping-stack.md) | 5-layer `$0` search, anti-bot scraping, OCR, social & proxy architecture |
| [🧑‍💻 Autonomous AI Coworkers (Viktor-Style)](guides/autonomous-ai-coworkers.md) | `$100` no-card credit bundles & cloud-computer AI employees |
| [🤖 Claude Code with Free Models](guides/claude-code-with-free-models.md) | Native `/v1/messages` endpoints, `iishkoRouter` bridge & official grants |
| [🛠️ Coding Tools Setup](guides/coding-tools.md) | Ready configs for OpenCode, Cline, Cursor, Codex CLI & Aider |
| [🔁 Failover & Rate Limits](guides/failover-and-rate-limits.md) | Multi-layer rotation strategy to eliminate HTTP 429 stalls |
| [🧭 Choosing a Provider](guides/choosing-a-provider.md) | Decision matrix by speed, context, GDPR, RAG, sandboxes & grants |
| [🔒 Privacy & Commercial Use](guides/privacy-and-commercial-use.md) | Prompt logging, ZDR switches & safe-use rules |
| [🧪 Examples & CLI Finder](examples/README.md) | `scripts/find.py`, `failover_router.py`, `free_web_scraper.py`, `keyless.sh`, LiteLLM YAML |
| [❓ FAQ](guides/faq.md) | Verification rules, 429/403 fixes & `llms.txt` agent usage |

---

## 🖤 Community & Daily Drops — иишко (@AlStack)

| Channel / Bot | What You Get |
|---|---|
| **[иишко (@AlStack)](https://t.me/AlStack)** | Daily hand-verified free AI APIs, photo/video tools, parsing stacks, sandboxes & zero-card credit drops |
| **[@Iishkorouterbot](https://t.me/Iishkorouterbot)** | 24/7 helper bot for this repo: Top for Abuz 2.0, model/quota search, live URL validator & 1-tap router configs |
| **[@iishkoai](https://t.me/iishkoai)** | Unified AI bot & free API aggregator for top frontier models |
| **[Community Chat](https://t.me/+h3Su0z0zl-M3NWNi)** | Live gateway status checks, fresh finds & builder discussions |

---

<div align="center">

<sub>Licensed under <a href="LICENSE">MIT</a> · <a href="CONTRIBUTING.md">Contribute</a> · <a href="DISCLAIMER.md">Disclaimer</a> · Maintained by <a href="https://t.me/AlStack">иишко (@AlStack)</a> · Verified <code>{verified_at}</code></sub>

</div>
"""


def build_readme_ru(providers: list[dict[str, Any]], graveyard: list[dict[str, str]], verified_at: str, by_dept: dict[str, list[dict[str, Any]]]) -> str:
    n_total = len(providers)
    n_nocard = sum(not p.get("card_required", False) for p in providers)
    n_keyless = sum(p.get("signup") == "no_account" for p in providers)
    n_keyless_direct = sum(
        p.get("signup") == "no_account"
        and p.get("department") != "09-local-and-selfhosted-oss"
        and p.get("api_probe_status") in ("api_200_json", "api_200")
        for p in providers
    )
    n_anth = sum(bool(p.get("anthropic_compatible")) for p in providers)
    n_parsing = len(by_dept.get("02-parsing-scraping-search", []))
    n_media = len(by_dept.get("04-multimodal-media", []))
    n_agents = len(by_dept.get("03-coding-agents-ide", []))
    n_flag = sum(bool(p.get("flagship")) for p in providers)
    n_grave = len(graveyard)

    flag_llms = sorted((p for p in providers if p.get("flagship") and p["department"] == "01-llm-inference"), key=top_order)
    perm_keyless = [p for p in flag_llms if p["tier"] in ("keyless", "permanent")]
    renew_trial = [p for p in flag_llms if p["tier"] in ("renewable", "trial")]

    def llm_row_ru(p: dict[str, Any]) -> str:
        oai = "✅" if p.get("openai_compatible") else "—"
        anth = "✅" if p.get("anthropic_compatible") else "—"
        offer = p.get("free_offer_ru") or p["free_offer"]
        return (
            f"| **[{esc(p['name'])}](providers/{p['id']}.md)** | {clip(offer, 115)} | "
            f"{clip(p.get('limits') or '—', 72)} | {SIGNUP_BADGE_RU.get(p['signup'], p['signup'])} | {oai} | {anth} |"
        )

    dept_rows = []
    for did, _, dt_ru, _, subs in DEPARTMENTS:
        ditems = by_dept.get(did, [])
        nc = sum(not x.get("card_required", False) for x in ditems)
        kl = sum(x.get("signup") == "no_account" for x in ditems)
        sub_links = " · ".join(f"[{st_ru.split(',')[0].strip()}](departments/{did}/{sid}.md)" for sid, _, st_ru, _ in subs)
        dept_rows.append(f"| **[{dt_ru}](departments/{did}/README.md)** | **{len(ditems):,}** | {nc:,} | {kl} | {sub_links} |")

    perm_top = perm_keyless[:10]
    perm_rest = perm_keyless[10:]
    renew_top = renew_trial[:10]
    renew_rest = renew_trial[10:]

    perm_more = ""
    if perm_rest:
        perm_more = (
            f"\n<details>\n<summary><b>Показать ещё {len(perm_rest)} постоянных и keyless LLM API…</b></summary>\n\n"
            "| Сервис | Что дают бесплатно | Лимиты | Вход | OpenAI | Anthropic |\n"
            "|---|---|---|---|---|---|\n"
            + "\n".join(llm_row_ru(p) for p in perm_rest)
            + "\n\n</details>\n"
        )

    renew_more = ""
    if renew_rest:
        renew_more = (
            f"\n<details>\n<summary><b>Показать ещё {len(renew_rest)} обновляемых шлюзов и триалов…</b></summary>\n\n"
            "| Сервис | Что дают бесплатно | Лимиты | Вход | OpenAI | Anthropic |\n"
            "|---|---|---|---|---|---|\n"
            + "\n".join(llm_row_ru(p) for p in renew_rest)
            + "\n\n</details>\n"
        )

    return f"""<div align="center">

{first_screen("ru")}

<sub>Панель роутера, инструменты, сайт каталога и версия для телефона. Цифры на экране лимитов тестовые.</sub>

<sub>▶ <a href="https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/"><b>Открыть сайт</b></a> &nbsp;·&nbsp; <a href="https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/iishkorouter-demo.mp4"><b>🎬 Ролик со звуком (29 с)</b></a> &nbsp;·&nbsp; <a href="https://t.me/iishkoai"><b>✨ @iishkoai (всё бесплатно в TG)</b></a> &nbsp;·&nbsp; <a href="iishkorouter/README.md"><b>⚡ iishkoRouter v4.1</b></a> &nbsp;·&nbsp; <a href="TOP-FOR-ABUZ.md"><b>🏆 Топ для абуза 2.0</b></a> &nbsp;·&nbsp; <a href="https://t.me/Iishkorouterbot"><b>🤖 @Iishkorouterbot</b></a></sub>

<a href="https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/">
  <img alt="iishkoRouter v4.1 и Awesome Free AI APIs от иишко (@AlStack): авто-фоллбек бесплатных AI API для Claude Code, Cursor и Codex. В ролике запрос едет по линии метро мимо шлюза, который отказал, к тому, который ответил" src="assets/film-ru.gif" width="100%">
</a>

<br/><br/>

[![Stars](https://img.shields.io/github/stars/{REPO_SLUG}?style=flat-square&logo=github&labelColor=09090B&color=27272A)]({REPO_URL}/stargazers)
[![Catalog](https://img.shields.io/badge/в_каталоге-{n_total:,}-09090B?style=flat-square&labelColor=18181B)](#-9-отделов--полный-каталог)
[![No Card](https://img.shields.io/badge/без_карты-{n_nocard:,}-09090B?style=flat-square&labelColor=18181B)](providers/no-card.md)
[![Direct 200-OK Keyless](https://img.shields.io/badge/прямых_200_keyless_API-{n_keyless_direct:,}-09090B?style=flat-square&labelColor=18181B)](VERIFICATION.md#brutally-honest-keyless-breakdown-no-hype-real-probes)
[![iishkoRouter v4.1](https://img.shields.io/badge/iishkoRouter-v4.1_(6_live_keyless_·_16_IDE)-2563EB?style=flat-square&labelColor=09090B)](iishkorouter/README.md)
[![Photo & Media](https://img.shields.io/badge/фото_и_медиа-{n_media:,}-09090B?style=flat-square&labelColor=18181B)](departments/04-multimodal-media/README.md)
[![Parsing](https://img.shields.io/badge/парсинг_и_SERP-{n_parsing:,}-09090B?style=flat-square&labelColor=18181B)](departments/02-parsing-scraping-search/README.md)
[![Claude Code](https://img.shields.io/badge/Claude_Code-{n_anth}-09090B?style=flat-square&labelColor=18181B)](providers/anthropic-compatible.md)
[![Auto-Audit](https://img.shields.io/github/actions/workflow/status/{REPO_SLUG}/checks.yml?branch=main&style=flat-square&label=CI_и_аудит&labelColor=09090B&color=27272A&logo=github)]({REPO_URL}/actions/workflows/checks.yml)

<br/>

[![Бесплатный бот @iishkoai](https://img.shields.io/badge/Все_модели_бесплатно-@iishkoai-2563EB?style=for-the-badge&logo=telegram&logoColor=white)](https://t.me/iishkoai)
[![Живой сайт и поиск](https://img.shields.io/badge/Сайт_и_поиск-{n_total:,}_API-FFFFFF?style=for-the-badge&logo=vercel&logoColor=09090B)](https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/)
[![Бот @Iishkorouterbot](https://img.shields.io/badge/Бот_помощник-@Iishkorouterbot-09090B?style=for-the-badge&logo=telegram&logoColor=white)](https://t.me/Iishkorouterbot)
[![Канал @AlStack](https://img.shields.io/badge/Канал-@AlStack_(иишко)-18181B?style=for-the-badge&logo=telegram&logoColor=white)](https://t.me/AlStack)
[![English Version](https://img.shields.io/badge/English_Version-README.md-27272A?style=for-the-badge)](README.md)

<br/>

**[✨ @iishkoai (всё бесплатно)](https://t.me/iishkoai)** &nbsp;·&nbsp;
**[⚡ iishkoRouter v4.1 (16 IDE в 1 клик)](iishkorouter/README.md)** &nbsp;·&nbsp;
**[🏆 Топ для абуза 2.0](TOP-FOR-ABUZ.md)** &nbsp;·&nbsp;
**[🔓 Модели без цензуры](guides/uncensored-free-models.md)** &nbsp;·&nbsp;
**[🔌 MCP-сервер](mcp_server/README.md)** &nbsp;·&nbsp;
**[🧠 Сайт и поиск](https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/)** &nbsp;·&nbsp;
**[📡 Статус 24ч](STATUS.md)** &nbsp;·&nbsp;
**[✅ Честный аудит](VERIFICATION.md)**

<sub>⭐ Поставь звезду репозиторию, если база экономит тебе деньги на API и серверах · Собрано и проверяется каждый день командой <a href="https://t.me/AlStack"><b>иишко (@AlStack)</b></a></sub>

</div>

---

## ⚡ Подключи Claude Code / Cursor / Codex за 1 минуту — авто-фоллбек по бесплатным API (`iishkoRouter v4.1`)

Когда бесплатный лимит у одного провайдера заканчивается, **`iishkoRouter v4.1`** автоматически переключает запрос на следующего живого провайдера или ключ на `http://127.0.0.1:20128`.

- **Честные цифры с одного снимка (подробно в [`VERIFICATION.md`](VERIFICATION.md)):** **`6` живых проверенных keyless LLM-шлюзов** работают сразу в `auto/keyless` + **`270+` BYOK-пресетов** под ваши бесплатные ключи (Groq, OpenRouter, NVIDIA NIM, Google AI Studio, Cerebras, Mistral) + **`{n_total:,}` записей в каталоге** по 9 отделам (из них **`{n_keyless_direct}` прямых `200 OK` keyless HTTP API**, а остальные `{n_keyless - n_keyless_direct:,}` записей без регистрации — это веб-инструменты, REST-префиксы и self-hosted OSS-репозитории).
- **Вариант вообще без настройки:** всё собрано в Telegram-боте **`@iishkoai`**.

| Как пользоваться | Команда / ссылка |
|---|---|
| **✨ Без ключей и настройки: бот [`@iishkoai`](https://t.me/iishkoai)** | **[t.me/iishkoai](https://t.me/iishkoai)** — уже собрал бесплатные пулы в одном месте и раздаёт **Claude Opus 5.6, GPT-6.3 Astra, Gemini 4 Carbon, DeepSeek V4.1 Pro, Grok 4.7**, фото и веб-поиск **бесплатно в Telegram** |
| **⚡ Локальный шлюз (`iishkoRouter` v4.1)** | `docker compose -f iishkorouter/docker-compose.yml up -d` (или `iishkorouter start --open && iishkorouter setup --all`) — **5 стриминг-протоколов** (`OpenAI`, `Anthropic` с `cache_control` и Vision, `Codex /v1/responses`, `Gemini`, `MCP`), **автоконфиг 16 IDE/CLI в 1 клик с бэкапом `.iishko.bak`**, **3-шаговый старт + скрытое меню `Advanced`**, **6 живых `200 OK` keyless-шлюзов + ротация ваших BYOK-ключей**, эмпирический рейтинг по 24ч аптайму/TTFT, CORS/anti-CSRF/SSRF защита и офлайн-тесты в CI ([гайд](iishkorouter/README.md)) |
| **🏆 Топ для абуза 2.0 (S/A-тир без 403)** | **[`TOP-FOR-ABUZ.md`](TOP-FOR-ABUZ.md)** — плотный рейтинг лучших живых сервисов по оценке `Abuz Score (0–100)`, все `403`/WAF и `401` выкинуты из топа |
| **🔓 Модели без цензуры (`$0` + локально)** | **[`guides/uncensored-free-models.md`](guides/uncensored-free-models.md)** + отдельная вкладка **Без цензуры** (`auto/uncensored`: Venice 1.2, DeepSeek V4.1 Raw, GLM-5.4 Heretic, Dolphin Venice, Hermes 4 405B + Ollama) |
| **🔌 MCP-сервер для агентов (Claude Code / Cursor)** | `claude mcp add iishko-abuz -- python3 mcp_server/iishko_mcp.py` — агент сам подберёт `$0` стек (`recommend_stack`, `build_starter_pack`, `find_abuz`, `live_validate_api`, `list_hf_spaces`) ([гайд](mcp_server/README.md)) |
| **🤖 Telegram-бот помощник (`@Iishkorouterbot`)** | **[t.me/Iishkorouterbot](https://t.me/Iishkorouterbot)** — `/tools` центр инструментов, `/verify` 7-слойный forensic-чекер (OpenAI + Anthropic), `/fraud` детектор подмен A vs B, `/pack` флагманские паки 2027, `/arena` живой баттл `$0`, `/keyless` живой пинг-монитор, `/config` 16 автоконфигов IDE, `/curl` парсер, `/match`, `/alerts` |
| **🌐 Флагманский сайт, Инструменты и Поиск** | **[7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/#tools](https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/#tools)** — живые браузерные инструменты (конфиги IDE, cURL-парсер, Транслятор 4x, Firewall, Калькулятор экономии) + поиск по {n_total:,} API и 1 688 моделям |
| **📦 Для ИИ-агентов** | [`llms.txt`](llms.txt) &nbsp;·&nbsp; [`.mcp.json`](.mcp.json) &nbsp;·&nbsp; [`data/models_index.json`](data/models_index.json) &nbsp;·&nbsp; [`data/catalog.json`](data/catalog.json) &nbsp;·&nbsp; [`iishkorouter/presets.json`](iishkorouter/presets.json) |

## 📸 Ещё скриншоты

{gallery("ru")}
<details>
<summary><b>🖥️ Панель в движении и проверка модели на подделку</b></summary>

<img alt="Дашборд iishkoRouter: схема метро, где комбо это линии, а шлюзы это станции. Ответы шлюзов на записи тестовые" src="assets/iishkorouter-preview.gif" width="100%">
<br/><br/>
<img alt="iishkoRouter v4.1 — 7-слойный Forensic Чекер оригинальности" src="docs/v35_authprobe.png" width="100%">

</details>

---

## 🧭 Быстрый выбор под задачу

| Что нужно прямо сейчас | Куда идти | Топ-находки внутри |
|---|---|---|
| 🧠 **Бесплатный LLM API (OpenAI / Claude Code)** | [Отдел LLM ({len(by_dept['01-llm-inference'])})](departments/01-llm-inference/README.md) · [Гайд Claude Code](guides/claude-code-with-free-models.md) | Opper (1 215), SilvR (`$3.50/день`), OpenRouter `:free`, Groq, Google AI Studio, Z.AI |
| 🎨 **Фри фото-ген, видео, голос, музыка и 3D** | [Гайд по фото/медиа](guides/free-photo-and-media-gen.md) · [Отдел медиа ({n_media})](departments/04-multimodal-media/README.md) | Qwen-Image, Raphael AI (FLUX), Veida AI, PixelAPI, WithoutBG, NoBG, Photopea, HeyGen |
| 🔎 **Парсинг, SERP, OCR и прокси за `$0`** | [Гайд по парсингу](guides/parsing-and-scraping-stack.md) · [Отдел парсинга ({n_parsing})](departments/02-parsing-scraping-search/README.md) | Keenable (100K/мес), FreeSERP, url2md, Crawl4AI, ScrapingAnt, TextIn OCR, StructOCR |
| 🧑‍💻 **AI-сотрудники типа Viktor (`$100` без карты)** | [Гайд по AI-сотрудникам](guides/autonomous-ai-coworkers.md) · [Отдел агентов ({n_agents})](departments/03-coding-agents-ide/README.md) | Viktor (`$100`), Dash (`$100`), Appy.AI (`$100`), Tray.ai (`$100`), Siteglade (3 ПК) |
| 🖥️ **Бесплатные песочницы, Linux VPS и GPU** | [Отдел Compute ({len(by_dept['05-compute-vps-sandboxes'])})](departments/05-compute-vps-sandboxes/README.md) | Vercel Sandbox, Docker Sandboxes (`$50`), WarpBuild (`$50`), Momentic (`$50/мес`), Oracle Free |
| 🛠️ **Аналитика, формы, PDF, иконки, БД и MCP** | [Отдел Backend ({len(by_dept['07-backend-data-infra'])})](departments/07-backend-data-infra/README.md) | Cloudflare D1, Remote MCPs, Descope, PropelAuth, Clarity, Tally, BentoPDF, VERT.sh |
| 🌍 **Keyless финансы, OSINT, наука и госданные** | [Отдел данных ({len(by_dept['08-public-data-osint-finance'])})](departments/08-public-data-osint-finance/README.md) | DBnomics (800M), GoPlus, RugCheck, Ransomware.live, CVE.org, Envio HyperSync, DefiLlama |
| 🏛️ **Кредитные бандлы без карты и гранты** | [Отдел грантов ({len(by_dept['06-cloud-credits-and-grants'])})](departments/06-cloud-credits-and-grants/README.md) | Wafer (`$10K`), Router by Ramp (`$500`), Intercom, Framer, Prototype Fund, Bpifrance |
| 🔓 **Локальные движки и Self-Hosted OSS** | [Отдел OSS ({len(by_dept['09-local-and-selfhosted-oss'])})](departments/09-local-and-selfhosted-oss/README.md) | `iishkoRouter`, Strata, Paperclip, World Monitor, MemPalace, Obscura, PageIndex, Open WebUI |

---

## 📂 9 отделов — полный каталог ({n_total:,} проверенных записей)

| Отдел | Живых | Без карты | Keyless | Подразделы внутри папки |
|---|---:|---:|---:|---|
{chr(10).join(dept_rows)}

---

## 🔑 Топ флагманских LLM API

### Постоянные и Keyless (Топ-10 из {len(perm_keyless)})

| Сервис | Что дают бесплатно | Лимиты | Вход | OpenAI | Anthropic |
|---|---|---|---|---|---|
{chr(10).join(llm_row_ru(p) for p in perm_top)}
{perm_more}
### Обновляемые кредиты и шлюзы (Топ-10 из {len(renew_trial)})

| Сервис | Что дают бесплатно | Лимиты | Вход | OpenAI | Anthropic |
|---|---|---|---|---|---|
{chr(10).join(llm_row_ru(p) for p in renew_top)}
{renew_more}
<sub>Полный рейтинг по **`Abuz Score (0–100)`** лежит в [`TOP-FOR-ABUZ.md`](TOP-FOR-ABUZ.md), все **{n_flag} карточек флагманов** с примерами кода — в [`providers/README.md`](providers/README.md).</sub>

---

## 🤖 Бесплатные флагманы 2027 в Claude Code

```bash
# Вариант 1: Автонастройка за 1 клик через iishkoRouter v4.1 (авто-фоллбек по бесплатным API)
python3 iishkorouter/cli.py setup claude

# Вариант 2: Напрямую через локальный шлюз
export ANTHROPIC_BASE_URL="http://127.0.0.1:20128"
export ANTHROPIC_AUTH_TOKEN="iishko-local"
export ANTHROPIC_MODEL="auto/coding"
claude
```

Все `{n_anth}` провайдеров с нативным `/v1/messages`, мост через `iishkoRouter` / LiteLLM и официальные гранты: **[guides/claude-code-with-free-models.md](guides/claude-code-with-free-models.md)**.

---

## ✅ Ежедневный плотный анти-фейк валидатор v2

- **Двухслойный пробер (`scripts/truth_audit.py`):** вживую пробивает и сайт `url`, и реальный `api_base` — честно разделяет живой `200 OK JSON`, `403`/WAF, `401` (требует ключ), парковки, закрытые free-тарифы и QQ/Linux.do-ловушки.
- **Рейтинг `Abuz Score (0–100)` (`S/A/B/C/D`):** каждый день в `04:00 UTC` GitHub Actions ([`.github/workflows/checks.yml`](.github/workflows/checks.yml)) проставляет оценки, пересобирает **[`TOP-FOR-ABUZ.md`](TOP-FOR-ABUZ.md)** (строго без `403`), сносит дохляк на **[кладбище](changelog/graveyard.md)** (`{n_grave}` записей) и коммитит честный **[`VERIFICATION.md`](VERIFICATION.md)**.
- **Проверка любого сайта вручную:** `python3 scripts/truth_audit.py --single https://example.com` или отправь ссылку в **`@Iishkorouterbot`**.

---

## 🖤 Канал и экосистема иишко

- **[@iishkoai](https://t.me/iishkoai)** — наш бесплатный AI-агрегатор в Telegram: все эти бесплатные сервисы и флагманы 2027 (`Opus 5.6`, `GPT-6.3 Astra`, `Gemini 4 Carbon`, `DeepSeek V4.1 Pro`, `Grok 4.7`, фото и поиск) уже собраны и работают без ключей
- **[иишко (@AlStack)](https://t.me/AlStack)** — свежие бесплатные AI API, фото-гены, парсеры, кредиты без карт и рабочие связки каждый день
- **[@Iishkorouterbot](https://t.me/Iishkorouterbot)** — бот-помощник 24/7 для этого репо: Топ для абуза 2.0, поиск по моделям, валидатор URL и генератор конфигов
- **[Чат иишко](https://t.me/+h3Su0z0zl-M3NWNi)** — обсуждение шлюзов, баг-репорты и свежие находки
- **[@iishkoai](https://t.me/iishkoai)** — бот и единое бесплатное API к топовым моделям

<div align="center">

<sub>Проверено: <code>{verified_at}</code> · Лицензия: <a href="LICENSE">MIT</a> · <a href="CONTRIBUTING.md">Открыть PR</a> · <a href="README.md">English README</a></sub>

</div>
"""



def build_graveyard_md(graveyard: list[dict[str, str]], verified_at: str) -> str:
    lines = [
        "# 🪦 Free Tier Graveyard",
        "",
        "Free AI tiers die, shrink, or add card/QQ walls fast. We track ended and blocked offers honestly here — with live replacements — so the main catalog stays clean.",
        "",
        f"**{len(graveyard)} confirmed ended / blocked entries** · Last updated: `{verified_at}`",
        "",
        "[🏠 Home](../README.md) · [🇷🇺 Русская версия](../README.ru.md) · [🔑 Live Flagships](../providers/README.md)",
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


def build_llms_txt(providers: list[dict[str, Any]], verified_at: str, by_dept: dict[str, list[dict[str, Any]]]) -> str:
    lines = [
        "# Awesome Free AI & Dev APIs v2.0 (by иишко / @AlStack)",
        f"> {len(providers):,} live-verified free AI APIs, web scrapers, SERP, OCR, coding agents, sandboxes, free VPS/GPU, backend infra, public datasets, and OSS tools with deterministic Abuz Score (0-100) and self-hosted iishkoRouter v2.0 (verified {verified_at}).",
        "",
        "## Machine-Readable Data & Tools",
        "- Top for Abuz 2.0 leaderboard (S/A-tier): TOP-FOR-ABUZ.md",
        "- Self-hosted AI gateway & built-in MCP server: iishkorouter/README.md & iishkorouter/presets.json",
        "- Full JSON catalog (with abuz_score & api_probe_status): data/catalog.json",
        "- Model & Quota index: data/models_index.json",
        "- Flat CSV catalog: data/catalog.csv",
        "- Per-department JSON: data/by_department/<department>.json",
        "- Confirmed dead/blocked tiers: data/graveyard.json",
        "- 24/7 Telegram helper bot: https://t.me/Iishkorouterbot",
        "",
        "## 9 Departments",
    ]
    for did, dt_en, _, ddesc, subs in DEPARTMENTS:
        lines.append(f"- departments/{did}/README.md: {dt_en} ({len(by_dept.get(did, []))} entries) — {ddesc}")
        for sid, st_en, *_ in subs:
            lines.append(f"  - departments/{did}/{sid}.md: {st_en}")
    lines.extend(["", "## Top Flagship Free APIs"])
    for p in providers:
        if not p.get("flagship"):
            continue
        base = f" | base_url={p['api_base']}" if p.get("api_base") else ""
        anth = f" | anthropic_url={p['anthropic_base']}" if p.get("anthropic_base") else ""
        sc = f" | abuz_score={p['abuz_score']}/{p.get('abuz_grade', '')}" if p.get("abuz_score") is not None else ""
        lines.append(f"- {p['name']} ({p['url']}){base}{anth}{sc}: {p['free_offer']} [dept={p['department']}, card={p['card_required']}, signup={p['signup']}]")
    lines.append("")
    return "\n".join(lines)


def build_site_catalog(providers: list[dict[str, Any]], verified_at: str) -> str:
    """docs/catalog.min.json: what the cards, the search and the filters of the website need. Empty fields are left
    out and long texts are cut; the full entry is loaded from data/by_department/ when somebody opens a card."""
    short = {
        "id": "id", "name": "n", "department": "d", "tier": "t", "url": "u", "signup": "s", "card_required": "c",
        "openai_compatible": "o", "anthropic_compatible": "a", "abuz_score": "sc", "audit_status": "st", "api_probe_status": "pr", "latency_ms": "ms",
    }
    rows = []
    for p in providers:
        row = {k: p[f] for f, k in short.items() if p.get(f) and (f, p[f]) != ("audit_status", "verified")}
        row["f"] = (p.get("free_offer_ru") or p.get("free_offer") or "")[:170]
        if (p.get("limits") or "")[:60] != row["f"][:60]:
            row["l"] = (p.get("limits") or "")[:90]
        if (p.get("openai_compatible") or p.get("anthropic_compatible")) and p.get("api_base"):
            row["b"] = p["api_base"]
        if p.get("models_sample"):
            row["m"] = " ".join(p["models_sample"][:6])[:160]
        rows.append({k: v for k, v in row.items() if v})
    return json.dumps({"verified_at": verified_at, "providers": rows}, ensure_ascii=False, separators=(",", ":")) + "\n"


def main() -> None:
    catalog = json.loads((DATA_DIR / "catalog.json").read_text(encoding="utf-8"))
    grave_data = json.loads((DATA_DIR / "graveyard.json").read_text(encoding="utf-8"))
    providers: list[dict[str, Any]] = catalog["providers"]
    graveyard: list[dict[str, str]] = grave_data["entries"]
    verified_at = catalog["verified_at"]

    dept_map = {d[0]: d for d in DEPARTMENTS}
    by_dept: dict[str, list[dict[str, Any]]] = defaultdict(list)
    by_dept_sub: dict[str, dict[str, list[dict[str, Any]]]] = defaultdict(lambda: defaultdict(list))
    for p in providers:
        by_dept[p["department"]].append(p)
        by_dept_sub[p["department"]][p["subcat"]].append(p)

    # Remove legacy flat categories/ if present, rebuild clean departments/
    old_cats = ROOT / "categories"
    if old_cats.exists():
        shutil.rmtree(old_cats)
    if DEPT_DIR.exists():
        shutil.rmtree(DEPT_DIR)
    DEPT_DIR.mkdir(parents=True, exist_ok=True)

    by_dept_json_dir = DATA_DIR / "by_department"
    if by_dept_json_dir.exists():
        shutil.rmtree(by_dept_json_dir)
    by_dept_json_dir.mkdir(parents=True, exist_ok=True)

    sub_pages = 0
    for did, dt_en, dt_ru, ddesc, subs in DEPARTMENTS:
        ddir = DEPT_DIR / did
        ddir.mkdir(parents=True, exist_ok=True)
        (ddir / "README.md").write_text(build_dept_readme(did, dt_en, dt_ru, ddesc, subs, by_dept_sub[did], verified_at), encoding="utf-8")
        for sid, st_en, st_ru, sdesc in subs:
            sitems = by_dept_sub[did].get(sid, [])
            (ddir / f"{sid}.md").write_text(build_subcat_page(did, dt_en, sid, st_en, st_ru, sdesc, sitems, verified_at), encoding="utf-8")
            sub_pages += 1
        (by_dept_json_dir / f"{did}.json").write_text(
            json.dumps({"department": did, "verified_at": verified_at, "count": len(by_dept[did]), "providers": by_dept[did]}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    # Rebuild providers/
    if PROV_DIR.exists():
        shutil.rmtree(PROV_DIR)
    PROV_DIR.mkdir(parents=True, exist_ok=True)
    flagships = [p for p in providers if p.get("flagship")]
    for p in flagships:
        (PROV_DIR / f"{p['id']}.md").write_text(build_provider_page(p, dept_map), encoding="utf-8")

    (PROV_DIR / "README.md").write_text(
        build_provider_index("🔑 Flagship Free AI & Parsing Providers", "Hand-audited flagship LLM gateways, keyless APIs, web search/OCR platforms, coding agents & major grants.", flagships, verified_at),
        encoding="utf-8",
    )
    (PROV_DIR / "no-card.md").write_text(
        build_provider_index("💳 No-Credit-Card Providers (Top 400)", f"Top 400 live-verified no-card providers out of {sum(not p.get('card_required', False) for p in providers):,} total (browse full lists in `departments/`).", [p for p in providers if not p.get("card_required", False)][:400], verified_at),
        encoding="utf-8",
    )
    (PROV_DIR / "keyless.md").write_text(
        build_provider_index("🔓 Keyless & Zero-Signup Free APIs", "Live endpoints and tools usable immediately with zero account registration.", [p for p in providers if p.get("signup") == "no_account"], verified_at),
        encoding="utf-8",
    )
    (PROV_DIR / "anthropic-compatible.md").write_text(
        build_provider_index("🤖 Native Anthropic-Compatible Providers (Claude Code Ready)", "Free endpoints speaking the Anthropic Messages API (`/v1/messages`) natively.", [p for p in providers if p.get("anthropic_compatible")], verified_at),
        encoding="utf-8",
    )
    (PROV_DIR / "permanent-free.md").write_text(
        build_provider_index("🟢 Permanent Free & Keyless Tiers", "Ongoing free APIs and platforms whose quotas reset rather than expiring after a one-time trial.", [p for p in providers if p.get("tier") in ("permanent", "keyless")][:400], verified_at),
        encoding="utf-8",
    )

    # Graveyard & Changelog
    CL_DIR.mkdir(parents=True, exist_ok=True)
    (CL_DIR / "graveyard.md").write_text(build_graveyard_md(graveyard, verified_at), encoding="utf-8")
    (ROOT / "CHANGELOG.md").write_text(
        f"# Changelog\n\n{UNRELEASED}## v4.1.0 — Code-Review Hardening, Honest Tooling & Removal of Potemkin Stubs — 2027-01-02\n\n"
        f"- **Fixed Bulk Key Checker Crash, SSRF Bypass & Raw Key Echo (`iishkorouter/server.py`, `v36_tools.py`):** Replaced the non-existent `e.set_provider_keys` call with append-safe multi-key merge via `save_provider_config`, stripped `key_raw` from HTTP JSON responses, enforced `validate_external_url` on `URL | key` lines, and disabled redirects (`follow_redirects=False`).\n"
        f"- **Fixed Eval Matrix `/regex/` Matching (`iishkorouter/server.py`):** Added proper `/pattern/flags` delimiter stripping and `re.error` handling so regex expectations like `/^323$/` and `/hello/i` actually work.\n"
        f"- **Fixed Guardrails PII False Positives & Multimodal List Bypass (`iishkorouter/v34_tools.py`):** Changed `redact_pii` default to `False` (keeping `redact_secrets=True`), added Luhn checksum verification + timestamp exclusion for card redaction, tightened phone regex so IPv4/versions are untouched, and added full scrubbing for `list`-format content blocks (`text` + `tool_result`) used by Claude Code & Cursor.\n"
        f"- **Fixed 7-Layer Forensic Canary Bypass & Dynamic Trace (`iishkorouter/v34_tools.py`):** Removed the `or bool(p_sys_txt)` bypass so Layer 6 strictly requires `CANARY_7749` without `OVERRIDDEN`, randomized the Layer 5 Python closure seed per run, and handled `429` cleanly.\n"
        f"- **Recursive JSON Schema Validator & Honest Metrics (`iishkorouter/v36_tools.py`):** Upgraded JSON Schema checking to recursively validate nested `object`, `array`/`items`, `enum`, `const`, `anyOf`/`oneOf`, `minLength`/`maxLength`, `minimum`/`maximum`; removed the cosmetic `* 1.45` boost from `compute_cosine_ranking` and labeled both TF-IDF debugger (non-neural) and token estimator (char/script heuristic) honestly.\n"
        f"- **Removed Potemkin Stubs & Unified `VERSION = \"4.1.0\"` (`version.py`, `features.py`, `dashboard.html`):** Removed the 24 non-OpenAI `WEB_COOKIE_PROVIDERS` entries, deleted the `iishkorouter-blood/` echo stub, removed `engine.py` internals from UI copy, unified all version strings through `iishkorouter/version.py`, and slimmed `.git` history from 187 MB down to ~8 MB.\n"
        f"- **Honest Audit, Aligned Metrics & 3-Step Dashboard UX (`scripts/truth_audit.py`, `scripts/build.py`, `dashboard.html`, `docs/index.html`):** Reclassified HTTP `401`/`405`/`406` from `verified` to `api_gated` (never counted as Clean HTTP 2xx), added negation-aware `_has_positive_unlimited` (`\"безлимита нет\"` / `\"no unlimited\"` get `+0`), synced README/site/audit counts (`6` live keyless LLM chat gateways, `281` direct 200-OK keyless APIs, `4,491` catalog entries), simplified the landing screen to a 3-step Quickstart (`Connect IDE` → `Pick Model` → `Test Connection`) with all 25 power tools tucked inside a collapsed `Advanced` drawer.\n"
        f"- **Public 24h Live Uptime/TTFT Monitor, Empirical Ranking, Forensic Calibration & Standalone Export (`scripts/live_status.py`, `STATUS.md`, `docs/status.json`, `scripts/calibrate_forensic.py`, `iishkorouter/FORENSIC_CALIBRATION.md`, `scripts/export_standalone_router.sh`):** Added hourly GitHub Actions live streaming probes (`live_status.yml`) measuring real 24h uptime, TTFT, and `tok/s`; wired `IishkoRouterEngine.effective_reliability()` so routing ranks by real runtime + 24h stability rather than static copy; labeled Forensic Probe honestly as an `Experimental Heuristic` with a reproducible FPR/TPR calibration report; decoupled `mcp_server.py` from monorepo imports and added a 1-command ~1.4 MB standalone repository exporter (`33` offline CI tests).\n\n"
        f"## v4.0.0 — Production Security Hardening, Zero-Leak SQLite, Encrypted Key Store, Vision & Prompt Caching\n\n"
        f"- **Zero-Leak SQLite & Pre-emptive Rate-Limit Cooldown (`iishkorouter/security.py`, `engine.py`, `features.py`, `token_compactor.py`):** Replaced all 32 raw `with sqlite3.connect()` contexts with guaranteed-closing `db_conn()` (`busy_timeout=15s`, WAL, `chmod 0600`) eliminating `[Errno 24] Too many open files` leaks under load; added `x-ratelimit-remaining-*` / `retry-after` header tracking to cool down keys before hitting `429`.\n"
        f"- **Control-Plane Security Hardening (`iishkorouter/server.py`, `security.py`):** Locked CORS to explicit `localhost`/`127.0.0.1` origins, added AdminAuth + anti-CSRF middleware across all `/api/*` and `/mcp` routes (auto HttpOnly SameSite=Strict cookie on localhost Dashboard, mandatory `X-Iishko-Admin-Token` over Cloudflare Tunnel / Docker / secret exports), encrypted stored API keys at rest via stdlib HMAC-SHA256 `KeyVault`, and enforced strict SSRF blocking (`169.254.169.254`, RFC1918, loopback) across webhooks, probes, and `/v1/web/fetch`.\n"
        f"- **Anthropic Prompt Caching, Cross-Protocol Vision & Turn-Age Compaction (`translator.py`, `engine.py`, `token_compactor.py`):** Preserved `cache_control` breakpoints and `tool_choice` across Anthropic→OpenAI translation, added full multimodal image translation across Anthropic (`base64`/`url`), Codex Responses (`input_image`), and Gemini (`inlineData`/`fileData`), and upgraded Token Forge with turn-age-aware historical `tool_result` compaction.\n"
        f"- **Clean Presets, Fast Sparse Installer & Deduplicated Repo (`build_models_index.py`, `sync_from_parser.py`, `install.sh`):** Demoted broken/non-chat keyless presets to strictly live-verified `200 OK` chat gateways, removed phantom combo members (`pollinations`, `venice-ai`), populated empty `models` arrays, hardened auto-sync against blog/TG noise, removed duplicate legacy `router/`, upgraded `install.sh` to fast `git sparse-checkout`, and expanded offline CI tests to **24 tests**.\n\n"
        f"## v3.9.0 — Hedged TTFT Race, Live SSE Playground, 16-Tool MCP, Auto-Webhooks & Power CLI\n\n"
        f"- **Hedged TTFT Race Strategy #8 (`auto/fastest`) & Real SSE Telemetry (`iishkorouter/engine.py`):** Fires top-2 ready gateways concurrently and returns the first `200 OK` response or SSE stream while canceling the slower sibling; tracks true streaming **TTFT (`X-Iishko-TTFT-Ms`)** and streamed token counts across telemetry and request logs.\n"
        f"- **Live SSE Streaming Playground (`iishkorouter/dashboard.html`):** Token-by-token `ReadableStream` output with live TTFT/tok-s speedometer, collapsible Reasoning/Thinking trace drawer, multi-turn chat history, Stop (`AbortController`), and `race` strategy support in Combo Builder.\n"
        f"- **16-Tool Built-In MCP Server (`iishkorouter/mcp_server.py`):** Added 5 live agent control tools (`forensic_verify_model`, `verify_keyless_pool`, `discover_provider_models`, `manage_combo`, `run_arena_compare`) alongside all 7 catalog discovery tools.\n"
        f"- **Power Terminal CLI & Auto-Webhooks (`iishkorouter/cli.py`, `engine.py`):** Added `iishkorouter chat` (streaming terminal REPL), `iishkorouter bench`, `iishkorouter watch` (live SSE log tail), `iishkorouter sync export|import`, automatic circuit-open Discord/Slack/HTTP webhooks, and expanded CI suite to **16 offline tests**.\n\n"
        f"## v3.8.0 — Full 5-Protocol Streaming, Visual Combo Builder, Live SSE & CI Test Suite\n\n"
        f"- **Full 5-Protocol Streaming (`iishkorouter/translator.py`, `engine.py`, `server.py`):** Added true Codex CLI `/v1/responses` SSE streaming + `function_call` / `function_call_output` round-trips, Gemini `/v1beta/models/...:streamGenerateContent` SSE + `functionDeclarations`, and native Anthropic `/v1/messages` `thinking_delta` streaming for reasoning models.\n"
        f"- **Visual Combo Builder & Live Studio UX (`iishkorouter/dashboard.html`):** Added create/edit/reorder/delete Combo Builder modal (`POST/DELETE /api/combos`), live `/api/events` SSE telemetry updates, 1-click Live Keyless verifier ranking verified `200 OK` gateways first (`Kilo AI`, `Vireonix`, `FLM Stonechat`, `TensorNet`, `Pollinations`, `deRouter TEE`), Provider Modal `/models` discovery + `Forensic 7L ↗` shortcut + safe key preservation.\n"
        f"- **Local GPU & CLI Auto-Import + Fixed Docker Persistence + CI Tests:** Extended PC Auto-Import to detect `Ollama`, `LM Studio`, `vLLM`, `llama.cpp`, `gh auth token`, `~/.claude`, `~/.codex`, and `opencode`; fixed `docker-compose.yml` SQLite volume persistence (`IISHKO_DB_PATH`); added deterministic 11-test offline CI suite (`iishkorouter/test_router.py`).\n\n"
        f"## v3.7.0 — 1-Click Studio, 7L Forensic Engine & Green CI\n\n"
        f"- **Glyph-Dark / Light Studio Dashboard (`iishkorouter/dashboard.html`):** Full architectural visual redesign (`Manrope` + `IBM Plex Mono`, `#0e0f11` canvas, translucent `#14161b` glass panels, `#3b82f6` cobalt active rail, live animated ASCII routing topology canvas `#routingCanvas`, single-row contextual tool bar).\n"
        f"- **16-Tool 1-Click Auto-Config Engine (`CLIToolManager` + `iishkorouter setup --all`):** Auto-detects installed IDEs/CLIs (`Claude Code`, `Cursor MCP`, `Codex`, `OpenCode`, `Cline`, `Windsurf MCP`, `Zed`, `Continue`, `Aider`, `Gemini CLI`, `Claude MCP`, `Goose`, `OpenHands`, `Universal .env`, `Shell RC`, `.mcp.json`), safely merges config files with `.iishko.bak` backups + 1-click rollback + live smoke test.\n"
        f"- **7-Layer Forensic Authenticity Engine (`iishkorouter/v34_tools.py` & `@Iishkorouterbot` v3.7):** Supports OpenAI + Anthropic native `/v1/messages`, `/models` & `system_fingerprint`, hidden wrapper-bloat baseline (`OK`), calibrated multi-script BPE tokenizer delta, native `tool_calls` check, Python late-binding closure trace (`67 vs 61`), System Canary + vendor leak, and Cross-Model Fraud A vs B.\n"
        f"- **2027 Flagship Starter Packs & Verified Green CI:** Updated Starter Packs across Dashboard + `@Iishkorouterbot` to verified 2027 flagships + live `200 OK` keyless pool (`Kilo AI`, `Vireonix`, `FLM Stonechat`, `TensorNet`, `Pollinations`, `deRouter TEE`), fixed `build_models_index.py` preset sync so GitHub Actions CI passes 100% green, and upgraded local RAG Cosine Debugger to hybrid RU/EN stemming + char 3-grams.\n\n"
        f"## v3.6.0 Pro Studio (25 Built-In Dashboard Tools)\n\n"
        f"- **`iishkoRouter` v3.6 Pro Studio (`Все инструменты [25]` Hub + 8 New Backend/UI Tools in `iishkorouter/v36_tools.py`):** Added a searchable 25-Tool Control Center Hub with 4 category filters at the top of the left sidebar plus 8 brand-new real tools: **Eval Matrix QA Suite** (`POST /api/tools/eval-matrix`), **Tokenizer + Context + 10-Model `$0` Cost Calc** (`POST /api/tools/token-calc`), **30x Concurrent Bulk API Key & Quota Checker** (`POST /api/tools/bulk-key-check`), **JSON Schema Validator & Auto-Repair** (`POST /api/tools/json-schema`), **Embeddings & RAG Cosine Similarity Debugger (`$0`)** (`POST /api/tools/embeddings-lab`), **Native Tool-Calling Lab** (`POST /api/tools/tool-lab`), **RPM & HTTP 429 Stress Tester** (`POST /api/tools/load-test`), and **Prompt A/B Diff Lab** (`POST /api/tools/prompt-diff`).\n\n"
        f"## v3.5.0 Ultimate\n\n"
        f"- **17 Tools Promoted in Sidebar + Interactive Web Tools Hub (`docs/index.html#tools`):** Added 4-Format Protocol Translator Playground (`OpenAI ↔ Anthropic ↔ Gemini ↔ Responses`), Global System Prompt & Thinking Budget Injector, and Live Telemetry Console (`p50/p95/p99` SLA) plus 5 interactive browser tools and `@Iishkorouterbot` v3.5 `/tools` hub.\n\n"
        f"## v3.4.0 Ultimate (Catalog v3.4)\n\n"
        f"- **`iishkoRouter` v3.4 Ultimate (14 Power Lab Tools):** 6-Layer Forensic Model Authenticity Probe (`Model ID`, `Identity`, `Tokenizer Fingerprint`, `Reasoning/Math 55`, `System/Injection Canary`, `Telemetry`), Batch Verify (4), Cross-Model Reseller Fraud Detector (`Model A vs B`), Live Conditional Routing Rules (`regex`, `min_chars`, `has_tools`, `client_header`), Live Guardrails & PII/Prompt-Injection Firewall, Multi-Model `$0` Parallel Arena, Live Request Inspector & 1-Click Replay, and 12-IDE/CLI/SDK Config Hub + MCP Inspector.\n"
        f"- **`@Iishkorouterbot` v3.4:** Added `/verify` (6-layer authenticity probe), `/fraud` (A vs B fraud detector), `/arena` (live `$0` battle), `/keyless` (8-gateway ping monitor), `/config` (12 IDE snippets), and `/curl` (cURL → router config parser).\n\n"
        f"## v2.0.0 (Catalog v3.3)\n\n"
        f"- **Honest Deep Truth Validator v2 + `Abuz Score (0–100)` + [`TOP-FOR-ABUZ.md`](TOP-FOR-ABUZ.md):** Upgraded `scripts/truth_audit.py` to dual-probe landing `url` AND direct `api_base`, explicitly separating direct `200 OK JSON`, `403`/WAF, `401` key-gated endpoints, and local OSS repos; stamps deterministic `0–100` (`S/A/B/C/D`) scores on all `{len(providers):,}` live services and builds `TOP-FOR-ABUZ.md` with zero `403`s.\n"
        f"- **`iishkoRouter` v2.0 ([`iishkorouter/`](iishkorouter/README.md)):** Full self-hosted free AI gateway with 204+ pre-wired providers, 7 combo strategies (`abuz-rank`, `fallback`, `smart-routing`, `cascade`, `fusion`, `swarm`, `round-robin`), Token Forge + 6h Reversible Context Compaction, tenant-isolated SQLite WAL cache, built-in `/mcp` JSON-RPC 2.0 server, 1-command CLI setup (`cli.py setup claude|opencode|codex|cursor|cline`), multi-client config export, Studio Dashboard SPA, and silent monochrome Remotion demo (`assets/iishkorouter-preview.gif` + `docs/iishkorouter-demo.mp4`).\n"
        f"- **24/7 Telegram Helper Bot ([`@Iishkorouterbot`](https://t.me/Iishkorouterbot)):** Interactive Top for Abuz 2.0, model & quota search, real-time URL/API auditor (`/check`), 1-tap router config generator, guides & personal SQLite favorites.\n"
        f"- **Wave 5 Deep Research Expansion:** Added 250+ freshly verified HTTP-200 free APIs across Frontier LLMs, true 200-OK keyless endpoints, photo/video/voice/3D gen, AI coworkers, parsing/OCR/SERP, microVM sandboxes/GPUs, grants, remote MCPs, OSINT & viral OSS repos.\n\n"
        f"## v3.1.0\n\n"
        f"- **Free Photo, Image, Video, Audio, Music & 3D Expansion (`{len(by_dept['04-multimodal-media']):,}` live entries):** Added 170+ verified zero-card image/FLUX generators, 4K upscalers, background removers, vector/SVG tools, video/voice/music/3D studios & [`guides/free-photo-and-media-gen.md`](guides/free-photo-and-media-gen.md).\n"
        f"- **Daily Automatic Anti-BS Truth Auditor (`.github/workflows/checks.yml`):** Automated daily `04:00 UTC` GitHub Actions job runs `scripts/truth_audit.py --all --prune --stamp-scores --write-report`.\n\n"
        f"## v3.0.0\n\n"
        f"- **Anti-BS Live Truth Validator (`scripts/truth_audit.py` + [`VERIFICATION.md`](VERIFICATION.md))** & Viktor-Style Autonomous AI Coworkers Expansion.\n\n"
        f"## v1.0.0\n\n"
        f"- Initial public release with 1,409 live-verified providers curated by **[иишко (@AlStack)](https://t.me/AlStack)**.\n",
        encoding="utf-8",
    )

    # README.md, README.ru.md, llms.txt
    (ROOT / "README.md").write_text(build_readme_en(providers, graveyard, verified_at, by_dept), encoding="utf-8")
    (ROOT / "README.ru.md").write_text(build_readme_ru(providers, graveyard, verified_at, by_dept), encoding="utf-8")
    (ROOT / "docs" / "catalog.min.json").write_text(build_site_catalog(providers, verified_at), encoding="utf-8")
    (ROOT / "llms.txt").write_text(build_llms_txt(providers, verified_at, by_dept), encoding="utf-8")

    # Flat CSV export
    cols = ["id", "name", "department", "subcat", "tier", "url", "api_base", "anthropic_base", "free_offer", "limits", "signup", "card_required", "openai_compatible", "anthropic_compatible", "caveat", "flagship", "http_status", "verified_at"]
    with open(DATA_DIR / "catalog.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for p in providers:
            w.writerow({k: p.get(k, "") for k in cols})

    print(f"[build.py] Built 9 departments ({sub_pages} sub-pages), {len(flagships)} flagship pages, README.md, README.ru.md, llms.txt, CSV & per-dept JSONs for {len(providers):,} live entries.")


if __name__ == "__main__":
    main()
