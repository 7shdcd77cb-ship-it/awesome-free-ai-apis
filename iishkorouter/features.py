"""iishkoRouter v3.0 — Control Plane Extensions:
  - Work Starter Pack Generator (5-minute signup & key-setup packs by role)
  - Dedicated Uncensored / Abliterated / Raw Open-Weights Hub
  - Web-Cookie / Browser-Session Provider Catalog (with capability gating)
  - 1-Click Quick-Add (auto-detect key prefix, .env bulk import, URL|key, cookies)
  - 1-Click Local Auto-Import & 1-Click CLI Tool Config Writer (+ backup restore)
  - Cloudflare Quick Tunnel / Tailscale Manager & Cross-Device Sync
  - Smart Routing Telemetry, Hierarchical Swarm Run Store & Combo Budgets (SQLite WAL)
"""
from __future__ import annotations

import json
import os
import re
import secrets
import shutil
import sqlite3
import subprocess
import time
from pathlib import Path
from typing import Any

from token_compactor import scrub_secrets

DEFAULT_SETTINGS: dict[str, Any] = {
    "token_saver": True,
    "terse_mode": False,
    "yagni_mode": False,
    "secret_scrub": True,
    "cache_enabled": True,
    "json_unwrap": True,
    "smart_exclude_cookies_on_tools": True,
    "enable_request_logs": False,
    "require_api_key": False,
    "max_output_tokens": 0,
    "max_concurrency_per_key": 6,
    "headroom_url": "",
}

WEB_COOKIE_PROVIDERS: list[dict[str, Any]] = [
    {"id": "qwen-web", "name": "Qwen Web (Cookie)", "api_base": "https://chat.qwen.ai/api/v1", "url": "https://chat.qwen.ai", "models": ["qwen3-235b-a22b", "qwen3-coder-plus", "qwq-32b"], "abuz_score": 85, "quota": "Free browser session · Unlimited Qwen3 web", "notes": "Paste browser cookie (token=...) for zero-cost research & chat."},
    {"id": "deepseek-web", "name": "DeepSeek Web (Cookie)", "api_base": "https://chat.deepseek.com/api/v0", "url": "https://chat.deepseek.com", "models": ["deepseek-chat", "deepseek-reasoner"], "abuz_score": 86, "quota": "Free browser session · DeepSeek V3/R1 web", "notes": "Browser session lane for research queries (excluded from tool-calling)."},
    {"id": "kimi-web", "name": "Kimi Web (Cookie)", "api_base": "https://kimi.moonshot.cn/api", "url": "https://www.kimi.com", "models": ["kimi-k2", "kimi-k2-thinking"], "abuz_score": 84, "quota": "Free browser session · Long-context web chat", "notes": "Paste refresh_token / cookie from Kimi web session."},
    {"id": "grok-web", "name": "Grok Web (Cookie)", "api_base": "https://grok.com/rest/app-chat", "url": "https://grok.com", "models": ["grok-3", "grok-3-mini"], "abuz_score": 83, "quota": "Free X/Grok web session · Real-time search", "notes": "Paste sso / sso-rw cookie from DevTools."},
    {"id": "claude-web", "name": "Claude Web (Cookie)", "api_base": "https://claude.ai/api", "url": "https://claude.ai", "models": ["claude-sonnet-4-6", "claude-haiku-4-5"], "abuz_score": 82, "quota": "Free Claude web tier · sessionKey cookie", "notes": "Best-effort browser session lane; auto-excluded from tool calls."},
    {"id": "chatgpt-web", "name": "ChatGPT Web (Cookie)", "api_base": "https://chatgpt.com/backend-api", "url": "https://chatgpt.com", "models": ["gpt-4o-mini", "gpt-5-mini"], "abuz_score": 81, "quota": "Free ChatGPT web session · access token", "notes": "Paste session token from DevTools."},
    {"id": "gemini-web", "name": "Gemini Web (Cookie)", "api_base": "https://gemini.google.com/u/0/_/BardChatUi", "url": "https://gemini.google.com", "models": ["gemini-2.5-flash", "gemini-2.5-pro"], "abuz_score": 83, "quota": "Free Google web session · __Secure-1PSID", "notes": "Long-context research lane via browser cookie."},
    {"id": "duckduckgo-web", "name": "Duck.ai Web (Free)", "api_base": "https://duckduckgo.com/duckchat/v1", "url": "https://duck.ai", "models": ["gpt-4o-mini", "claude-3-haiku", "llama-3.3-70b", "mistral-small"], "abuz_score": 84, "quota": "Zero signup · Private anonymous web chat", "notes": "No login required; privacy-first research lane."},
    {"id": "meta-muse-web", "name": "Meta AI / Muse Web (Cookie)", "api_base": "https://www.meta.ai/api", "url": "https://www.meta.ai", "models": ["llama-4-maverick", "llama-4-scout"], "abuz_score": 82, "quota": "Free Meta web session · Llama 4 models", "notes": "Browser session lane for Llama 4 research."},
    {"id": "venice-web", "name": "Venice Web (Cookie / Uncensored)", "api_base": "https://venice.ai/api", "url": "https://venice.ai", "models": ["venice-uncensored", "dolphin-mistral-24b"], "abuz_score": 85, "quota": "Free private web session · Zero logging", "notes": "Uncensored browser-session fallback."},
    {"id": "perplexity-web", "name": "Perplexity Web (Cookie)", "api_base": "https://www.perplexity.ai/rest", "url": "https://www.perplexity.ai", "models": ["sonar", "sonar-pro"], "abuz_score": 83, "quota": "Free web search synthesis · session cookie", "notes": "Grounded web-search answers for research prompts."},
    {"id": "blackbox-web", "name": "Blackbox AI Web (Free)", "api_base": "https://www.blackbox.ai/api/chat", "url": "https://www.blackbox.ai", "models": ["blackbox-coder", "deepseek-r1", "claude-sonnet"], "abuz_score": 80, "quota": "Free coding web endpoint", "notes": "Fast web-session coding fallback."},
    {"id": "poe-web", "name": "Poe Web (Cookie)", "api_base": "https://poe.com/api", "url": "https://poe.com", "models": ["claude-sonnet", "gpt-4o", "gemini-pro"], "abuz_score": 79, "quota": "Daily free compute points · p-b cookie", "notes": "Multi-model web aggregator via p-b session cookie."},
    {"id": "v0-web", "name": "v0 Web (Cookie)", "api_base": "https://v0.dev/api", "url": "https://v0.dev", "models": ["v0-1.5-md"], "abuz_score": 78, "quota": "Free monthly UI generation credits", "notes": "Frontend React/Tailwind web lane."},
    {"id": "notion-ai-web", "name": "Notion AI Web (Cookie)", "api_base": "https://www.notion.so/api/v3", "url": "https://www.notion.so", "models": ["notion-ai-claude", "notion-ai-gpt"], "abuz_score": 76, "quota": "Workspace session token_v2 lane", "notes": "Document & writing research lane."},
    {"id": "copilot-web", "name": "Copilot Web (Cookie)", "api_base": "https://copilot.microsoft.com/c/api", "url": "https://copilot.microsoft.com", "models": ["copilot-think-deeper", "gpt-4o"], "abuz_score": 80, "quota": "Free daily Think Deeper web session", "notes": "Browser session lane for reasoning."},
    {"id": "huggingchat-web", "name": "HuggingChat Web (Cookie)", "api_base": "https://huggingface.co/chat/api", "url": "https://huggingface.co/chat", "models": ["qwen3-235b", "llama-3.3-70b", "command-r-plus"], "abuz_score": 82, "quota": "Free open-weights web chat · hf-chat cookie", "notes": "Open-weights web session with web search."},
    {"id": "mistral-lechat-web", "name": "Mistral Le Chat Web (Cookie)", "api_base": "https://chat.mistral.ai/api", "url": "https://chat.mistral.ai", "models": ["mistral-large", "codestral", "magistral"], "abuz_score": 82, "quota": "Free fast Flash Answers web session", "notes": "1,000 tok/s web session lane."},
    {"id": "t3-web", "name": "T3 Chat Web (Cookie)", "api_base": "https://t3.chat/api", "url": "https://t3.chat", "models": ["gemini-2.5-flash", "deepseek-v3"], "abuz_score": 77, "quota": "Free tier web chat session", "notes": "Fast web chat fallback."},
    {"id": "hailuo-web", "name": "MiniMax / Hailuo Web (Cookie)", "api_base": "https://chat.minimax.io/api", "url": "https://chat.minimax.io", "models": ["minimax-m2", "minimax-text-01"], "abuz_score": 80, "quota": "Free 1M context web session", "notes": "Long-context browser session lane."},
    {"id": "doubao-web", "name": "Doubao Web (Cookie)", "api_base": "https://www.doubao.com/samantha/chat", "url": "https://www.doubao.com", "models": ["doubao-1.5-pro", "doubao-thinking"], "abuz_score": 78, "quota": "Free ByteDance web session", "notes": "High-speed research lane."},
    {"id": "you-web", "name": "You.com Web (Cookie)", "api_base": "https://you.com/api", "url": "https://you.com", "models": ["you-research", "smart"], "abuz_score": 78, "quota": "Free daily research web session", "notes": "Search-augmented browser session."},
    {"id": "cohere-coral-web", "name": "Cohere Coral Web (Cookie)", "api_base": "https://coral.cohere.com/api", "url": "https://coral.cohere.com", "models": ["command-a-03-2025", "command-r-plus"], "abuz_score": 79, "quota": "Free RAG & multilingual web session", "notes": "Strong Russian & RAG browser lane."},
    {"id": "arena-web", "name": "LM Arena Web (Cookie)", "api_base": "https://lmarena.ai/api", "url": "https://lmarena.ai", "models": ["frontier-arena-auto"], "abuz_score": 81, "quota": "Free direct-chat web session", "notes": "Frontier model evaluation lane."},
]

KEY_PREFIX_HINTS: list[tuple[str, str, str]] = [
    ("gsk_", "groq", "Groq Cloud"),
    ("sk-or-v1-", "openrouter", "OpenRouter"),
    ("sk-or-", "openrouter", "OpenRouter"),
    ("nvapi-", "nvidia-nim", "NVIDIA NIM"),
    ("AIza", "google-ai-studio", "Google AI Studio"),
    ("csk-", "cerebras", "Cerebras Inference"),
    ("hf_", "huggingface", "HuggingFace Router"),
    ("sk-ant-", "anthropic", "Anthropic"),
    ("fw_", "fireworks", "Fireworks AI"),
    ("xai-", "xai", "xAI Grok"),
    ("pplx-", "perplexity", "Perplexity"),
    ("sk-proj-", "openai", "OpenAI"),
    ("r8_", "replicate", "Replicate"),
]

ENV_NAME_TO_PROVIDER: dict[str, str] = {
    "GROQ_API_KEY": "groq",
    "OPENROUTER_API_KEY": "openrouter",
    "NVIDIA_API_KEY": "nvidia-nim",
    "NVIDIA_NIM_API_KEY": "nvidia-nim",
    "GEMINI_API_KEY": "google-ai-studio",
    "GOOGLE_API_KEY": "google-ai-studio",
    "GOOGLE_AI_STUDIO_API_KEY": "google-ai-studio",
    "CEREBRAS_API_KEY": "cerebras",
    "MISTRAL_API_KEY": "mistral-la-plateforme",
    "DEEPSEEK_API_KEY": "deepseek",
    "HF_TOKEN": "huggingface",
    "HUGGINGFACE_API_KEY": "huggingface",
    "HUGGINGFACEHUB_API_TOKEN": "huggingface",
    "VENICE_API_KEY": "venice-ai",
    "CHUTES_API_KEY": "chutes-ai",
    "TOGETHER_API_KEY": "together",
    "FIREWORKS_API_KEY": "fireworks",
    "XAI_API_KEY": "xai",
    "OPENAI_API_KEY": "openai",
    "ANTHROPIC_API_KEY": "anthropic",
    "SAMBANOVA_API_KEY": "sambanova",
    "COHERE_API_KEY": "cohere",
    "PERPLEXITY_API_KEY": "perplexity",
    "CLOUDFLARE_API_TOKEN": "cloudflare-workers-ai",
    "KEENABLE_API_KEY": "keenable",
    "TAVILY_API_KEY": "tavily",
    "MANCER_API_KEY": "mancer-tech",
    "FEATHERLESS_API_KEY": "featherless-ai",
    "ARLIAI_API_KEY": "arliai",
    "ELECTRONHUB_API_KEY": "electronhub",
}


UNCENSORED_HOSTED: list[dict[str, Any]] = [
    {
        "id": "openrouter",
        "name": "OpenRouter — Venice Dolphin Mistral 24B (:free)",
        "tier": "FREE · NO CARD",
        "keyless": False,
        "abuz_score": 92,
        "quota": "50 req/day free (1,000/day with $10 one-time credit) · Zero data retention option",
        "url": "https://openrouter.ai/cognitivecomputations/dolphin-mistral-24b-venice-edition:free",
        "api_base": "https://openrouter.ai/api/v1",
        "models": [
            "cognitivecomputations/dolphin-mistral-24b-venice-edition:free",
            "nousresearch/hermes-3-llama-3.1-405b:free",
            "mistralai/mistral-small-3.1-24b-instruct:free",
        ],
        "notes": "Official uncensored fine-tune of Mistral-Small-24B with safety alignment removed for maximum steerability.",
    },
    {
        "id": "pollinations",
        "name": "Pollinations.ai — Keyless Open-Weights & Raw Routes",
        "tier": "100% KEYLESS · $0",
        "keyless": True,
        "abuz_score": 89,
        "quota": "Zero signup, zero API key — instant OpenAI-compatible endpoint",
        "url": "https://text.pollinations.ai",
        "api_base": "https://text.pollinations.ai/openai",
        "models": ["evil", "mistral", "deepseek", "qwen-coder"],
        "notes": "Works immediately in auto/uncensored with zero registration or key.",
    },
    {
        "id": "venice-ai",
        "name": "Venice.ai — Uncensored & Private Tier API",
        "tier": "FREE WEB + API",
        "keyless": False,
        "abuz_score": 88,
        "quota": "Zero prompt logging · Venice Uncensored 1.2 (128K), DeepSeek Uncensored (1M), GLM Heretic",
        "url": "https://venice.ai",
        "api_base": "https://api.venice.ai/api/v1",
        "models": ["venice-uncensored", "dolphin-mistral-24b-venice-edition", "deepseek-v4-1-flash-uncensored"],
        "notes": "Broadest dedicated uncensored & privacy-preserving OpenAI-compatible catalog.",
    },
    {
        "id": "chutes-ai",
        "name": "Chutes.ai — Decentralized Open-Weights Serverless",
        "tier": "FREE TIER · NO CARD",
        "keyless": False,
        "abuz_score": 86,
        "quota": "Decentralized Bittensor GPU inference · DeepSeek V3/R1, Hermes, Dolphin & raw open weights",
        "url": "https://chutes.ai",
        "api_base": "https://llm.chutes.ai/v1",
        "models": ["deepseek-ai/DeepSeek-V3-0324", "deepseek-ai/DeepSeek-R1", "NousResearch/Hermes-3-Llama-3.1-70B"],
        "notes": "No provider-level content wrapper on open-weight checkpoints.",
    },
    {
        "id": "nous-research",
        "name": "Nous Research Portal — Hermes 3 & Hermes 4 API",
        "tier": "FREE DEV ACCESS",
        "keyless": False,
        "abuz_score": 84,
        "quota": "Steerable low-refusal frontier Hermes open-weights with native function calling",
        "url": "https://portal.nousresearch.com",
        "api_base": "https://inference-api.nousresearch.com/v1",
        "models": ["Hermes-3-Llama-3.1-70B", "Hermes-3-Llama-3.1-405B", "DeepHermes-3-Llama-3-8B-Preview"],
        "notes": "Designed specifically for strict system-prompt adherence and reduced refusals.",
    },
    {
        "id": "ai-horde",
        "name": "AI Horde (Kobold Horde) — Anonymous Keyless Cluster",
        "tier": "100% KEYLESS · $0",
        "keyless": True,
        "abuz_score": 84,
        "quota": "Unlimited community GPU workers · Use anonymous key 0000000000",
        "url": "https://aihorde.net",
        "api_base": "https://aihorde.net/api/v2",
        "models": ["aphrodite/dolphin-2.9", "koboldcpp/L3-8B-Stheno", "koboldcpp/Midnight-Miqu"],
        "notes": "Crowdsourced uncensored LLM & Stable Diffusion cluster, zero account required.",
    },
    {
        "id": "mancer-tech",
        "name": "Mancer Tech — 4M Free Starter Credits",
        "tier": "FREE CREDITS · NO CARD",
        "keyless": False,
        "abuz_score": 82,
        "quota": "4,000,000 free starter credits on signup · Uncensored creative & RP checkpoints",
        "url": "https://mancer.tech",
        "api_base": "https://neuro.mancer.tech/oai/v1",
        "models": ["mytholite", "weaver", "dolphin-2.9"],
        "notes": "OpenAI-compatible endpoint tailored for unfiltered writing and roleplay.",
    },
    {
        "id": "featherless-ai",
        "name": "Featherless.ai — 3,000+ HuggingFace Abliterated Models",
        "tier": "OPEN-WEIGHTS CATALOG",
        "keyless": False,
        "abuz_score": 81,
        "quota": "Instant serverless API for community abliterated, Dolphin, Stheno, Cydonia & Magnum models",
        "url": "https://featherless.ai",
        "api_base": "https://api.featherless.ai/v1",
        "models": ["huihui-ai/Qwen2.5-72B-Instruct-abliterated", "Sao10K/L3.3-70B-Euryale-v2.3", "cognitivecomputations/dolphin-2.9.4-llama3.1-8b"],
        "notes": "Direct OpenAI endpoint over HuggingFace uncensored checkpoints.",
    },
    {
        "id": "arliai",
        "name": "ArliAI — Uncensored & Creative Open-Weights API",
        "tier": "FREE TIER",
        "keyless": False,
        "abuz_score": 80,
        "quota": "Free tier for Mistral-Nemo, Llama-3.3 & Qwen abliterated/uncensored variants",
        "url": "https://www.arliai.com",
        "api_base": "https://api.arliai.com/v1",
        "models": ["Mistral-Nemo-12B-Instruct-2407", "Llama-3.3-70B-Instruct-Abliterated"],
        "notes": "Zero extra moderation filter on top of model weights.",
    },
    {
        "id": "huggingface",
        "name": "HuggingFace Inference Router — Abliterated Checkpoints",
        "tier": "FREE MONTHLY CREDITS",
        "keyless": False,
        "abuz_score": 83,
        "quota": "Monthly free serverless credits via router.huggingface.co/v1 (no card)",
        "url": "https://huggingface.co/models?other=abliterated",
        "api_base": "https://router.huggingface.co/v1",
        "models": ["huihui-ai/DeepSeek-R1-Distill-Qwen-32B-abliterated", "NousResearch/Hermes-3-Llama-3.1-8B"],
        "notes": "One HF token accesses thousands of community abliterated models.",
    },
    {
        "id": "electronhub",
        "name": "ElectronHub — Free Daily Credits Multi-Model Gateway",
        "tier": "FREE DAILY CREDITS",
        "keyless": False,
        "abuz_score": 78,
        "quota": "Free daily credits across Dolphin, Hermes, DeepSeek & open-weight models",
        "url": "https://www.electronhub.ai",
        "api_base": "https://api.electronhub.ai/v1",
        "models": ["dolphin-mistral-24b", "hermes-3-llama-3.1-405b", "deepseek-v3"],
        "notes": "Clean OpenAI-compatible gateway with renewing daily allowance.",
    },
    {
        "id": "abliteration-ai",
        "name": "Abliteration.ai — Dedicated Abliterated Frontier API",
        "tier": "SPECIALIZED API",
        "keyless": False,
        "abuz_score": 77,
        "quota": "Full-size abliterated GLM & DeepSeek checkpoints with OpenAI-compatible API",
        "url": "https://abliteration.ai",
        "api_base": "https://api.abliteration.ai/v1",
        "models": ["abliterated-large-flash", "abliterated-large-v2"],
        "notes": "Built for red-teaming, security research, and zero-refusal evaluation.",
    },
]

LOCAL_UNCENSORED_RECIPES: list[dict[str, str]] = [
    {"name": "Qwen3 Abliterated (8B / 32B)", "vram": "6–20 GB", "cmd": "ollama run huihui_ai/qwen3-abliterated:8b", "best_for": "Coding, agents & general tasks with zero refusals"},
    {"name": "DeepSeek-R1 Abliterated (14B / 32B)", "vram": "10–22 GB", "cmd": "ollama run huihui_ai/deepseek-r1-abliterated:14b", "best_for": "Uncensored chain-of-thought reasoning"},
    {"name": "Dolphin 3.0 Llama 3.1 (8B)", "vram": "6 GB", "cmd": "ollama run dolphin3", "best_for": "Fastest zero-alignment local instruct & tool calls"},
    {"name": "Dolphin Mistral 24B Venice Edition", "vram": "16 GB", "cmd": "ollama run cognitivecomputations/dolphin-mistral-24b-venice-edition", "best_for": "Gold-standard 24B uncensored writing & analysis"},
    {"name": "Nous Hermes 2 Mixtral 8x7B", "vram": "26 GB", "cmd": "ollama run nous-hermes2-mixtral", "best_for": "Highly steerable system prompts & structured JSON"},
]

WORK_PACK_TEMPLATES: dict[str, dict[str, Any]] = {
    "vibecoder": {
        "id": "vibecoder",
        "title": "Vibe-Coder & Claude Code / Cursor / OpenCode",
        "subtitle": "Maximum free daily coding tokens, native Anthropic + OpenAI endpoints & instant failover.",
        "combo": "auto/coding",
        "estimated_value": "~250M+ free tokens/mo · $0.00 · No card",
        "steps": [
            {"provider": "groq", "name": "Groq Cloud", "url": "https://console.groq.com/keys", "quota": "14,400 req/day · 600–1,000 tok/s (Llama 3.3, Qwen3, Kimi)", "role": "Ultra-fast primary coding & autocomplete"},
            {"provider": "cerebras", "name": "Cerebras Inference", "url": "https://cloud.cerebras.ai", "quota": "1,000,000 tokens/day · 2,000+ tok/s (Qwen3-Coder, Llama)", "role": "Instant multi-file edits & agent loops"},
            {"provider": "openrouter", "name": "OpenRouter (:free)", "url": "https://openrouter.ai/keys", "quota": "50+ req/day across 25+ :free frontier models (DeepSeek, Qwen, Venice)", "role": "Universal multi-model fallback"},
            {"provider": "nvidia-nim", "name": "NVIDIA NIM", "url": "https://build.nvidia.com", "quota": "40 RPM free dev tier (DeepSeek V3/R1, Qwen3-Coder 480B, Kimi)", "role": "Heavy reasoning & architecture"},
            {"provider": "google-ai-studio", "name": "Google AI Studio (Gemini)", "url": "https://aistudio.google.com/apikey", "quota": "Free daily Gemini 2.5 Flash/Pro with 1M context window", "role": "Huge repo context & multimodal vision"},
            {"provider": "mistral-la-plateforme", "name": "Mistral La Plateforme", "url": "https://console.mistral.ai/api-keys", "quota": "Up to 1B tokens/mo Experiment tier + Codestral", "role": "Massive free monthly coding pool"},
            {"provider": "vireonix", "name": "Vireonix (Keyless Backup)", "url": "https://vireonix.org", "quota": "20M in / 200K out per hr · ZERO signup", "role": "Zero-key emergency safety net"},
        ],
    },
    "agent_builder": {
        "id": "agent_builder",
        "title": "AI Agents, Parsing, SERP, OCR & Sandboxes",
        "subtitle": "Full autonomous agent pipeline: LLM + web search + scraping + PDF OCR + isolated code sandbox.",
        "combo": "auto/abuz",
        "estimated_value": "100K+ searches/mo + $300 sandboxes + 100M+ tokens · $0.00",
        "steps": [
            {"provider": "groq", "name": "Groq Cloud", "url": "https://console.groq.com/keys", "quota": "14,400 req/day · Fast tool-calling LLM", "role": "Agent orchestrator & router"},
            {"provider": "openrouter", "name": "OpenRouter (:free)", "url": "https://openrouter.ai/keys", "quota": "25+ free tool-capable models behind one key", "role": "Reasoning fallback"},
            {"provider": "keenable", "name": "Keenable AI Search", "url": "https://keenable.ai", "quota": "100,000 free web searches/month (no card)", "role": "Live web search & grounding"},
            {"provider": "jina-reader", "name": "Jina Reader (Keyless)", "url": "https://r.jina.ai", "quota": "Keyless URL-to-Markdown + 10M free tokens with key", "role": "Clean web scraping to Markdown"},
            {"provider": "tavily", "name": "Tavily / Linkup Search", "url": "https://app.tavily.com", "quota": "1,000 free AI agent searches/month (no card)", "role": "Deep research SERP fallback"},
            {"provider": "e2b", "name": "E2B / Daytona Sandboxes", "url": "https://e2b.dev", "quota": "$100–$200 free Firecracker sandbox credits (no card)", "role": "Isolated code execution for agents"},
            {"provider": "mistral-la-plateforme", "name": "Mistral OCR + LLM", "url": "https://console.mistral.ai/api-keys", "quota": "Free PDF/document OCR + 1B tok/mo experiment tier", "role": "PDF & scanned invoice extraction"},
        ],
    },
    "uncensored": {
        "id": "uncensored",
        "title": "Uncensored / Abliterated / Raw Open-Weights",
        "subtitle": "Zero-refusal, privacy-preserving & abliterated models routed via `auto/uncensored`.",
        "combo": "auto/uncensored",
        "estimated_value": "100% Unfiltered hosted + local stack · $0.00",
        "steps": [
            {"provider": "pollinations", "name": "Pollinations.ai (Keyless)", "url": "https://text.pollinations.ai", "quota": "Zero signup · Instant raw open-weights & `evil` route", "role": "Instant keyless primary"},
            {"provider": "openrouter", "name": "OpenRouter (Dolphin Venice :free)", "url": "https://openrouter.ai/keys", "quota": "50 req/day free Venice Dolphin-Mistral-24B + Hermes", "role": "Highest-quality free uncensored 24B"},
            {"provider": "venice-ai", "name": "Venice.ai", "url": "https://venice.ai", "quota": "Zero prompt logging · Venice Uncensored & DeepSeek Uncensored", "role": "Privacy-first zero-retention tier"},
            {"provider": "chutes-ai", "name": "Chutes.ai", "url": "https://chutes.ai", "quota": "Decentralized Bittensor raw open-weights (DeepSeek, Hermes)", "role": "Uncensored frontier open weights"},
            {"provider": "mancer-tech", "name": "Mancer Tech", "url": "https://mancer.tech", "quota": "4,000,000 free starter credits (Mytholite, Dolphin)", "role": "Unfiltered creative & long-form"},
            {"provider": "huggingface", "name": "HuggingFace Router", "url": "https://huggingface.co/settings/tokens", "quota": "Monthly free serverless credits for abliterated checkpoints", "role": "Access to 1,000+ community abliterations"},
        ],
    },
    "media_studio": {
        "id": "media_studio",
        "title": "Photo (FLUX), Video, Voice (TTS/STT) & 3D Studio",
        "subtitle": "Generate images, videos, voiceovers, transcriptions & 3D assets for $0 with zero card.",
        "combo": "auto/free",
        "estimated_value": "Unlimited FLUX/TTS Spaces + 185h STT + free video credits · $0.00",
        "steps": [
            {"provider": "pollinations", "name": "Pollinations Image & Audio", "url": "https://pollinations.ai", "quota": "100% keyless FLUX image & OpenAI audio generation", "role": "Instant zero-key photo generation"},
            {"provider": "huggingface", "name": "HuggingFace ZeroGPU Spaces", "url": "https://huggingface.co/spaces/black-forest-labs/FLUX.2-dev", "quota": "Zero-auth FLUX.2, Wan 2.2 Video, Kokoro TTS, Hunyuan3D via gradio_client", "role": "Frontier photo, video, 3D & TTS"},
            {"provider": "groq", "name": "Groq Whisper-v3-Turbo", "url": "https://console.groq.com/keys", "quota": "7,200 audio sec/hr free ultra-fast transcription", "role": "Instant speech-to-text"},
            {"provider": "assemblyai", "name": "AssemblyAI / Gladia", "url": "https://www.assemblyai.com", "quota": "$50 (~185 hrs) STT credits + 10 hrs/mo Gladia (no card)", "role": "Long-form audio & diarization"},
            {"provider": "cloudflare-workers-ai", "name": "Cloudflare Workers AI", "url": "https://dash.cloudflare.com", "quota": "10,000 free neurons/day (FLUX.1-schnell, Whisper, Llama)", "role": "Reliable daily image & LLM quota"},
        ],
    },
    "zero_signup": {
        "id": "zero_signup",
        "title": "100% Keyless — Zero Registration, Works Right Now",
        "subtitle": "Need zero accounts and zero API keys? Just launch iishkoRouter and point your app to `auto/keyless`.",
        "combo": "auto/keyless",
        "estimated_value": "30M+ tokens/day + unlimited HF Spaces · 0 signups · $0.00",
        "steps": [
            {"provider": "vireonix", "name": "Vireonix", "url": "https://vireonix.org", "quota": "20M input / 200K output per hr · 1M context · ZERO key", "role": "Primary keyless high-context LLM"},
            {"provider": "pollinations", "name": "Pollinations.ai", "url": "https://text.pollinations.ai", "quota": "Unlimited fair-use text + FLUX image · ZERO key", "role": "Keyless chat, coding & image"},
            {"provider": "apisfreellm", "name": "APIsFreeLLM / FLM", "url": "https://apifreellm.com", "quota": "10M tokens/day · 60 RPM · ZERO key", "role": "High-RPM keyless fallback"},
            {"provider": "ai-horde", "name": "AI Horde", "url": "https://aihorde.net", "quota": "Anonymous key 0000000000 · Community LLM + SD cluster", "role": "Uncensored keyless backup"},
            {"provider": "jina-reader", "name": "Jina Reader (r.jina.ai)", "url": "https://r.jina.ai", "quota": "Prepend https://r.jina.ai/ to any URL -> clean Markdown", "role": "Zero-key web scraping"},
        ],
    },
}


def build_starter_pack(role: str, providers_map: dict[str, dict[str, Any]], key_pools: dict[str, list[Any]], port: int = 20128) -> dict[str, Any]:
    r = (role or "vibecoder").strip().lower()
    tpl = WORK_PACK_TEMPLATES.get(r) or WORK_PACK_TEMPLATES["vibecoder"]
    enriched_steps: list[dict[str, Any]] = []
    cli_cmds: list[str] = []
    env_lines: list[str] = [f"# iishkoRouter Work Starter Pack: {tpl['title']}", f"IISHKO_ROUTER_URL=http://127.0.0.1:{port}", f"IISHKO_DEFAULT_MODEL={tpl['combo']}", ""]
    configured_cnt = 0

    for idx, step in enumerate(tpl["steps"], 1):
        pid = step["provider"]
        pmeta = providers_map.get(pid) or {}
        is_keyless = bool(pmeta.get("keyless")) or "keyless" in step["name"].lower() or "zero" in step["quota"].lower()
        has_keys = bool(key_pools.get(pid))
        ready = is_keyless or has_keys
        if ready:
            configured_cnt += 1
        env_var = pmeta.get("env_key") or (pid.upper().replace("-", "_") + "_API_KEY")
        if not is_keyless:
            cli_cmds.append(f"python3 iishkorouter/cli.py keys add {pid} YOUR_{env_var}")
            env_lines.append(f"{env_var}=PASTE_KEY_FROM_{pid.upper()}")
        enriched_steps.append(
            {
                "step": idx,
                "provider_id": pid,
                "name": step["name"],
                "signup_url": step["url"],
                "quota": step["quota"],
                "role": step["role"],
                "keyless": is_keyless,
                "configured": ready,
                "key_count": len(key_pools.get(pid) or []),
                "in_router_presets": pid in providers_map,
                "api_base": pmeta.get("api_base", ""),
                "env_key": env_var,
                "cli_add_cmd": "(keyless — works automatically!)" if is_keyless else f"python3 iishkorouter/cli.py keys add {pid} <YOUR_KEY>",
            }
        )

    base = f"http://127.0.0.1:{port}"
    return {
        "role": tpl["id"],
        "title": tpl["title"],
        "subtitle": tpl["subtitle"],
        "recommended_combo": tpl["combo"],
        "estimated_value": tpl["estimated_value"],
        "progress": {"ready": configured_cnt, "total": len(enriched_steps)},
        "steps": enriched_steps,
        "cli_commands": cli_cmds,
        "env_template": "\n".join(env_lines),
        "claude_code_cmd": f'ANTHROPIC_BASE_URL="{base}" ANTHROPIC_AUTH_TOKEN="iishko-local" ANTHROPIC_MODEL="{tpl["combo"]}" claude',
        "available_roles": [{"id": k, "title": v["title"]} for k, v in WORK_PACK_TEMPLATES.items()],
    }


class ControlPlaneStore:
    """SQLite WAL backing store for runtime settings, per-key model ACLs, custom providers & debug logs."""

    def __init__(self, db_path: Path | str) -> None:
        self.db_path = Path(db_path)
        self._init()

    def _init(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute(
                """CREATE TABLE IF NOT EXISTS router_settings (
                    k TEXT PRIMARY KEY,
                    v_json TEXT NOT NULL,
                    updated_at REAL NOT NULL
                )"""
            )
            conn.execute(
                """CREATE TABLE IF NOT EXISTS client_acl_keys (
                    key_id TEXT PRIMARY KEY,
                    token TEXT UNIQUE NOT NULL,
                    label TEXT NOT NULL,
                    allowed_models_json TEXT NOT NULL,
                    enabled INTEGER NOT NULL DEFAULT 1,
                    calls_count INTEGER NOT NULL DEFAULT 0,
                    created_at REAL NOT NULL,
                    last_used_at REAL DEFAULT 0
                )"""
            )
            conn.execute(
                """CREATE TABLE IF NOT EXISTS custom_providers (
                    provider_id TEXT PRIMARY KEY,
                    config_json TEXT NOT NULL,
                    updated_at REAL NOT NULL
                )"""
            )
            conn.execute(
                """CREATE TABLE IF NOT EXISTS request_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ts REAL NOT NULL,
                    protocol TEXT,
                    model_req TEXT,
                    provider_id TEXT,
                    model_used TEXT,
                    status_code INTEGER,
                    latency_ms INTEGER,
                    saved_tokens INTEGER,
                    req_preview TEXT,
                    resp_preview TEXT
                )"""
            )
            conn.execute(
                """CREATE TABLE IF NOT EXISTS smart_routing_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ts REAL NOT NULL,
                    combo TEXT,
                    task_type TEXT,
                    reason TEXT,
                    selected_pool TEXT,
                    excluded_lanes_json TEXT,
                    provider_id TEXT,
                    model TEXT,
                    latency_ms INTEGER,
                    ok INTEGER
                )"""
            )
            conn.execute(
                """CREATE TABLE IF NOT EXISTS swarm_runs (
                    run_id TEXT PRIMARY KEY,
                    ts REAL NOT NULL,
                    combo TEXT,
                    prompt_preview TEXT,
                    complexity TEXT,
                    worker_count INTEGER,
                    stages_json TEXT,
                    final_provider TEXT,
                    latency_ms INTEGER,
                    ok INTEGER
                )"""
            )
            conn.execute(
                """CREATE TABLE IF NOT EXISTS combo_budgets (
                    combo_name TEXT PRIMARY KEY,
                    max_calls_day INTEGER DEFAULT 0,
                    max_output_tokens INTEGER DEFAULT 0,
                    max_cost_usd_day REAL DEFAULT 0,
                    manager_thinking TEXT DEFAULT 'high',
                    worker_thinking TEXT DEFAULT 'medium',
                    updated_at REAL NOT NULL
                )"""
            )
            conn.commit()

    def get_settings(self) -> dict[str, Any]:
        out = dict(DEFAULT_SETTINGS)
        with sqlite3.connect(self.db_path) as conn:
            for k, vj in conn.execute("SELECT k, v_json FROM router_settings"):
                try:
                    out[k] = json.loads(vj)
                except Exception:
                    pass
        return out

    def update_settings(self, patch: dict[str, Any]) -> dict[str, Any]:
        now = time.time()
        with sqlite3.connect(self.db_path) as conn:
            for k, v in patch.items():
                if k in DEFAULT_SETTINGS:
                    conn.execute(
                        "INSERT INTO router_settings(k, v_json, updated_at) VALUES(?,?,?) "
                        "ON CONFLICT(k) DO UPDATE SET v_json=excluded.v_json, updated_at=excluded.updated_at",
                        (k, json.dumps(v), now),
                    )
            conn.commit()
        return self.get_settings()

    # --- Per-Key Model ACL ---
    def create_acl_key(self, label: str, allowed_models: list[str] | None = None) -> dict[str, Any]:
        kid = f"k_{secrets.token_hex(4)}"
        token = f"isk_{secrets.token_urlsafe(24)}"
        allowed = [m.strip() for m in (allowed_models or ["*"]) if m.strip()] or ["*"]
        now = time.time()
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT INTO client_acl_keys(key_id, token, label, allowed_models_json, enabled, calls_count, created_at) VALUES(?,?,?,?,1,0,?)",
                (kid, token, label.strip() or "Local Key", json.dumps(allowed), now),
            )
            conn.commit()
        return {"key_id": kid, "token": token, "label": label.strip() or "Local Key", "allowed_models": allowed, "enabled": True, "calls_count": 0}

    def list_acl_keys(self) -> list[dict[str, Any]]:
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute("SELECT key_id, token, label, allowed_models_json, enabled, calls_count, created_at, last_used_at FROM client_acl_keys ORDER BY created_at DESC").fetchall()
        out = []
        for r in rows:
            tok = r["token"]
            out.append(
                {
                    "key_id": r["key_id"],
                    "token_masked": f"{tok[:8]}...{tok[-4:]}" if len(tok) > 14 else "isk_***",
                    "label": r["label"],
                    "allowed_models": json.loads(r["allowed_models_json"]),
                    "enabled": bool(r["enabled"]),
                    "calls_count": r["calls_count"],
                    "created_at": r["created_at"],
                    "last_used_at": r["last_used_at"],
                }
            )
        return out

    def delete_acl_key(self, key_id: str) -> bool:
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.execute("DELETE FROM client_acl_keys WHERE key_id=?", (key_id,))
            conn.commit()
        return cur.rowcount > 0

    def verify_acl(self, raw_token: str, model_req: str) -> tuple[bool, str]:
        settings = self.get_settings()
        tok = (raw_token or "").strip()
        if tok.lower().startswith("bearer "):
            tok = tok[7:].strip()

        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute(
                "SELECT key_id, allowed_models_json, enabled FROM client_acl_keys WHERE token=?",
                (tok,),
            ).fetchone() if tok else None

            if not row:
                if settings.get("require_api_key"):
                    return False, "Missing or invalid iishkoRouter API key (REQUIRE_API_KEY is enabled)"
                return True, ""

            if not row[2]:
                return False, "API key is disabled"
            allowed = json.loads(row[1])
            if "*" not in allowed and model_req not in allowed and not any(
                a.endswith("*") and model_req.startswith(a[:-1]) for a in allowed
            ):
                return False, f"Model '{model_req}' is not allowed for this API key (allowed: {', '.join(allowed)})"
            conn.execute("UPDATE client_acl_keys SET calls_count=calls_count+1, last_used_at=? WHERE key_id=?", (time.time(), row[0]))
            conn.commit()
        return True, ""

    # --- Custom Providers ---
    def save_custom_provider(self, cfg: dict[str, Any]) -> dict[str, Any]:
        pid = str(cfg.get("id") or "").strip().lower().replace(" ", "-")
        if not pid:
            raise ValueError("Provider id required")
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT INTO custom_providers(provider_id, config_json, updated_at) VALUES(?,?,?) "
                "ON CONFLICT(provider_id) DO UPDATE SET config_json=excluded.config_json, updated_at=excluded.updated_at",
                (pid, json.dumps(cfg, ensure_ascii=False), time.time()),
            )
            conn.commit()
        return cfg

    def load_custom_providers(self) -> dict[str, dict[str, Any]]:
        out: dict[str, dict[str, Any]] = {}
        with sqlite3.connect(self.db_path) as conn:
            for pid, cj in conn.execute("SELECT provider_id, config_json FROM custom_providers"):
                try:
                    out[pid] = json.loads(cj)
                except Exception:
                    pass
        return out

    # --- Scrubbed Request Inspector Logs ---
    def add_request_log(
        self,
        *,
        protocol: str,
        model_req: str,
        provider_id: str,
        model_used: str,
        status_code: int,
        latency_ms: int,
        saved_tokens: int,
        req_preview: str,
        resp_preview: str,
    ) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """INSERT INTO request_logs(ts, protocol, model_req, provider_id, model_used, status_code, latency_ms, saved_tokens, req_preview, resp_preview)
                   VALUES(?,?,?,?,?,?,?,?,?,?)""",
                (
                    time.time(),
                    protocol,
                    model_req,
                    provider_id,
                    model_used,
                    status_code,
                    latency_ms,
                    saved_tokens,
                    scrub_secrets(req_preview)[:600],
                    scrub_secrets(resp_preview)[:800],
                ),
            )
            conn.execute("DELETE FROM request_logs WHERE id NOT IN (SELECT id FROM request_logs ORDER BY id DESC LIMIT 150)")
            conn.commit()

    def get_request_logs(self, limit: int = 40) -> list[dict[str, Any]]:
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute("SELECT * FROM request_logs ORDER BY id DESC LIMIT ?", (min(max(limit, 1), 150),)).fetchall()
        return [dict(r) for r in rows]

    # --- Smart Routing Persisted Telemetry ---
    def add_smart_routing_log(
        self,
        *,
        combo: str,
        task_type: str,
        reason: str,
        selected_pool: str,
        excluded_lanes: list[str],
        provider_id: str,
        model: str,
        latency_ms: int,
        ok: bool,
    ) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """INSERT INTO smart_routing_logs(ts, combo, task_type, reason, selected_pool, excluded_lanes_json, provider_id, model, latency_ms, ok)
                   VALUES(?,?,?,?,?,?,?,?,?,?)""",
                (
                    time.time(),
                    combo,
                    task_type,
                    reason[:200],
                    selected_pool,
                    json.dumps(excluded_lanes[:12]),
                    provider_id,
                    model,
                    latency_ms,
                    1 if ok else 0,
                ),
            )
            conn.execute("DELETE FROM smart_routing_logs WHERE id NOT IN (SELECT id FROM smart_routing_logs ORDER BY id DESC LIMIT 300)")
            conn.commit()

    def get_smart_routing_logs(self, limit: int = 40, task_type: str = "") -> list[dict[str, Any]]:
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            if task_type:
                rows = conn.execute(
                    "SELECT * FROM smart_routing_logs WHERE task_type=? ORDER BY id DESC LIMIT ?",
                    (task_type, min(max(limit, 1), 200)),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM smart_routing_logs ORDER BY id DESC LIMIT ?",
                    (min(max(limit, 1), 200),),
                ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            try:
                d["excluded_lanes"] = json.loads(d.pop("excluded_lanes_json") or "[]")
            except Exception:
                d["excluded_lanes"] = []
            d["ok"] = bool(d.get("ok"))
            out.append(d)
        return out

    # --- Hierarchical Swarm Runs ---
    def save_swarm_run(
        self,
        *,
        run_id: str,
        combo: str,
        prompt_preview: str,
        complexity: str,
        worker_count: int,
        stages: list[dict[str, Any]],
        final_provider: str,
        latency_ms: int,
        ok: bool,
    ) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """INSERT INTO swarm_runs(run_id, ts, combo, prompt_preview, complexity, worker_count, stages_json, final_provider, latency_ms, ok)
                   VALUES(?,?,?,?,?,?,?,?,?,?)
                   ON CONFLICT(run_id) DO UPDATE SET stages_json=excluded.stages_json, final_provider=excluded.final_provider, latency_ms=excluded.latency_ms, ok=excluded.ok""",
                (
                    run_id,
                    time.time(),
                    combo,
                    scrub_secrets(prompt_preview)[:300],
                    complexity,
                    worker_count,
                    json.dumps(stages, ensure_ascii=False),
                    final_provider,
                    latency_ms,
                    1 if ok else 0,
                ),
            )
            conn.execute("DELETE FROM swarm_runs WHERE run_id NOT IN (SELECT run_id FROM swarm_runs ORDER BY ts DESC LIMIT 60)")
            conn.commit()

    def get_swarm_runs(self, limit: int = 20) -> list[dict[str, Any]]:
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute("SELECT * FROM swarm_runs ORDER BY ts DESC LIMIT ?", (min(max(limit, 1), 60),)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            try:
                d["stages"] = json.loads(d.pop("stages_json") or "[]")
            except Exception:
                d["stages"] = []
            d["ok"] = bool(d.get("ok"))
            out.append(d)
        return out

    # --- Per-Combo Budgets & Thinking Overrides ---
    def get_combo_budgets(self) -> dict[str, dict[str, Any]]:
        out: dict[str, dict[str, Any]] = {}
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            for r in conn.execute("SELECT * FROM combo_budgets"):
                d = dict(r)
                out[d["combo_name"]] = d
        return out

    def save_combo_budget(self, combo_name: str, cfg: dict[str, Any]) -> dict[str, Any]:
        now = time.time()
        max_calls = max(0, int(cfg.get("max_calls_day") or 0))
        max_out = max(0, int(cfg.get("max_output_tokens") or 0))
        max_cost = max(0.0, float(cfg.get("max_cost_usd_day") or 0.0))
        mgr_th = str(cfg.get("manager_thinking") or "high")[:16]
        wrk_th = str(cfg.get("worker_thinking") or "medium")[:16]
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """INSERT INTO combo_budgets(combo_name, max_calls_day, max_output_tokens, max_cost_usd_day, manager_thinking, worker_thinking, updated_at)
                   VALUES(?,?,?,?,?,?,?)
                   ON CONFLICT(combo_name) DO UPDATE SET
                     max_calls_day=excluded.max_calls_day, max_output_tokens=excluded.max_output_tokens,
                     max_cost_usd_day=excluded.max_cost_usd_day, manager_thinking=excluded.manager_thinking,
                     worker_thinking=excluded.worker_thinking, updated_at=excluded.updated_at""",
                (combo_name, max_calls, max_out, max_cost, mgr_th, wrk_th, now),
            )
            conn.commit()
        return {
            "combo_name": combo_name,
            "max_calls_day": max_calls,
            "max_output_tokens": max_out,
            "max_cost_usd_day": max_cost,
            "manager_thinking": mgr_th,
            "worker_thinking": wrk_th,
        }


# ==============================================================================
# 1-Click Quick-Add Auto-Detector & Local Environment Scanner
# ==============================================================================

def parse_quick_add_input(raw_text: str, providers_map: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    """Parse 1-click pasted text into provider credentials / custom endpoints.
    Supports:
      - Bare API keys with automatic prefix detection (gsk_, sk-or-v1-, nvapi-, AIza, csk-, hf_, sk-ant-, fw_, xai-, ...)
      - .env / export KEY=VALUE blocks (multi-line)
      - Custom endpoint lines: https://api.example.com/v1 | sk-123 [| model]
      - Explicit provider:secret lines (e.g. qwen-web:session=..., openrouter:sk-or-...)
    """
    results: list[dict[str, Any]] = []
    for raw_line in (raw_text or "").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()

        # 1. Pipe-delimited custom endpoint: [name |] https://... | key [| model]
        if "|" in line and "http" in line:
            parts = [p.strip() for p in line.split("|") if p.strip()]
            if len(parts) >= 2:
                if parts[0].startswith("http"):
                    url, key = parts[0], parts[1]
                    model = parts[2] if len(parts) >= 3 else "gpt-4o-mini"
                    host = re.sub(r"^https?://", "", url).split("/")[0].split(":")[0]
                    pid = re.sub(r"[^a-z0-9-]+", "-", host.lower()).strip("-") or f"custom-{secrets.token_hex(2)}"
                    name = host
                else:
                    name, url = parts[0], parts[1]
                    key = parts[2] if len(parts) >= 3 else ""
                    model = parts[3] if len(parts) >= 4 else "gpt-4o-mini"
                    pid = re.sub(r"[^a-z0-9-]+", "-", name.lower()).strip("-") or f"custom-{secrets.token_hex(2)}"
                results.append({"kind": "custom", "provider_id": pid, "name": name, "api_base": url, "key": key, "default_model": model, "source": "quick-url"})
                continue

        # 2. ENV_VAR=VALUE line
        if "=" in line and not line.startswith("http") and " " not in line.split("=", 1)[0]:
            k, v = line.split("=", 1)
            k_up = k.strip().upper()
            val = v.strip().strip('"').strip("'")
            if not val or val.startswith("PASTE_") or val.startswith("YOUR_"):
                continue
            pid = ENV_NAME_TO_PROVIDER.get(k_up)
            if not pid:
                for p_id, p_meta in providers_map.items():
                    if (p_meta.get("env_key") or "").upper() == k_up:
                        pid = p_id
                        break
            if pid:
                results.append({"kind": "key", "provider_id": pid, "key": val, "source": f"env:{k_up}"})
                continue

        # 3. Explicit provider_id:secret (supports cookies with '=' inside value)
        if ":" in line and not line.startswith("http"):
            maybe_pid, maybe_val = line.split(":", 1)
            mp = maybe_pid.strip().lower()
            mv = maybe_val.strip()
            if mp in providers_map and mv:
                results.append({"kind": "key", "provider_id": mp, "key": mv, "source": "explicit"})
                continue

        # 4. Bare URL (keyless custom OpenAI endpoint)
        if line.startswith("http://") or line.startswith("https://"):
            host = re.sub(r"^https?://", "", line).split("/")[0].split(":")[0]
            pid = re.sub(r"[^a-z0-9-]+", "-", host.lower()).strip("-") or f"custom-{secrets.token_hex(2)}"
            results.append({"kind": "custom", "provider_id": pid, "name": host, "api_base": line, "key": "", "default_model": "auto", "source": "url-keyless"})
            continue

        # 5. Bare API key — auto-detect by known prefix
        matched_pid = ""
        for prefix, pid, _label in KEY_PREFIX_HINTS:
            if line.startswith(prefix):
                matched_pid = pid
                break
        if matched_pid:
            results.append({"kind": "key", "provider_id": matched_pid, "key": line, "source": "auto-prefix"})
        elif len(line) >= 16:
            results.append({"kind": "unknown", "raw": line[:12] + "...", "error": "Не удалось определить провайдера по префиксу. Укажите формат provider:KEY или https://api/v1 | KEY"})
    return results


def scan_local_environment(providers_map: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    """Scan OS environment & common .env files for provider API keys (never exposes secrets outside local router)."""
    found: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()

    def _add(pid: str, key: str, source: str) -> None:
        val = (key or "").strip().strip('"').strip("'")
        if not val or len(val) < 10 or val.startswith(("PASTE_", "YOUR_", "sk-YOUR")):
            return
        if (pid, val) in seen:
            return
        seen.add((pid, val))
        found.append({"provider_id": pid, "key": val, "source": source})

    # 1. Process env
    for env_k, pid in ENV_NAME_TO_PROVIDER.items():
        if os.getenv(env_k):
            _add(pid, os.getenv(env_k, ""), f"env:{env_k}")
    for pid, meta in providers_map.items():
        ek = meta.get("env_key") or ""
        if ek and os.getenv(ek):
            _add(pid, os.getenv(ek, ""), f"env:{ek}")

    # 2. ~/.env and ./.env
    for candidate in (Path.home() / ".env", Path.cwd() / ".env"):
        if not candidate.is_file():
            continue
        try:
            for raw in candidate.read_text(encoding="utf-8", errors="ignore").splitlines():
                ln = raw.strip()
                if not ln or ln.startswith("#") or "=" not in ln:
                    continue
                if ln.startswith("export "):
                    ln = ln[7:].strip()
                k, v = ln.split("=", 1)
                k_up = k.strip().upper()
                pid = ENV_NAME_TO_PROVIDER.get(k_up)
                if pid:
                    _add(pid, v, f"file:{candidate.name}")
        except Exception:
            pass
    return found


# ==============================================================================
# 1-Click CLI Tool Config Writer & Backup Restore
# ==============================================================================

class CLIToolManager:
    """Safely writes & restores local config files for Claude Code, Codex, OpenCode, Aider, etc."""

    def __init__(self, port: int = 20128) -> None:
        self.port = port

    def _base_v1(self) -> str:
        return f"http://127.0.0.1:{self.port}/v1"

    def _base_root(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    def _tool_defs(self) -> list[dict[str, Any]]:
        home = Path.home()
        return [
            {
                "id": "claude-code",
                "name": "Claude Code",
                "protocol": "Anthropic Messages",
                "path": str(home / ".claude" / "settings.json"),
                "binary": "claude",
                "writable": True,
                "desc": "Направляет Claude Code через iishkoRouter с авто-фоллбеком и RTK-сжатием",
            },
            {
                "id": "codex",
                "name": "Codex CLI",
                "protocol": "OpenAI / Responses",
                "path": str(home / ".codex" / "config.toml"),
                "binary": "codex",
                "writable": True,
                "desc": "Записывает локальный профиль iishkorouter в ~/.codex/config.toml",
            },
            {
                "id": "opencode",
                "name": "OpenCode",
                "protocol": "OpenAI /v1",
                "path": str(home / ".config" / "opencode" / "opencode.json"),
                "binary": "opencode",
                "writable": True,
                "desc": "Добавляет провайдер iishkoRouter в конфиг OpenCode",
            },
            {
                "id": "aider",
                "name": "Aider",
                "protocol": "OpenAI /v1",
                "path": str(home / ".aider.conf.yml"),
                "binary": "aider",
                "writable": True,
                "desc": "Прописывает openai-api-base и модель в ~/.aider.conf.yml",
            },
            {
                "id": "cursor",
                "name": "Cursor / Cline / Roo / Zed",
                "protocol": "OpenAI /v1",
                "path": "",
                "binary": "cursor",
                "writable": False,
                "desc": f"В настройках OpenAI Base URL вставьте {self._base_v1()} и ключ iishko-local",
            },
        ]

    def status(self) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for t in self._tool_defs():
            p = Path(t["path"]) if t["path"] else None
            bak = Path(t["path"] + ".iishko.bak") if t["path"] else None
            configured = False
            if p and p.is_file():
                try:
                    txt = p.read_text(encoding="utf-8", errors="ignore")
                    configured = f":{self.port}" in txt or "iishko" in txt.lower()
                except Exception:
                    pass
            out.append(
                {
                    **t,
                    "installed": bool(shutil.which(t["binary"])),
                    "configured": configured,
                    "has_backup": bool(bak and bak.is_file()),
                }
            )
        return out

    def apply(self, tool_id: str, combo: str = "auto/coding", api_key: str = "iishko-local") -> dict[str, Any]:
        defs = {t["id"]: t for t in self._tool_defs()}
        if tool_id not in defs or not defs[tool_id]["writable"]:
            return {"ok": False, "error": f"Инструмент '{tool_id}' настраивается вручную через Base URL {self._base_v1()}"}
        target = Path(defs[tool_id]["path"])
        target.parent.mkdir(parents=True, exist_ok=True)
        bak = Path(str(target) + ".iishko.bak")
        if target.is_file() and not bak.is_file():
            shutil.copy2(target, bak)

        if tool_id == "claude-code":
            cur: dict[str, Any] = {}
            if target.is_file():
                try:
                    cur = json.loads(target.read_text(encoding="utf-8"))
                except Exception:
                    cur = {}
            env = dict(cur.get("env") or {})
            env["ANTHROPIC_BASE_URL"] = self._base_root()
            env["ANTHROPIC_AUTH_TOKEN"] = api_key or "iishko-local"
            env["ANTHROPIC_MODEL"] = combo or "auto/coding"
            cur["env"] = env
            target.write_text(json.dumps(cur, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        elif tool_id == "opencode":
            cur = {}
            if target.is_file():
                try:
                    cur = json.loads(target.read_text(encoding="utf-8"))
                except Exception:
                    cur = {}
            provs = dict(cur.get("provider") or {})
            provs["iishkorouter"] = {
                "npm": "@ai-sdk/openai-compatible",
                "name": "iishkoRouter",
                "options": {"baseURL": self._base_v1(), "apiKey": api_key or "iishko-local"},
                "models": {
                    combo or "auto/coding": {"name": f"iishkoRouter ({combo or 'auto/coding'})"},
                    "auto/smart": {"name": "iishkoRouter Smart Routing"},
                    "auto/uncensored": {"name": "iishkoRouter Uncensored"},
                },
            }
            cur["provider"] = provs
            target.write_text(json.dumps(cur, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        elif tool_id == "codex":
            block = (
                f'model_provider = "iishkorouter"\n'
                f'model = "{combo or "auto/coding"}"\n\n'
                f'[model_providers.iishkorouter]\n'
                f'name = "iishkoRouter"\n'
                f'base_url = "{self._base_v1()}"\n'
                f'env_key = "OPENAI_API_KEY"\n'
            )
            target.write_text(block, encoding="utf-8")
        elif tool_id == "aider":
            block = (
                f"openai-api-base: {self._base_v1()}\n"
                f"openai-api-key: {api_key or 'iishko-local'}\n"
                f"model: openai/{combo or 'auto/coding'}\n"
            )
            target.write_text(block, encoding="utf-8")

        return {"ok": True, "tool": tool_id, "path": str(target), "backup": str(bak) if bak.is_file() else ""}

    def restore(self, tool_id: str) -> dict[str, Any]:
        defs = {t["id"]: t for t in self._tool_defs()}
        if tool_id not in defs or not defs[tool_id]["path"]:
            return {"ok": False, "error": "Unknown tool"}
        target = Path(defs[tool_id]["path"])
        bak = Path(str(target) + ".iishko.bak")
        if bak.is_file():
            shutil.move(str(bak), str(target))
            return {"ok": True, "restored": str(target)}
        if target.is_file():
            target.unlink()
            return {"ok": True, "removed": str(target)}
        return {"ok": False, "error": "Бэкап не найден"}


# ==============================================================================
# 1-Click Cloudflare Quick Tunnel & Tailscale Manager
# ==============================================================================

class TunnelManager:
    """Manages optional Cloudflare Quick Tunnel & Tailscale inspection from dashboard."""

    def __init__(self) -> None:
        self._proc: subprocess.Popen[str] | None = None
        self._url: str = ""
        self._kind: str = ""
        self._started_at: float = 0.0
        self._last_err: str = ""

    def status(self) -> dict[str, Any]:
        running = bool(self._proc and self._proc.poll() is None)
        if not running:
            self._proc = None
        cf_bin = shutil.which("cloudflared") or ""
        ts_bin = shutil.which("tailscale") or ""
        ts_ip = ""
        if ts_bin:
            try:
                out = subprocess.check_output([ts_bin, "ip", "-4"], text=True, timeout=1.5, stderr=subprocess.DEVNULL).strip()
                ts_ip = out.splitlines()[0] if out else ""
            except Exception:
                ts_ip = ""
        return {
            "running": running,
            "kind": self._kind if running else "",
            "public_url": self._url if running else "",
            "uptime_sec": int(time.time() - self._started_at) if running and self._started_at else 0,
            "cloudflared_installed": bool(cf_bin),
            "tailscale_installed": bool(ts_bin),
            "tailscale_ip": ts_ip,
            "last_error": self._last_err,
        }

    def start_cloudflare(self, port: int = 20128) -> dict[str, Any]:
        cf_bin = shutil.which("cloudflared")
        if not cf_bin:
            self._last_err = "cloudflared не установлен (установите: https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/)"
            return {"ok": False, "error": self._last_err}
        self.stop()
        self._last_err = ""
        try:
            self._proc = subprocess.Popen(
                [cf_bin, "tunnel", "--url", f"http://127.0.0.1:{port}", "--no-autoupdate"],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
            )
            self._kind = "cloudflare"
            self._started_at = time.time()
            self._url = ""
            deadline = time.time() + 8.0
            while time.time() < deadline and self._proc.stdout:
                line = self._proc.stdout.readline()
                if not line:
                    break
                m = re.search(r"https://[a-z0-9-]+\.trycloudflare\.com", line)
                if m:
                    self._url = m.group(0)
                    break
            return {"ok": True, **self.status()}
        except Exception as exc:
            self._last_err = str(exc)
            return {"ok": False, "error": self._last_err}

    def stop(self) -> dict[str, Any]:
        if self._proc and self._proc.poll() is None:
            try:
                self._proc.terminate()
                self._proc.wait(timeout=3)
            except Exception:
                try:
                    self._proc.kill()
                except Exception:
                    pass
        self._proc = None
        self._url = ""
        self._kind = ""
        return {"ok": True, **self.status()}

