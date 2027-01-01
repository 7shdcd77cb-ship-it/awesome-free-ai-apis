"""iishkoRouter v2.5 — Control Plane Extensions:
  - Work Starter Pack Generator (5-minute signup & key-setup packs by role)
  - Dedicated Uncensored / Abliterated / Raw Open-Weights Hub
  - Runtime Token Saver & Security Settings (SQLite WAL)
  - Per-Key Model ACL Gatekeeper (`isk_...` keys with allowed_models whitelist)
  - Custom OpenAI/Anthropic Provider Persistence & Scrubbed Request Inspector
"""
from __future__ import annotations

import json
import secrets
import sqlite3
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
    "enable_request_logs": False,
    "require_api_key": False,
    "max_output_tokens": 0,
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
