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


def build_readme_en(providers: list[dict[str, Any]], graveyard: list[dict[str, str]], verified_at: str, by_dept: dict[str, list[dict[str, Any]]]) -> str:
    n_total = len(providers)
    n_nocard = sum(not p.get("card_required", False) for p in providers)
    n_keyless = sum(p.get("signup") == "no_account" for p in providers)
    n_anth = sum(bool(p.get("anthropic_compatible")) for p in providers)
    n_parsing = len(by_dept.get("02-parsing-scraping-search", []))
    n_flag = sum(bool(p.get("flagship")) for p in providers)
    n_grave = len(graveyard)

    flag_llms = [p for p in providers if p.get("flagship") and p["department"] == "01-llm-inference"]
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

<a href="https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/demo.html">
  <img alt="Awesome Free AI & Dev APIs by иишко (@AlStack): {n_total:,} live truth-audited free AI, photo gen, parsing, coworker & dev APIs" src="assets/preview.gif" width="100%">
</a>

<sub>▶ <a href="https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/demo.html"><b>Watch HD MP4 (1440×810, silent)</b></a> &nbsp;·&nbsp; <a href="https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/"><b>Live Web Search</b></a> &nbsp;·&nbsp; <a href="assets/banner-dark.png">Static Banner</a> &nbsp;·&nbsp; <a href="VERIFICATION.md">Daily Auto-Audit</a></sub>

<br/><br/>

[![Stars](https://img.shields.io/github/stars/{REPO_SLUG}?style=flat-square&logo=github&labelColor=09090B&color=27272A)]({REPO_URL}/stargazers)
[![Verified Free](https://img.shields.io/badge/verified_free-{n_total:,}-09090B?style=flat-square&labelColor=18181B)](#-9-departments--full-directory)
[![No Card](https://img.shields.io/badge/no_card-{n_nocard:,}-09090B?style=flat-square&labelColor=18181B)](providers/no-card.md)
[![Keyless](https://img.shields.io/badge/keyless_$0-{n_keyless:,}-09090B?style=flat-square&labelColor=18181B)](providers/keyless.md)
[![Photo & Media](https://img.shields.io/badge/photo_%26_media-{n_media:,}-09090B?style=flat-square&labelColor=18181B)](departments/04-multimodal-media/README.md)
[![Parsing & SERP](https://img.shields.io/badge/parsing_%26_SERP-{n_parsing:,}-09090B?style=flat-square&labelColor=18181B)](departments/02-parsing-scraping-search/README.md)
[![Claude Code](https://img.shields.io/badge/Claude_Code-{n_anth}-09090B?style=flat-square&labelColor=18181B)](providers/anthropic-compatible.md)
[![Auto-Audit](https://img.shields.io/github/actions/workflow/status/{REPO_SLUG}/checks.yml?branch=main&style=flat-square&label=daily_auto--audit&labelColor=09090B&color=27272A&logo=github)]({REPO_URL}/actions/workflows/checks.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-09090B?style=flat-square&labelColor=18181B)](LICENSE)

<br/>

[![Live Web Explorer](https://img.shields.io/badge/Live_Search-Web_Explorer-FFFFFF?style=for-the-badge&logo=vercel&logoColor=09090B)](https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/)
[![Telegram @AlStack](https://img.shields.io/badge/Telegram-@AlStack_(иишко)-09090B?style=for-the-badge&logo=telegram&logoColor=white)](https://t.me/AlStack)
[![Free API @iishkoai](https://img.shields.io/badge/Unified_API-@iishkoai-18181B?style=for-the-badge&logo=telegram&logoColor=white)](https://t.me/iishkoai)
[![Русская версия](https://img.shields.io/badge/Русская_версия-README.ru.md-27272A?style=for-the-badge)](README.ru.md)

<br/>

**[🧠 Model & Quota Search](https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/)** &nbsp;·&nbsp;
**[⚡ AlStack Router](router/README.md)** &nbsp;·&nbsp;
**[📂 9 Departments](#-9-departments--full-directory)** &nbsp;·&nbsp;
**[🎨 Photo & Media ({n_media})](guides/free-photo-and-media-gen.md)** &nbsp;·&nbsp;
**[🧑‍💻 AI Coworkers ({n_agents})](guides/autonomous-ai-coworkers.md)** &nbsp;·&nbsp;
**[🔎 Parsing ({n_parsing})](guides/parsing-and-scraping-stack.md)** &nbsp;·&nbsp;
**[🔓 Keyless ({n_keyless})](providers/keyless.md)** &nbsp;·&nbsp;
**[🤖 Claude Code](guides/claude-code-with-free-models.md)** &nbsp;·&nbsp;
**[✅ Auto-Audit](VERIFICATION.md)**

<sub>⭐ Star this repo if it cuts your API &amp; cloud bills to $0 · Curated &amp; auto-audited daily by <a href="https://t.me/AlStack"><b>иишко (@AlStack)</b></a></sub>

</div>

---

## ⚡ Find Models, Quotas & Spin Up Your Own Free AI Gateway in 15 Seconds

The largest **live truth-audited** open-source catalog of **`{n_total:,}` free AI, Photo/Video Gen, Parsing/SERP, AI Coworker, Sandbox, Dev & Grant APIs** (`{n_nocard:,}` no-card · `{n_keyless:,}` keyless `$0` · `{n_anth}` native Claude Code) — now with a **Model & Quota Explorer** + our own **self-hosted `AlStack Router`** (`204+` pre-wired free providers) + **1-click OmniRoute & 9Router config export**.

| How you want to use it | Instant command / link |
|---|---|
| **🖤 Live Model, Quota & Gateway Web Explorer** | **[7shdcd77cb-ship-it.github.io/awesome-free-ai-apis](https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/)** — search by model (`Opus 5.6`, `Astra`, `DeepSeek`, `Gemini`, `Qwen`, `FLUX`), compare exact RPM/RPD/credits, & build **AlStack Router / OmniRoute / 9Router** stacks in 1 click |
| **⚡ Run Your Own Free AI Gateway (`AlStack Router`)** | `pip install -r router/requirements.txt && python3 router/alstack_router.py` — 204+ free providers, 6 combo strategies (`fallback`, `smart-routing`, `cascade`, `fusion`, `swarm`, `round-robin`), Anthropic↔OpenAI translation for Claude Code, Token Compactor, & obsidian dashboard on `:20128` ([docs](router/README.md)) |
| **🔎 Terminal Model & Quota Finder + Exporter** | `python3 scripts/find.py --model deepseek` &nbsp;·&nbsp; `python3 scripts/find.py --families` &nbsp;·&nbsp; `python3 scripts/find.py --model claude --export omniroute` (or `9router` / `alstack` / `claudecode`) |
| **⚡ 10-Second Keyless Smoke Test** | `bash examples/curl/keyless.sh` &nbsp;or&nbsp; `python3 examples/python/free_web_scraper.py --hn "open source llm"` |
| **🤖 AI Agents & Scripts** | [`llms.txt`](llms.txt) &nbsp;·&nbsp; [`data/models_index.json`](data/models_index.json) &nbsp;·&nbsp; [`data/catalog.json`](data/catalog.json) &nbsp;·&nbsp; [`router/presets.json`](router/presets.json) |

---

## 🧭 Pick Your Stack

| What you need right now | Start here | Top picks inside |
|---|---|---|
| 🧠 **Free LLM API (OpenAI / Claude Code)** | [LLM Dept ({len(by_dept['01-llm-inference'])})](departments/01-llm-inference/README.md) · [Claude Code Guide](guides/claude-code-with-free-models.md) | Opper (1,215 models), SilvR (`$3.50/day`), OpenRouter `:free`, Groq, Google AI Studio, Z.AI |
| 🎨 **Free Photo, Video, Voice, Music & 3D Gen** | [Photo & Media Guide](guides/free-photo-and-media-gen.md) · [Media Dept ({n_media})](departments/04-multimodal-media/README.md) | Qwen-Image, Raphael AI (FLUX), WithoutBG, NoBG, Kamero 12K, Photopea, HeyGen, OfflineTTS, Deepgram `$200` |
| 🔎 **Free Web Scraping, SERP, OCR & Proxies** | [Parsing Playbook](guides/parsing-and-scraping-stack.md) · [Parsing Dept ({n_parsing})](departments/02-parsing-scraping-search/README.md) | Keenable (100K/mo), Crawl4AI, ScrapingAnt, TextIn OCR, StructOCR, KLIPY GIF, IPinfo Lite |
| 🧑‍💻 **Autonomous AI Coworkers (`$100` No Card)** | [AI Coworkers Guide](guides/autonomous-ai-coworkers.md) · [Agents Dept ({n_agents})](departments/03-coding-agents-ide/README.md) | Viktor (`$100`), Dash (`$100`), Appy.AI (`$100`), Tray.ai (`$100`), Siteglade (3 Cloud PCs), Gemini CLI |
| 🖥️ **Free Sandboxes, Linux VPS & GPUs** | [Compute Dept ({len(by_dept['05-compute-vps-sandboxes'])})](departments/05-compute-vps-sandboxes/README.md) | Prized (`$30`), Altare (4 SSH VMs), Hoplite, Hoody, Oracle Always Free, Kaggle 30h GPU, Upstash Box |
| 🛠️ **Free Analytics, Forms, PDF, Icons, DBs & MCP** | [Backend & Utils Dept ({len(by_dept['07-backend-data-infra'])})](departments/07-backend-data-infra/README.md) | Clarity, Tally, Short.io (50K), UserJot, BentoPDF, VERT.sh (250+ formats), Artie, Teller, WorkOS |
| 🌍 **Keyless Finance, OSINT, Science & Gov Data** | [Public Data Dept ({len(by_dept['08-public-data-osint-finance'])})](departments/08-public-data-osint-finance/README.md) | DBnomics (800M), Bank of Japan, Pyth, SQD, bgp.tools, DefiLlama, Polymarket, NASA/MAST |
| 🏛️ **No-Card Credit Bundles & Startup/OSS Grants** | [Grants Dept ({len(by_dept['06-cloud-credits-and-grants'])})](departments/06-cloud-credits-and-grants/README.md) | Wafer (`$10K`), Router by Ramp (`$500`), Intercom, Framer, Prototype Fund (`€47.5K`), Bpifrance (`€600K`) |
| 🔓 **100% Local AI & Self-Hosted OSS** | [Local & OSS Dept ({len(by_dept['09-local-and-selfhosted-oss'])})](departments/09-local-and-selfhosted-oss/README.md) | Open WebUI, Unsloth, LibreChat, OpenClaw, Scrapling, Lightpanda, OmniRoute, Docling, SearXNG |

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
<sub>Browse all **{n_flag} individual flagship setup cards** in [`providers/README.md`](providers/README.md) or all **{len(by_dept['01-llm-inference'])} LLM APIs** in [`departments/01-llm-inference/`](departments/01-llm-inference/README.md).</sub>

---

## 🤖 Free Models in Claude Code

```bash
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

Full setup including LiteLLM bridge, OSS grants & offline mode: **[guides/claude-code-with-free-models.md](guides/claude-code-with-free-models.md)**.

</details>

---

## ✅ Daily Automated Anti-BS Validator & Self-Healing Catalog

Zero dead links, zero parked domains, zero affiliate tails, zero QQ/Linux.do-locked relays:
- **Daily `04:00 UTC` GitHub Actions Auto-Audit** ([`.github/workflows/checks.yml`](.github/workflows/checks.yml)) runs [`scripts/truth_audit.py`](scripts/truth_audit.py) across every URL, probes live `/v1/models` catalogs, quarantines dead/sunset entries into [`changelog/graveyard.md`](changelog/graveyard.md) (`{n_grave}` tracked), and commits the updated [`VERIFICATION.md`](VERIFICATION.md) automatically.
- **Automated Parser Sync** ([`scripts/sync_from_parser.py`](scripts/sync_from_parser.py)) validates and appends newly verified discoveries continuously.

---

## 📚 Guides & Runnable Code

| Guide / Tool | What You Get |
|---|---|
| [🚀 Quickstart](guides/quickstart.md) | First free API call in 2 minutes (curl, Python, Node.js) |
| [🎨 Free Photo, Video, Audio & 3D Gen](guides/free-photo-and-media-gen.md) | Zero-card FLUX/Qwen-Image gen, 4K upscalers, bg-remove, SVG, video, voice & 3D |
| [🔎 Parsing & Scraping Playbook](guides/parsing-and-scraping-stack.md) | 5-layer `$0` search, anti-bot scraping, OCR, social & proxy architecture |
| [🧑‍💻 Autonomous AI Coworkers (Viktor-Style)](guides/autonomous-ai-coworkers.md) | `$100` no-card credit bundles & cloud-computer AI employees |
| [🤖 Claude Code with Free Models](guides/claude-code-with-free-models.md) | Native `/v1/messages` endpoints, LiteLLM proxy & official grants |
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
    n_anth = sum(bool(p.get("anthropic_compatible")) for p in providers)
    n_parsing = len(by_dept.get("02-parsing-scraping-search", []))
    n_media = len(by_dept.get("04-multimodal-media", []))
    n_agents = len(by_dept.get("03-coding-agents-ide", []))
    n_flag = sum(bool(p.get("flagship")) for p in providers)
    n_grave = len(graveyard)

    flag_llms = [p for p in providers if p.get("flagship") and p["department"] == "01-llm-inference"]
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

<a href="https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/demo.html">
  <img alt="Awesome Free AI & Dev APIs от иишко (@AlStack): {n_total:,} проверенных бесплатных AI, фото-ген, парсинг и dev API" src="assets/preview.gif" width="100%">
</a>

<sub>▶ <a href="https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/demo.html"><b>Смотреть HD MP4 (1440×810, без звука)</b></a> &nbsp;·&nbsp; <a href="https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/"><b>Живой веб-поиск</b></a> &nbsp;·&nbsp; <a href="assets/banner-dark.png">Статичный баннер</a> &nbsp;·&nbsp; <a href="VERIFICATION.md">Отчёт авто-аудита</a></sub>

<br/><br/>

[![Stars](https://img.shields.io/github/stars/{REPO_SLUG}?style=flat-square&logo=github&labelColor=09090B&color=27272A)]({REPO_URL}/stargazers)
[![Verified Free](https://img.shields.io/badge/живых_API-{n_total:,}-09090B?style=flat-square&labelColor=18181B)](#-9-отделов--полный-каталог)
[![No Card](https://img.shields.io/badge/без_карты-{n_nocard:,}-09090B?style=flat-square&labelColor=18181B)](providers/no-card.md)
[![Keyless](https://img.shields.io/badge/без_ключа_$0-{n_keyless:,}-09090B?style=flat-square&labelColor=18181B)](providers/keyless.md)
[![Photo & Media](https://img.shields.io/badge/фото_и_медиа-{n_media:,}-09090B?style=flat-square&labelColor=18181B)](departments/04-multimodal-media/README.md)
[![Parsing](https://img.shields.io/badge/парсинг_и_SERP-{n_parsing:,}-09090B?style=flat-square&labelColor=18181B)](departments/02-parsing-scraping-search/README.md)
[![Claude Code](https://img.shields.io/badge/Claude_Code-{n_anth}-09090B?style=flat-square&labelColor=18181B)](providers/anthropic-compatible.md)
[![Auto-Audit](https://img.shields.io/github/actions/workflow/status/{REPO_SLUG}/checks.yml?branch=main&style=flat-square&label=авто--валидатор&labelColor=09090B&color=27272A&logo=github)]({REPO_URL}/actions/workflows/checks.yml)

<br/>

[![Живой веб-поиск](https://img.shields.io/badge/Живой_поиск-Web_Explorer-FFFFFF?style=for-the-badge&logo=vercel&logoColor=09090B)](https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/)
[![Канал @AlStack](https://img.shields.io/badge/Telegram-@AlStack_(иишко)-09090B?style=for-the-badge&logo=telegram&logoColor=white)](https://t.me/AlStack)
[![Бот @iishkoai](https://img.shields.io/badge/Единое_API-@iishkoai-18181B?style=for-the-badge&logo=telegram&logoColor=white)](https://t.me/iishkoai)
[![English Version](https://img.shields.io/badge/English_Version-README.md-27272A?style=for-the-badge)](README.md)

<br/>

**[🧠 Поиск по моделям и лимитам](https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/)** &nbsp;·&nbsp;
**[⚡ AlStack Router](router/README.md)** &nbsp;·&nbsp;
**[📂 9 отделов](#-9-отделов--полный-каталог)** &nbsp;·&nbsp;
**[🎨 Фото и медиа ({n_media})](guides/free-photo-and-media-gen.md)** &nbsp;·&nbsp;
**[🧑‍💻 AI-сотрудники ({n_agents})](guides/autonomous-ai-coworkers.md)** &nbsp;·&nbsp;
**[🔎 Парсинг ({n_parsing})](guides/parsing-and-scraping-stack.md)** &nbsp;·&nbsp;
**[🔓 Keyless ({n_keyless})](providers/keyless.md)** &nbsp;·&nbsp;
**[🤖 Claude Code](guides/claude-code-with-free-models.md)** &nbsp;·&nbsp;
**[✅ Авто-аудит](VERIFICATION.md)**

<sub>⭐ Поставь звезду репозиторию, если база экономит тебе деньги на API и серверах · Собрано и проверяется каждый день командой <a href="https://t.me/AlStack"><b>иишко (@AlStack)</b></a></sub>

</div>

---

## ⚡ Поиск по моделям, лимитам и свой бесплатный AI-шлюз за 15 секунд

Самая большая **живая база бесплатных AI, фото/видео-генераторов, парсинга, AI-сотрудников, песочниц, VPS/GPU, dev-утилит и грантов** — **`{n_total:,}` сервисов** (`{n_nocard:,}` без карты · `{n_keyless:,}` без регистрации и ключа · `{n_anth}` под Claude Code). Теперь с **поиском по моделям и точным лимитам (RPM/RPD/кредиты)**, своим open-source шлюзом **`AlStack Router`** (`204+` преднастроенных провайдера) и **экспортом конфигов в OmniRoute / 9Router в 1 клик**.

| Как пользоваться | Команда / ссылка |
|---|---|
| **🖤 Живой веб-поиск по моделям, лимитам и конструктор шлюза** | **[7shdcd77cb-ship-it.github.io/awesome-free-ai-apis](https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/)** — ищи по модели (`Opus 5.6`, `Astra`, `DeepSeek`, `Gemini`, `Qwen`, `FLUX`), сравнивай RPM/RPD/кредиты в широкой таблице и собирай конфиг под **AlStack Router / OmniRoute / 9Router** в 1 клик |
| **⚡ Свой локальный шлюз (`AlStack Router`)** | `pip install -r router/requirements.txt && python3 router/alstack_router.py` — 204+ бесплатных провайдера, 6 стратегий комбо (`fallback`, `smart-routing`, `cascade`, `fusion`, `swarm`, `round-robin`), трансляция Anthropic↔OpenAI под Claude Code, компрессор токенов и чёрная панель на `:20128` ([гайд](router/README.md)) |
| **🔎 Поиск по моделям и экспорт из терминала** | `python3 scripts/find.py --model deepseek` &nbsp;·&nbsp; `python3 scripts/find.py --families` &nbsp;·&nbsp; `python3 scripts/find.py --model claude --export omniroute` (или `9router` / `alstack` / `claudecode`) |
| **⚡ Тест за 10 секунд без регистрации** | `bash examples/curl/keyless.sh` &nbsp;или&nbsp; `python3 examples/python/free_web_scraper.py --hn "open source llm"` |
| **🤖 Для ИИ-агентов** | [`llms.txt`](llms.txt) &nbsp;·&nbsp; [`data/models_index.json`](data/models_index.json) &nbsp;·&nbsp; [`data/catalog.json`](data/catalog.json) &nbsp;·&nbsp; [`router/presets.json`](router/presets.json) |

---

## 🧭 Быстрый выбор под задачу

| Что нужно прямо сейчас | Куда идти | Топ-находки внутри |
|---|---|---|
| 🧠 **Бесплатный LLM API (OpenAI / Claude Code)** | [Отдел LLM ({len(by_dept['01-llm-inference'])})](departments/01-llm-inference/README.md) · [Гайд Claude Code](guides/claude-code-with-free-models.md) | Opper (1 215), SilvR (`$3.50/день`), OpenRouter `:free`, Groq, Google AI Studio, Z.AI |
| 🎨 **Фри фото-ген, видео, голос, музыка и 3D** | [Гайд по фото/медиа](guides/free-photo-and-media-gen.md) · [Отдел медиа ({n_media})](departments/04-multimodal-media/README.md) | Qwen-Image, Raphael AI (FLUX), WithoutBG, NoBG, Kamero 12K, Photopea, HeyGen, OfflineTTS |
| 🔎 **Парсинг, SERP, OCR и прокси за `$0`** | [Гайд по парсингу](guides/parsing-and-scraping-stack.md) · [Отдел парсинга ({n_parsing})](departments/02-parsing-scraping-search/README.md) | Keenable (100K/мес), Crawl4AI, ScrapingAnt, TextIn OCR, StructOCR, KLIPY GIF, IPinfo Lite |
| 🧑‍💻 **AI-сотрудники типа Viktor (`$100` без карты)** | [Гайд по AI-сотрудникам](guides/autonomous-ai-coworkers.md) · [Отдел агентов ({n_agents})](departments/03-coding-agents-ide/README.md) | Viktor (`$100`), Dash (`$100`), Appy.AI (`$100`), Tray.ai (`$100`), Siteglade (3 ПК), Gemini CLI |
| 🖥️ **Бесплатные песочницы, Linux VPS и GPU** | [Отдел Compute ({len(by_dept['05-compute-vps-sandboxes'])})](departments/05-compute-vps-sandboxes/README.md) | Prized (`$30`), Altare (4 SSH VM), Hoplite, Hoody, Oracle Always Free, Kaggle 30ч GPU |
| 🛠️ **Аналитика, формы, PDF, иконки, БД и утилиты** | [Отдел Backend ({len(by_dept['07-backend-data-infra'])})](departments/07-backend-data-infra/README.md) | Clarity, Tally, Short.io (50K), UserJot, BentoPDF, VERT.sh (250+ форматов), Artie, Teller |
| 🌍 **Keyless финансы, OSINT, наука и госданные** | [Отдел данных ({len(by_dept['08-public-data-osint-finance'])})](departments/08-public-data-osint-finance/README.md) | DBnomics (800M), Bank of Japan, Pyth, SQD, bgp.tools, DefiLlama, Polymarket |
| 🏛️ **Кредитные бандлы без карты и гранты** | [Отдел грантов ({len(by_dept['06-cloud-credits-and-grants'])})](departments/06-cloud-credits-and-grants/README.md) | Wafer (`$10K`), Router by Ramp (`$500`), Intercom, Framer, Prototype Fund, Bpifrance |
| 🔓 **Локальные движки и Self-Hosted OSS** | [Отдел OSS ({len(by_dept['09-local-and-selfhosted-oss'])})](departments/09-local-and-selfhosted-oss/README.md) | Open WebUI, Unsloth, LibreChat, OpenClaw, Scrapling, Lightpanda, OmniRoute, Docling |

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
<sub>Все **{n_flag} карточек флагманов** с примерами кода лежат в [`providers/README.md`](providers/README.md).</sub>

---

## 🤖 Бесплатные модели в Claude Code

```bash
export ANTHROPIC_BASE_URL="https://api.z.ai/api/anthropic"
export ANTHROPIC_AUTH_TOKEN="твой-бесплатный-ключ"
export ANTHROPIC_MODEL="glm-4.7-flash"
claude
```

Все `{n_anth}` провайдеров с нативным `/v1/messages`, мост через LiteLLM и официальные гранты: **[guides/claude-code-with-free-models.md](guides/claude-code-with-free-models.md)**.

---

## ✅ Ежедневный автоматический анти-фейк валидатор

- **GitHub Actions Cron (`04:00 UTC` каждый день):** [`.github/workflows/checks.yml`](.github/workflows/checks.yml) автоматически запускает [`scripts/truth_audit.py`](scripts/truth_audit.py) по всем `{n_total:,}` URL, вычищает дохляк, парковки, закрытые free-тарифы и QQ/Linux.do-ловушки на **[кладбище](changelog/graveyard.md)** (`{n_grave}` записей), обновляет [`VERIFICATION.md`](VERIFICATION.md) и авто-коммитит в `main`.
- **Авто-синк из парсера:** [`scripts/sync_from_parser.py`](scripts/sync_from_parser.py) сам подтягивает свежие верифицированные находки.

---

## 🖤 Канал и экосистема иишко

- **[иишко (@AlStack)](https://t.me/AlStack)** — свежие бесплатные AI API, фото-гены, парсеры, кредиты без карт и рабочие связки каждый день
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
        "# Awesome Free AI & Dev APIs (by иишко / @AlStack)",
        f"> {len(providers):,} live-verified free AI APIs, web scrapers, SERP, OCR, coding agents, sandboxes, free VPS/GPU, backend infra, public datasets, and OSS tools (verified {verified_at}).",
        "",
        "## Machine-Readable Data",
        "- Full JSON catalog: data/catalog.json",
        "- Flat CSV catalog: data/catalog.csv",
        "- Per-department JSON: data/by_department/<department>.json",
        "- Confirmed dead/blocked tiers: data/graveyard.json",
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
        lines.append(f"- {p['name']} ({p['url']}){base}{anth}: {p['free_offer']} [dept={p['department']}, card={p['card_required']}, signup={p['signup']}]")
    lines.append("")
    return "\n".join(lines)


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
        f"# Changelog\n\n## v3.1.0 — {verified_at}\n\n"
        f"- **Free Photo, Image, Video, Audio, Music & 3D Expansion (`{len(by_dept['04-multimodal-media']):,}` live entries):** Added 170+ verified zero-card image/FLUX generators, 4K upscalers, background removers, vector/SVG tools, video/voice/music/3D studios & [`guides/free-photo-and-media-gen.md`](guides/free-photo-and-media-gen.md).\n"
        f"- **Diverse Indie & Dev Freebies Expansion:** Added free design/icon/font/Lottie APIs, PDF/diagram/QR utilities, unlimited free analytics/forms/scheduling, webhook/cron/mocking & security/SSL/OSINT tools (`{len(providers):,}` total live verified APIs).\n"
        f"- **Daily Automatic Anti-BS Truth Auditor (`.github/workflows/checks.yml`):** Automated daily `04:00 UTC` GitHub Actions job runs `scripts/truth_audit.py --all --prune --write-report`, rebuilds docs & banners, validates hygiene, and auto-commits self-healed updates to `main`.\n\n"
        f"## v3.0.0 — {verified_at}\n\n"
        f"- **Anti-BS Live Truth Validator (`scripts/truth_audit.py` + [`VERIFICATION.md`](VERIFICATION.md)):** Multi-layer live audit across every catalog URL with parked-domain detection, sunset/free-tier-ended scanning, live OpenAI `/v1/models` probing, NewAPI QQ/invite/closed-registration trap detection, and automatic dead-link quarantine into [`changelog/graveyard.md`](changelog/graveyard.md).\n"
        f"- **Viktor-Style Autonomous AI Coworkers Expansion:** Added 58 live-verified cloud-computer AI coworker platforms (`$100` no-card credit bundles & permanent tiers) plus [`guides/autonomous-ai-coworkers.md`](guides/autonomous-ai-coworkers.md).\n"
        f"- **Continuous Auto-Sync Pipeline (`scripts/sync_from_parser.py`):** Upstream verified discoveries are live-audited via `truth_audit.py`, deduplicated, rebuilt, and synced automatically.\n\n"
        f"## v2.0.0 — {verified_at}\n\n"
        f"- **9-Department Folder Restructure (`departments/01-..` to `09-..`)** across **30 focused sub-catalogs** + per-department JSON exports under `data/by_department/`.\n"
        f"- Expanded to `2,581` live-verified APIs with `457` parsing/scraping tools, [`guides/parsing-and-scraping-stack.md`](guides/parsing-and-scraping-stack.md), and [`examples/python/free_web_scraper.py`](examples/python/free_web_scraper.py).\n\n"
        f"## v1.0.0 — {verified_at}\n\n"
        f"- Initial public release with 1,409 live-verified providers curated by **[иишко (@AlStack)](https://t.me/AlStack)**.\n",
        encoding="utf-8",
    )

    # README.md, README.ru.md, llms.txt
    (ROOT / "README.md").write_text(build_readme_en(providers, graveyard, verified_at, by_dept), encoding="utf-8")
    (ROOT / "README.ru.md").write_text(build_readme_ru(providers, graveyard, verified_at, by_dept), encoding="utf-8")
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
