"""iishkoRouter v3.0 — Core Gateway Engine.

Clean-room high-performance Python async AI gateway featuring:
  - 310+ preloaded live-audited free LLM + Web-Cookie + Uncensored providers
  - 7 Combo Strategies: smart-routing, swarm (5-stage hierarchical), fusion, cascade, abuz-rank, fallback, round-robin
  - Capability Gating, Per-Combo Budgets & Admission Control, Sliding-Window Health Monitor + Circuit Breakers
  - Structured Output JSON Fence Unwrapper, Reversible Context Compaction & Token Savers (RTK / Caveman / Ponytail)
  - Multi-Protocol & Multimodal: OpenAI /v1, Anthropic /v1/messages, Responses, Gemini /v1beta, Embeddings, Images, Audio STT/TTS, Search & Web Fetch
  - 1-Click Quick-Add, Local Auto-Import, CLI Tool Config Writer, Cloudflare/Tailscale Tunnels & Config Sync
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import os
import re
import secrets
import sqlite3
import time
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Any, AsyncIterator

import httpx

from features import (
    CLIToolManager,
    ControlPlaneStore,
    LOCAL_UNCENSORED_RECIPES,
    TunnelManager,
    UNCENSORED_HOSTED,
    WEB_COOKIE_PROVIDERS,
    build_starter_pack,
    parse_quick_add_input,
    scan_local_environment,
)
from token_compactor import ContextRecallStore, compact_anthropic_payload, compact_openai_messages, estimate_tokens
from translator import (
    anthropic_to_openai_request,
    openai_sse_to_anthropic_sse,
    openai_sse_to_gemini_sse,
    openai_to_anthropic_response,
)
from v34_tools import apply_prompt_policy, evaluate_guardrails, evaluate_routing_rules
try:
    from security import AdminAuth, KeyVault, db_conn, parse_ratelimit_headers, validate_external_url
except ImportError:
    from iishkorouter.security import AdminAuth, KeyVault, db_conn, parse_ratelimit_headers, validate_external_url

ROUTER_DIR = Path(__file__).resolve().parent
PRESETS_PATH = ROUTER_DIR / "presets.json"
USER_PROVIDERS_PATH = ROUTER_DIR / "providers.json"
DB_PATH = Path(os.environ.get("IISHKO_DB_PATH") or (ROUTER_DIR / "iishko_state.db"))

# Live-verified 200 OK keyless gateways surfaced first on fresh install
VERIFIED_KEYLESS_PRIORITY: tuple[str, ...] = (
    "kilo-ai-gateway",
    "vireonix",
    "flm-stonechat",
    "free-ai-api",
    "apisfreellm",
    "freeapiai",
)


@dataclass
class BreakerState:
    state: str = "CLOSED"  # CLOSED | OPEN | HALF_OPEN
    failures: int = 0
    open_until: float = 0.0
    last_error: str = ""
    successes: int = 0


@dataclass
class KeySlot:
    key: str
    cooldown_until: float = 0.0
    uses: int = 0
    failures: int = 0


class IishkoRouterEngine:
    def __init__(self, db_path: Path = DB_PATH, port: int = 20128) -> None:
        self.db_path = Path(db_path)
        self.port = port
        self.vault = KeyVault(self.db_path.parent)
        self.admin_auth = AdminAuth(self.db_path.parent)
        self.recall_store = ContextRecallStore(self.db_path)
        self.cp = ControlPlaneStore(self.db_path)
        self.cli_tools = CLIToolManager(port=port)
        self.tunnels = TunnelManager()
        self.presets = json.loads(PRESETS_PATH.read_text(encoding="utf-8")) if PRESETS_PATH.exists() else {"providers": [], "combos": {}}
        self.providers: dict[str, dict[str, Any]] = {}
        self.combos: dict[str, dict[str, Any]] = {}
        self.aliases: dict[str, str] = {}
        self.key_pools: dict[str, list[KeySlot]] = {}
        self.breakers: dict[str, BreakerState] = {}
        self.health_windows: dict[str, deque[tuple[float, bool, int, int]]] = {}
        self.live_status_map: dict[str, dict[str, Any]] = {}
        self.ratelimit_telemetry: dict[str, dict[str, Any]] = {}
        self.active_inflight: dict[str, int] = {}
        self.rr_cursor: dict[str, int] = {}
        self.req_timestamps: dict[str, list[float]] = {}
        self.sse_subscribers: list[asyncio.Queue[dict[str, Any]]] = []
        self._webhook_cooldowns: dict[str, float] = {}
        self.started_at = time.time()
        self.client = httpx.AsyncClient(
            timeout=httpx.Timeout(90.0, connect=12.0),
            limits=httpx.Limits(max_connections=120, max_keepalive_connections=40, keepalive_expiry=30.0),
            follow_redirects=True,
        )
        self._init_db()
        self.reload()

    def _load_live_status(self) -> None:
        self.live_status_map = {}
        for cand in (ROUTER_DIR / "status.json", ROUTER_DIR.parent / "docs" / "status.json"):
            if cand.exists():
                try:
                    doc = json.loads(cand.read_text(encoding="utf-8"))
                    for section in ("keyless_gateways", "byok_endpoints"):
                        for row in doc.get(section) or []:
                            if isinstance(row, dict) and row.get("id"):
                                self.live_status_map[str(row["id"])] = row
                    break
                except Exception:
                    pass

    def _init_db(self) -> None:
        with db_conn(self.db_path, init_wal=True) as conn:
            conn.execute(
                """CREATE TABLE IF NOT EXISTS provider_keys (
                    provider_id TEXT PRIMARY KEY,
                    api_keys_json TEXT NOT NULL,
                    enabled INTEGER NOT NULL DEFAULT 1,
                    custom_base TEXT DEFAULT '',
                    custom_model TEXT DEFAULT '',
                    updated_at REAL NOT NULL
                )"""
            )
            conn.execute(
                """CREATE TABLE IF NOT EXISTS custom_combos (
                    name TEXT PRIMARY KEY,
                    config_json TEXT NOT NULL,
                    updated_at REAL NOT NULL
                )"""
            )
            conn.execute(
                """CREATE TABLE IF NOT EXISTS model_aliases (
                    alias TEXT PRIMARY KEY,
                    target TEXT NOT NULL,
                    updated_at REAL NOT NULL
                )"""
            )
            conn.execute(
                """CREATE TABLE IF NOT EXISTS response_cache (
                    cache_key TEXT PRIMARY KEY,
                    response_json TEXT NOT NULL,
                    provider_id TEXT NOT NULL,
                    model TEXT NOT NULL,
                    created_at REAL NOT NULL,
                    hits INTEGER NOT NULL DEFAULT 0
                )"""
            )
            conn.execute(
                """CREATE TABLE IF NOT EXISTS telemetry (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ts REAL NOT NULL,
                    combo TEXT,
                    strategy TEXT,
                    provider_id TEXT,
                    model TEXT,
                    protocol TEXT,
                    status_code INTEGER,
                    ok INTEGER,
                    latency_ms INTEGER,
                    prompt_tokens INTEGER,
                    completion_tokens INTEGER,
                    saved_tokens INTEGER,
                    cache_hit INTEGER DEFAULT 0,
                    decision TEXT
                )"""
            )
            conn.commit()

    def reload(self) -> None:
        self.providers.clear()
        self.key_pools.clear()
        self._load_live_status()
        self.presets = json.loads(PRESETS_PATH.read_text(encoding="utf-8")) if PRESETS_PATH.exists() else {"providers": [], "combos": {}}

        for p in self.presets.get("providers", []):
            pid = p["id"]
            entry = dict(p)
            entry["enabled"] = True
            self.providers[pid] = entry
            self.breakers.setdefault(pid, BreakerState())

            keys: list[str] = []
            env_name = p.get("env_key", "")
            if env_name and os.environ.get(env_name):
                for k in re.split(r"[\s,;]+", os.environ[env_name].strip()):
                    if k:
                        keys.append(k)
            if keys:
                self.key_pools[pid] = [KeySlot(k) for k in keys]

        user_file_combos: dict[str, dict[str, Any]] = {}
        if USER_PROVIDERS_PATH.exists():
            try:
                ucfg = json.loads(USER_PROVIDERS_PATH.read_text(encoding="utf-8"))
                for pid, pcfg in (ucfg.get("providers") or {}).items():
                    if pid not in self.providers:
                        self.providers[pid] = {
                            "id": pid,
                            "name": pcfg.get("name", pid),
                            "url": pcfg.get("url", ""),
                            "api_base": pcfg.get("api_base", ""),
                            "anthropic_base": pcfg.get("anthropic_base", ""),
                            "openai_compatible": bool(pcfg.get("api_base")),
                            "anthropic_compatible": bool(pcfg.get("anthropic_base")),
                            "keyless": bool(pcfg.get("keyless", False)),
                            "flagship": False,
                            "abuz_score": int(pcfg.get("abuz_score", 70)),
                            "abuz_grade": pcfg.get("abuz_grade", "B"),
                            "default_model": (pcfg.get("models") or ["auto"])[0],
                            "models": pcfg.get("models") or ["auto"],
                            "quota_summary": pcfg.get("quota_summary", ""),
                            "rpm": int(pcfg.get("rpm", 30)),
                            "rpd": int(pcfg.get("rpd", 1000)),
                            "enabled": bool(pcfg.get("enabled", True)),
                        }
                        self.breakers.setdefault(pid, BreakerState())
                    else:
                        if pcfg.get("api_base"):
                            self.providers[pid]["api_base"] = pcfg["api_base"]
                        if pcfg.get("anthropic_base"):
                            self.providers[pid]["anthropic_base"] = pcfg["anthropic_base"]
                        if "enabled" in pcfg:
                            self.providers[pid]["enabled"] = bool(pcfg["enabled"])
                    raw_keys = [k for k in (pcfg.get("api_keys") or []) if k and "PASTE_" not in k]
                    if raw_keys:
                        self.key_pools[pid] = [KeySlot(k) for k in raw_keys]
                for cname, ccfg in (ucfg.get("combos") or {}).items():
                    user_file_combos[cname] = ccfg
            except Exception:
                pass

        for up in UNCENSORED_HOSTED:
            pid = up["id"]
            if pid not in self.providers:
                self.providers[pid] = {
                    "id": pid,
                    "name": up["name"],
                    "url": up["url"],
                    "api_base": up["api_base"],
                    "anthropic_base": "",
                    "openai_compatible": True,
                    "anthropic_compatible": False,
                    "keyless": bool(up.get("keyless")),
                    "flagship": True,
                    "uncensored": True,
                    "auth_mode": "keyless" if up.get("keyless") else "api_key",
                    "supports_tools": True,
                    "abuz_score": int(up.get("abuz_score", 80)),
                    "abuz_grade": "S" if up.get("abuz_score", 80) >= 88 else "A",
                    "default_model": up["models"][0],
                    "models": list(up["models"]),
                    "model_families": ["uncensored", "abliterated", "dolphin", "hermes"],
                    "quota_summary": up["quota"],
                    "free_offer": up["quota"],
                    "env_key": pid.upper().replace("-", "_") + "_API_KEY",
                    "enabled": True,
                }
                self.breakers.setdefault(pid, BreakerState())
            else:
                self.providers[pid]["uncensored"] = True

        for wc in WEB_COOKIE_PROVIDERS:
            pid = wc["id"]
            if pid not in self.providers:
                self.providers[pid] = {
                    "id": pid,
                    "name": wc["name"],
                    "url": wc["url"],
                    "api_base": wc["api_base"],
                    "anthropic_base": "",
                    "openai_compatible": True,
                    "anthropic_compatible": False,
                    "keyless": False,
                    "flagship": False,
                    "uncensored": "uncensored" in wc["name"].lower() or "venice" in pid,
                    "auth_mode": "cookie",
                    "supports_tools": False,
                    "abuz_score": int(wc.get("abuz_score", 80)),
                    "abuz_grade": "A",
                    "default_model": wc["models"][0],
                    "models": list(wc["models"]),
                    "model_families": ["web-cookie", "research"],
                    "quota_summary": wc["quota"],
                    "free_offer": wc["quota"],
                    "notes": wc.get("notes", ""),
                    "env_key": pid.upper().replace("-", "_") + "_COOKIE",
                    "enabled": True,
                }
                self.breakers.setdefault(pid, BreakerState())

        for pid, ccfg in self.cp.load_custom_providers().items():
            self.providers[pid] = {
                "id": pid,
                "name": ccfg.get("name", pid),
                "url": ccfg.get("url", ccfg.get("api_base", "")),
                "api_base": (ccfg.get("api_base") or "").rstrip("/"),
                "anthropic_base": (ccfg.get("anthropic_base") or "").rstrip("/"),
                "openai_compatible": bool(ccfg.get("api_base")),
                "anthropic_compatible": bool(ccfg.get("anthropic_base")),
                "keyless": bool(ccfg.get("keyless", False)),
                "uncensored": bool(ccfg.get("uncensored", False)),
                "auth_mode": ccfg.get("auth_mode") or ("keyless" if ccfg.get("keyless") else "api_key"),
                "supports_tools": bool(ccfg.get("supports_tools", True)),
                "flagship": False,
                "abuz_score": int(ccfg.get("abuz_score", 78)),
                "abuz_grade": "A",
                "default_model": (ccfg.get("models") or [ccfg.get("default_model", "auto")])[0],
                "models": ccfg.get("models") or [ccfg.get("default_model", "auto")],
                "quota_summary": ccfg.get("quota_summary", "Custom provider"),
                "env_key": pid.upper().replace("-", "_") + "_API_KEY",
                "enabled": True,
                "custom": True,
            }
            self.breakers.setdefault(pid, BreakerState())
            if ccfg.get("api_keys"):
                self.key_pools[pid] = [KeySlot(k) for k in self.vault.decrypt_list(ccfg["api_keys"]) if k]

        with db_conn(self.db_path) as conn:
            for pid, keys_json, enabled, cbase, cmodel in conn.execute(
                "SELECT provider_id, api_keys_json, enabled, custom_base, custom_model FROM provider_keys"
            ):
                if pid in self.providers:
                    self.providers[pid]["enabled"] = bool(enabled)
                    if cbase:
                        self.providers[pid]["api_base"] = cbase.rstrip("/")
                    if cmodel:
                        self.providers[pid]["default_model"] = cmodel
                    try:
                        raw_keys = [k.strip() for k in json.loads(keys_json) if isinstance(k, str) and k.strip()]
                        keys = self.vault.decrypt_list(raw_keys)
                        if keys:
                            self.key_pools[pid] = [KeySlot(k) for k in keys]
                        else:
                            self.key_pools.pop(pid, None)
                    except Exception:
                        pass

            base_combos = dict(self.presets.get("combos", {}))
            base_combos["auto/smart"] = {
                "strategy": "smart-routing",
                "description": "Флагманский Smart Routing 2027: Opus 5.6 / Sonnet 5.6 / GPT-6.3 Astra / DeepSeek V4.1 Pro + живой keyless-добой ($0).",
                "token_saver": True,
                "terse": False,
                "cache": True,
                "members": [
                    {"provider": "aclide", "model": "claude-opus-5-6", "role": "tools"},
                    {"provider": "silvr-ai", "model": "claude-sonnet-5-6", "role": "tools"},
                    {"provider": "anthropic", "model": "claude-opus-5-6", "role": "tools"},
                    {"provider": "openai", "model": "gpt-6.3-astra", "role": "tools"},
                    {"provider": "grexlabs", "model": "deepseek-v4.1-pro", "role": "reasoning"},
                    {"provider": "openrouter", "model": "deepseek/deepseek-v4.1-pro:free", "role": "reasoning"},
                    {"provider": "google-ai-studio", "model": "gemini-4-carbon", "role": "reasoning"},
                    {"provider": "claude-web", "model": "claude-sonnet-5-6", "role": "research"},
                    {"provider": "deepseek-web", "model": "deepseek-v4.1-pro", "role": "research"},
                    {"provider": "kilo-ai-gateway", "model": "kilo-auto/free", "role": "keyless"},
                    {"provider": "vireonix", "model": "auto", "role": "keyless"},
                    {"provider": "flm-stonechat", "model": "auto", "role": "keyless"},
                ],
            }
            base_combos["auto/coding"] = {
                "strategy": "fallback",
                "description": "Флагманы для кода и Claude Code: Opus 5.6 → Sonnet 5.6 → GPT-6.3 Astra → DeepSeek V4.1 Pro → GLM-5.4 → Kilo/Vireonix $0.",
                "token_saver": True,
                "terse": False,
                "cache": True,
                "members": [
                    {"provider": "aclide", "model": "claude-opus-5-6"},
                    {"provider": "silvr-ai", "model": "claude-sonnet-5-6"},
                    {"provider": "anthropic", "model": "claude-opus-5-6"},
                    {"provider": "openai", "model": "gpt-6.3-astra"},
                    {"provider": "grexlabs", "model": "deepseek-v4.1-pro"},
                    {"provider": "aihubmix", "model": "glm-5.4-free"},
                    {"provider": "openrouter", "model": "deepseek/deepseek-v4.1-flash:free"},
                    {"provider": "google-ai-studio", "model": "gemini-4-carbon"},
                    {"provider": "kilo-ai-gateway", "model": "kilo-auto/free"},
                    {"provider": "vireonix", "model": "auto"},
                    {"provider": "flm-stonechat", "model": "auto"},
                ],
            }
            base_combos["auto/keyless"] = {
                "strategy": "fallback",
                "description": "Живой Keyless $0 пул — проверенные 200 OK JSON-шлюзы (Kilo AI, Vireonix, FLM Stonechat, TensorNet, Pollinations, deRouter TEE).",
                "token_saver": True,
                "terse": False,
                "cache": True,
                "members": [
                    {"provider": "kilo-ai-gateway", "model": "kilo-auto/free"},
                    {"provider": "vireonix", "model": "auto"},
                    {"provider": "flm-stonechat", "model": "auto"},
                    {"provider": "tensornet-app", "model": "auto"},
                    {"provider": "pollinations", "model": "deepseek-v4.1"},
                    {"provider": "derouter", "model": "coder3101/gemma-4-31B-it-heretic-TEE"},
                    {"provider": "free-ai-api", "model": "auto-coding"},
                ],
            }
            base_combos["auto/fastest"] = {
                "strategy": "race",
                "description": "Hedged TTFT Race ($0): параллельно шлёт запрос в топ-2 живых шлюза и мгновенно отдаёт первый ответ, отменяя второй.",
                "token_saver": True,
                "terse": False,
                "cache": True,
                "members": [
                    {"provider": "kilo-ai-gateway", "model": "kilo-auto/free"},
                    {"provider": "vireonix", "model": "auto"},
                    {"provider": "flm-stonechat", "model": "auto"},
                    {"provider": "tensornet-app", "model": "auto"},
                    {"provider": "groq", "model": "llama-3.3-70b-versatile"},
                ],
            }
            if "auto/abuz" not in base_combos:
                top_abuz = sorted(
                    [p for p in self.providers.values() if p.get("api_base") and p.get("auth_mode") != "cookie"],
                    key=lambda x: (-(x.get("abuz_score") or 0), -(x.get("api_models_count") or 0)),
                )[:8]
                base_combos["auto/abuz"] = {
                    "strategy": "abuz-rank",
                    "description": "Автовыбор лучшего живого бесплатного провайдера по Abuz Score × скорость.",
                    "token_saver": True,
                    "terse": False,
                    "cache": True,
                    "members": [{"provider": p["id"], "model": p.get("default_model", "auto")} for p in top_abuz],
                }
            base_combos["auto/uncensored"] = {
                "strategy": "fallback",
                "description": "Флагманы без цензуры: Venice Uncensored 1.2 → DeepSeek V4.1 Raw → GLM-5.4 Heretic → Hermes 4 405B → Gemma 4 31B Heretic TEE ($0).",
                "token_saver": True,
                "terse": False,
                "cache": True,
                "members": [
                    {"provider": "venice-ai", "model": "venice-uncensored-1.2"},
                    {"provider": "venice-ai", "model": "deepseek-v4.1-flash-uncensored"},
                    {"provider": "openrouter", "model": "cognitivecomputations/dolphin-mistral-24b-venice-edition:free"},
                    {"provider": "chutes-ai", "model": "NousResearch/Hermes-4-405B"},
                    {"provider": "nous-research", "model": "Hermes-4-405B"},
                    {"provider": "mancer-tech", "model": "mytholite"},
                    {"provider": "derouter", "model": "coder3101/gemma-4-31B-it-heretic-TEE"},
                ],
            }
            base_combos.update(user_file_combos)
            for cname, cjson in conn.execute("SELECT name, config_json FROM custom_combos"):
                try:
                    loaded_c = json.loads(cjson)
                    loaded_c["custom"] = True
                    base_combos[cname] = loaded_c
                except Exception:
                    pass
            self.combos = base_combos

            loaded_aliases: dict[str, str] = {}
            for a_name, a_target in conn.execute("SELECT alias, target FROM model_aliases"):
                if a_name and a_target:
                    loaded_aliases[a_name.strip().lower()] = a_target.strip()
            self.aliases = loaded_aliases

    def save_alias(self, alias: str, target: str) -> dict[str, str]:
        al = alias.strip().lower()
        tg = target.strip()
        if not al or not tg:
            raise ValueError("Alias and target are required")
        with db_conn(self.db_path) as conn:
            conn.execute(
                "INSERT INTO model_aliases(alias, target, updated_at) VALUES(?,?,?) "
                "ON CONFLICT(alias) DO UPDATE SET target=excluded.target, updated_at=excluded.updated_at",
                (al, tg, time.time()),
            )
            conn.commit()
        self.aliases[al] = tg
        return {"alias": al, "target": tg}

    def delete_alias(self, alias: str) -> bool:
        al = alias.strip().lower()
        with db_conn(self.db_path) as conn:
            cur = conn.execute("DELETE FROM model_aliases WHERE alias=?", (al,))
            conn.commit()
        self.aliases.pop(al, None)
        return cur.rowcount > 0

    def _emit_event(self, ev: dict[str, Any]) -> None:
        dead: list[asyncio.Queue[dict[str, Any]]] = []
        for q in self.sse_subscribers:
            try:
                q.put_nowait(ev)
            except asyncio.QueueFull:
                dead.append(q)
        for q in dead:
            if q in self.sse_subscribers:
                self.sse_subscribers.remove(q)

    def _make_cache_key(self, tenant: str, model: str, messages: list[dict[str, Any]], temp: Any) -> str:
        raw = json.dumps({"t": tenant, "m": model, "msgs": messages, "temp": temp}, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def _cache_get(self, ckey: str, ttl_sec: int = 3600) -> dict[str, Any] | None:
        try:
            with db_conn(self.db_path) as conn:
                row = conn.execute(
                    "SELECT response_json, provider_id, model, created_at FROM response_cache WHERE cache_key=?",
                    (ckey,),
                ).fetchone()
                if not row or (time.time() - row[3]) > ttl_sec:
                    return None
                conn.execute("UPDATE response_cache SET hits = hits + 1 WHERE cache_key=?", (ckey,))
                conn.commit()
                data = json.loads(row[0])
                data["_iishko"] = {**(data.get("_iishko") or {}), "cache": "HIT", "provider": row[1], "model": row[2], "latency_ms": 1}
                return data
        except Exception:
            return None

    def _cache_put(self, ckey: str, data: dict[str, Any], pid: str, model: str) -> None:
        try:
            # Never cache tool-call responses (side-effect safety!)
            choice = (data.get("choices") or [{}])[0]
            if (choice.get("message") or {}).get("tool_calls"):
                return
            with db_conn(self.db_path) as conn:
                conn.execute(
                    """INSERT OR REPLACE INTO response_cache (cache_key, response_json, provider_id, model, created_at, hits)
                       VALUES (?, ?, ?, ?, ?, 0)""",
                    (ckey, json.dumps(data, ensure_ascii=False), pid, model, time.time()),
                )
                conn.commit()
        except Exception:
            pass

    def save_provider_config(
        self,
        provider_id: str,
        api_keys: list[str] | None = None,
        enabled: bool = True,
        custom_base: str = "",
        custom_model: str = "",
    ) -> dict[str, Any]:
        if provider_id not in self.providers:
            raise KeyError(f"Unknown provider: {provider_id}")
        if api_keys is None:
            cleaned = [s.key for s in (self.key_pools.get(provider_id) or [])]
        else:
            cleaned = [k.strip() for k in api_keys if k and k.strip()]
        enc_keys = self.vault.encrypt_list(cleaned)
        with db_conn(self.db_path) as conn:
            conn.execute(
                """INSERT INTO provider_keys (provider_id, api_keys_json, enabled, custom_base, custom_model, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?)
                   ON CONFLICT(provider_id) DO UPDATE SET
                     api_keys_json=excluded.api_keys_json,
                     enabled=excluded.enabled,
                     custom_base=excluded.custom_base,
                     custom_model=excluded.custom_model,
                     updated_at=excluded.updated_at""",
                (provider_id, json.dumps(enc_keys), int(enabled), custom_base.strip(), custom_model.strip(), time.time()),
            )
        self.providers[provider_id]["enabled"] = bool(enabled)
        if custom_base.strip():
            self.providers[provider_id]["api_base"] = custom_base.strip().rstrip("/")
        if custom_model.strip():
            self.providers[provider_id]["default_model"] = custom_model.strip()
        if cleaned:
            self.key_pools[provider_id] = [KeySlot(k) for k in cleaned]
        else:
            self.key_pools.pop(provider_id, None)
        self.breakers[provider_id] = BreakerState()
        return self.provider_view(provider_id)

    def save_combo(self, name: str, config: dict[str, Any]) -> dict[str, Any]:
        name = name.strip()
        if not name:
            raise ValueError("Combo name required")
        strategy = config.get("strategy", "fallback")
        if strategy not in ("fallback", "round-robin", "smart-routing", "abuz-rank", "cascade", "fusion", "swarm", "race"):
            raise ValueError(f"Unsupported strategy: {strategy}")
        clean = {
            "strategy": strategy,
            "description": str(config.get("description", "")),
            "token_saver": bool(config.get("token_saver", True)),
            "terse": bool(config.get("terse", False)),
            "cache": bool(config.get("cache", True)),
            "members": config.get("members") or [],
            "custom": True,
        }
        with db_conn(self.db_path) as conn:
            conn.execute(
                """INSERT INTO custom_combos (name, config_json, updated_at)
                   VALUES (?, ?, ?)
                   ON CONFLICT(name) DO UPDATE SET config_json=excluded.config_json, updated_at=excluded.updated_at""",
                (name, json.dumps(clean, ensure_ascii=False), time.time()),
            )
            conn.commit()
        self.combos[name] = clean
        return clean

    def delete_combo(self, name: str) -> bool:
        cname = name.strip()
        if not cname:
            return False
        with db_conn(self.db_path) as conn:
            cur = conn.execute("DELETE FROM custom_combos WHERE name=?", (cname,))
            conn.commit()
        deleted = cur.rowcount > 0
        self.reload()
        return deleted

    def reset_circuit(self, provider_id: str) -> None:
        self.breakers[provider_id] = BreakerState()
        for slot in self.key_pools.get(provider_id, []):
            slot.cooldown_until = 0.0
            slot.failures = 0

    def is_provider_ready(self, pid: str) -> bool:
        p = self.providers.get(pid)
        if not p or not p.get("enabled", True):
            return False
        if not p.get("api_base") and not p.get("anthropic_base"):
            return False
        if "{" in (p.get("api_base") or ""):
            return False
        has_keys = bool(self.key_pools.get(pid))
        if not p.get("keyless") and not has_keys:
            return False
        br = self.breakers.get(pid)
        if br and br.state == "OPEN":
            if time.time() >= br.open_until:
                br.state = "HALF_OPEN"
            else:
                return False
        return True

    def _pick_key(self, pid: str) -> KeySlot | None:
        pool = self.key_pools.get(pid)
        if not pool:
            return None
        now = time.time()
        avail = [s for s in pool if s.cooldown_until <= now]
        if avail:
            avail.sort(key=lambda s: (s.uses, s.failures))
            return avail[0]
        return min(pool, key=lambda s: (s.cooldown_until, s.failures))

    def _record_health_sample(self, pid: str, ok: bool, latency_ms: int, status: int) -> None:
        win = self.health_windows.setdefault(pid, deque(maxlen=20))
        win.append((time.time(), ok, latency_ms, status))
        if len(win) >= 3:
            rate = sum(1 for _, o, _, _ in win if o) / len(win)
            if not ok and rate < 0.6:
                self._emit_event({"type": "health_degraded", "ts": time.time(), "provider_id": pid, "success_rate": round(rate * 100, 1), "status": status})

    def _record_success(self, pid: str, slot: KeySlot | None, latency_ms: int = 0) -> None:
        br = self.breakers.setdefault(pid, BreakerState())
        br.state = "CLOSED"
        br.failures = 0
        br.successes += 1
        br.last_error = ""
        if slot:
            slot.uses += 1
            slot.failures = 0
        now = time.time()
        ts = [t for t in self.req_timestamps.get(pid, []) if now - t < 86400]
        ts.append(now)
        self.req_timestamps[pid] = ts
        self._record_health_sample(pid, True, latency_ms, 200)

    def _apply_ratelimit_headers(self, pid: str, slot: KeySlot | None, headers: Any) -> None:
        info = parse_ratelimit_headers(headers)
        if info.get("remaining_requests") is not None or info.get("remaining_tokens") is not None or info.get("preempt"):
            self.ratelimit_telemetry[pid] = {**info, "ts": round(time.time(), 2)}
        if info.get("preempt") and slot:
            cd = float(info.get("cooldown_s") or 10.0)
            target_until = time.time() + cd
            if target_until > slot.cooldown_until:
                slot.cooldown_until = target_until
                self._emit_event({"type": "ratelimit_preempt", "ts": time.time(), "provider_id": pid, "cooldown_s": cd, "reason": info.get("reason", "")})

    async def _dispatch_webhooks(self, event_type: str, summary: str, detail: dict[str, Any]) -> None:
        hooks = self.cp.get_settings().get("webhooks") or []
        if not isinstance(hooks, list) or not hooks:
            return
        payload = {
            "event": event_type,
            "service": "iishkoRouter",
            "text": summary,
            "content": summary,
            "detail": detail,
            "ts": int(time.time()),
        }
        for h in hooks[:10]:
            url = str((h or {}).get("url") or "").strip()
            ok_u, _ = validate_external_url(url)
            if not ok_u:
                continue
            try:
                await self.client.post(url, json=payload, timeout=5.0)
            except Exception:
                pass

    def _record_failure(self, pid: str, slot: KeySlot | None, status: int, err: str, latency_ms: int = 0) -> None:
        now = time.time()
        if slot:
            slot.failures += 1
            if status == 429:
                slot.cooldown_until = now + 60
            elif status in (401, 402, 403):
                slot.cooldown_until = now + 300
        br = self.breakers.setdefault(pid, BreakerState())
        prev_state = br.state
        br.failures += 1
        br.last_error = f"HTTP {status}: {err[:160]}"
        pool = self.key_pools.get(pid) or []
        all_cool = bool(pool) and all(s.cooldown_until > now for s in pool)
        if all_cool or br.failures >= 3 or (status in (401, 402) and len(pool) <= 1):
            br.state = "OPEN"
            br.open_until = now + (120 if status in (401, 402) else 45)
            if prev_state != "OPEN" and now - self._webhook_cooldowns.get(pid, 0.0) >= 60.0:
                self._webhook_cooldowns[pid] = now
                self._emit_event({"type": "circuit_open", "ts": now, "provider_id": pid, "status": status, "error": err[:140]})
                try:
                    loop = asyncio.get_running_loop()
                    loop.create_task(
                        self._dispatch_webhooks(
                            "circuit_open",
                            f"[iishkoRouter] Circuit OPEN for {pid} (HTTP {status}): {err[:120]}",
                            {"provider_id": pid, "status": status, "error": err[:160]},
                        )
                    )
                except RuntimeError:
                    pass
        self._record_health_sample(pid, False, latency_ms, status)

    def get_health_monitor(self) -> dict[str, Any]:
        now = time.time()
        items: list[dict[str, Any]] = []
        for pid, p in self.providers.items():
            br = self.breakers.get(pid) or BreakerState()
            win = list(self.health_windows.get(pid) or [])
            if not win and br.state == "CLOSED" and not (self.key_pools.get(pid) or p.get("keyless")):
                continue
            total = len(win)
            ok_cnt = sum(1 for _, o, _, _ in win if o)
            avg_lat = int(sum(lat for _, o, lat, _ in win if o) / ok_cnt) if ok_cnt else int(p.get("latency_ms") or 0)
            rate = round((ok_cnt / total) * 100, 1) if total else (100.0 if br.state == "CLOSED" else 0.0)
            status_lbl = "open" if br.state == "OPEN" else ("degraded" if (total >= 2 and rate < 75.0) or br.state == "HALF_OPEN" else "healthy")
            items.append(
                {
                    "provider_id": pid,
                    "name": p.get("name", pid),
                    "auth_mode": p.get("auth_mode") or ("keyless" if p.get("keyless") else "api_key"),
                    "breaker": br.state,
                    "status": status_lbl,
                    "samples": total,
                    "success_rate": rate,
                    "avg_latency_ms": avg_lat,
                    "cooldown_sec": max(0, int(br.open_until - now)) if br.state == "OPEN" else 0,
                    "last_error": br.last_error,
                    "ready": self.is_provider_ready(pid),
                }
            )
        items.sort(key=lambda x: (0 if x["status"] == "open" else (1 if x["status"] == "degraded" else 2), -x["samples"], x["name"].lower()))
        return {
            "healthy": sum(1 for i in items if i["status"] == "healthy"),
            "degraded": sum(1 for i in items if i["status"] == "degraded"),
            "open": sum(1 for i in items if i["status"] == "open"),
            "items": items[:40],
        }

    def _log_telemetry(
        self,
        *,
        combo: str,
        strategy: str,
        provider_id: str,
        model: str,
        protocol: str,
        status_code: int,
        ok: bool,
        latency_ms: int,
        prompt_tokens: int = 0,
        completion_tokens: int = 0,
        saved_tokens: int = 0,
        cache_hit: bool = False,
        decision: str = "",
    ) -> None:
        ts = time.time()
        ev = {
            "ts": ts,
            "combo": combo,
            "strategy": strategy,
            "provider_id": provider_id,
            "model": model,
            "protocol": protocol,
            "status_code": status_code,
            "ok": int(ok),
            "latency_ms": latency_ms,
            "saved_tokens": saved_tokens,
            "cache_hit": int(cache_hit),
            "decision": decision[:240],
        }
        self._emit_event(ev)
        try:
            with db_conn(self.db_path) as conn:
                conn.execute(
                    """INSERT INTO telemetry
                       (ts, combo, strategy, provider_id, model, protocol, status_code, ok, latency_ms,
                        prompt_tokens, completion_tokens, saved_tokens, cache_hit, decision)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        ts, combo, strategy, provider_id, model, protocol, status_code, int(ok),
                        latency_ms, prompt_tokens, completion_tokens, saved_tokens, int(cache_hit), decision[:240],
                    ),
                )
                conn.commit()
        except Exception:
            pass

    def effective_reliability(self, pid: str) -> tuple[float, int]:
        """Return (empirical_reliability_0_100, effective_ttft_ms) from real runtime + 24h probe data.

        Falls back to static abuz_score only when neither in-process requests nor docs/status.json
        telemetry exist for this provider. Open circuit breakers are strictly capped at 10.0.
        """
        p = self.providers.get(pid) or {}
        br = self.breakers.get(pid) or BreakerState()
        hw = list(self.health_windows.get(pid) or [])
        st = self.live_status_map.get(pid) or {}

        # Runtime sliding window metrics
        rt_score: float | None = None
        rt_lat: int | None = None
        if hw:
            ok_cnt = sum(1 for _, o, _, _ in hw if o)
            ok_rate = 100.0 * ok_cnt / len(hw)
            ok_lats = sorted(int(lat) for _, o, _, lat in hw if o and lat > 0)
            rt_lat = ok_lats[len(ok_lats) // 2] if ok_lats else None
            lat_bonus = max(0.0, min(20.0, 20.0 * (6000.0 - float(rt_lat or 3000)) / 5600.0)) if ok_cnt else 0.0
            rt_score = ok_rate * 0.80 + lat_bonus

        # Hourly 24h status.json empirical baseline
        st_score = float(st["reliability_score"]) if st.get("reliability_score") is not None else None
        st_ttft = int(st["median_ttft_ms"]) if st.get("median_ttft_ms") is not None else None

        if rt_score is not None and st_score is not None:
            # Weight runtime observations higher as sample count grows (up to 70% runtime / 30% 24h)
            w_rt = min(0.70, 0.25 + 0.10 * len(hw))
            score = rt_score * w_rt + st_score * (1.0 - w_rt)
        elif rt_score is not None:
            score = rt_score
        elif st_score is not None:
            score = st_score
        else:
            score = float(p.get("abuz_score") or 50.0)

        if br.state == "OPEN" and br.open_until > time.time():
            score = min(score, 10.0)

        eff_lat = rt_lat or st_ttft or int(p.get("latency_ms") or 2000)
        return round(max(0.0, min(100.0, score)), 1), int(eff_lat)

    def provider_view(self, pid: str) -> dict[str, Any]:
        p = self.providers[pid]
        br = self.breakers.get(pid) or BreakerState()
        keys = self.key_pools.get(pid) or []
        now = time.time()
        hist = self.req_timestamps.get(pid, [])
        rpm_now = sum(1 for t in hist if now - t < 60)
        win_5h = sum(1 for t in hist if now - t < 18000)
        win_24h = sum(1 for t in hist if now - t < 86400)
        hw = list(self.health_windows.get(pid) or [])
        health_rate = round(100.0 * sum(1 for _, o, _, _ in hw if o) / len(hw), 1) if hw else 100.0
        st = self.live_status_map.get(pid) or {}
        rel_score, eff_ttft = self.effective_reliability(pid)
        return {
            **p,
            "auth_mode": p.get("auth_mode") or ("keyless" if p.get("keyless") else "api_key"),
            "supports_tools": bool(p.get("supports_tools", p.get("auth_mode") != "cookie")),
            "configured": bool(keys) or bool(p.get("keyless")),
            "key_count": len(keys),
            "ready": self.is_provider_ready(pid),
            "breaker": br.state,
            "breaker_error": br.last_error,
            "breaker_cooldown_sec": max(0, int(br.open_until - now)) if br.state == "OPEN" else 0,
            "health_rate": health_rate,
            "reliability_score": rel_score,
            "uptime_24h_pct": st.get("uptime_24h_pct"),
            "median_ttft_ms": st.get("median_ttft_ms") or eff_ttft,
            "avg_tokens_per_sec": st.get("avg_tokens_per_sec"),
            "rpm_current": rpm_now,
            "req_5h": win_5h,
            "req_24h": win_24h,
        }

    def list_providers(self, q: str = "", only_configured: bool = False, only_keyless: bool = False) -> list[dict[str, Any]]:
        ql = q.strip().lower()
        out = []
        for pid in self.providers:
            v = self.provider_view(pid)
            if only_configured and not v["configured"]:
                continue
            if only_keyless and not v["keyless"]:
                continue
            if ql:
                hay = " ".join([
                    v["id"], v["name"], v.get("free_offer", ""), v.get("quota_summary", ""),
                    v.get("auth_mode", ""),
                    " ".join(v.get("models") or []), " ".join(v.get("model_families") or []),
                ]).lower()
                if ql not in hay:
                    continue
            out.append(v)
        verified_rank = {pid: idx for idx, pid in enumerate(VERIFIED_KEYLESS_PRIORITY)}

        def _sort_key(x: dict[str, Any]) -> tuple[Any, ...]:
            pid = x["id"]
            if x["ready"] and x.get("key_count", 0) > 0:
                tier = 0
                sub = -(x.get("abuz_score") or 0)
            elif x["ready"] and pid in verified_rank:
                tier = 1
                sub = verified_rank[pid]
            elif x["ready"]:
                tier = 2
                sub = -(x.get("abuz_score") or 0)
            else:
                tier = 3
                sub = -(x.get("abuz_score") or 0)
            return (tier, sub, 0 if x["keyless"] else 1, x["name"].lower())

        out.sort(key=_sort_key)
        return out

    def get_telemetry(self, limit: int = 50) -> dict[str, Any]:
        with db_conn(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = [dict(r) for r in conn.execute("SELECT * FROM telemetry ORDER BY id DESC LIMIT ?", (limit,))]
            agg = dict(
                conn.execute(
                    """SELECT COUNT(*) as total_calls,
                              COALESCE(SUM(ok), 0) as ok_calls,
                              COALESCE(SUM(prompt_tokens), 0) as prompt_tokens,
                              COALESCE(SUM(completion_tokens), 0) as completion_tokens,
                              COALESCE(SUM(saved_tokens), 0) as saved_tokens,
                              COALESCE(SUM(cache_hit), 0) as cache_hits,
                              COALESCE(AVG(CASE WHEN ok=1 THEN latency_ms END), 0) as avg_latency_ms
                       FROM telemetry"""
                ).fetchone()
            )
            cache_rows = conn.execute("SELECT COUNT(*) FROM response_cache").fetchone()[0]
        ready_count = sum(1 for pid in self.providers if self.is_provider_ready(pid))
        cookie_count = sum(1 for p in self.providers.values() if p.get("auth_mode") == "cookie")
        open_breakers = [
            {"provider": pid, "error": b.last_error, "cooldown_sec": max(0, int(b.open_until - time.time()))}
            for pid, b in self.breakers.items()
            if b.state == "OPEN" and b.open_until > time.time()
        ]
        # Estimated paid API cost saved ($3/1M input + $15/1M output equivalent)
        pt = int(agg.get("prompt_tokens") or 0)
        ct = int(agg.get("completion_tokens") or 0)
        st = int(agg.get("saved_tokens") or 0)
        saved_usd = round(((pt + st) * 3.0 + ct * 15.0) / 1_000_000.0, 2)
        podium = sorted(
            [self.provider_view(pid) for pid in self.providers],
            key=lambda x: (-(x.get("abuz_score") or 0), -(x.get("api_models_count") or 0), x.get("latency_ms") or 99999),
        )[:12]
        return {
            "summary": {
                **agg,
                "saved_usd_est": saved_usd,
                "cache_entries": cache_rows,
                "total_providers": len(self.providers),
                "ready_providers": ready_count,
                "cookie_providers": cookie_count,
                "combos_count": len(self.combos),
                "open_breakers": open_breakers,
            },
            "podium": podium,
            "recent": rows,
        }

    def _classify_task(self, messages: list[dict[str, Any]], has_tools: bool) -> dict[str, Any]:
        last_txt = " ".join(str(m.get("content", "")) for m in messages[-3:])
        if has_tools:
            return {"task_type": "tool_calling", "desired_role": "tools", "exclude_cookies": True, "reason": "Request contains tools/functions -> API-only tool-capable lane"}
        if re.search(r"```|\b(def |class |function |import |SELECT |traceback|bug|refactor|patch|typescript|dockerfile)\b", last_txt, re.I):
            return {"task_type": "coding", "desired_role": "tools", "exclude_cookies": True, "reason": "Code / patch prompt -> high-throughput coding API pool"}
        if re.search(r"\b(uncensored|roleplay|raw|unfiltered|без цензуры|ролеплей)\b", last_txt, re.I):
            return {"task_type": "uncensored", "desired_role": "uncensored", "exclude_cookies": False, "reason": "Unfiltered prompt -> uncensored open-weights pool"}
        if len(last_txt) > 900 or re.search(r"\b(analyz|architect|prove|compare|plan|step by step|почему|разбери|сравни|архитектур)\b", last_txt, re.I):
            return {"task_type": "reasoning", "desired_role": "reasoning", "exclude_cookies": False, "reason": "Complex reasoning / architecture -> flagship reasoning pool"}
        return {"task_type": "research", "desired_role": "research", "exclude_cookies": True, "reason": "Research / general query -> fast free API pool"}

    def _resolve_targets(self, model_req: str, messages: list[dict[str, Any]], has_tools: bool) -> tuple[str, str, bool, bool, bool, list[dict[str, Any]], str]:
        req_clean = model_req.strip()
        # 1. Persistent user-configured model alias
        aliased = self.aliases.get(req_clean.lower())
        if aliased and aliased.lower() != req_clean.lower():
            return self._resolve_targets(aliased, messages, has_tools)

        # 1b. Conditional Routing Rules (prompt length / regex / tools / client header)
        rule_note = ""
        if req_clean in ("auto/smart", "auto/coding", "auto/abuz", "auto/free", "auto"):
            st_rules = self.cp.get_settings().get("routing_rules")
            rule_target, r_reason = evaluate_routing_rules(st_rules, messages, has_tools)
            if rule_target and rule_target in self.combos and rule_target != req_clean:
                req_clean = rule_target
                rule_note = f"{r_reason} | "

        # 2. Named combo
        if req_clean in self.combos:
            c = self.combos[req_clean]
            strategy = c.get("strategy", "fallback")
            members = list(c.get("members") or [])
            decision = f"{rule_note}combo={req_clean} strategy={strategy}"
            settings = self.cp.get_settings()
            excluded_lanes: list[str] = []

            policy = settings.get("routing_policy") or {}
            rot_override = str(policy.get("rotation_mode") or "combo-default")
            eff_strategy = strategy if rot_override == "combo-default" else rot_override
            quarantine = set(settings.get("spoof_quarantine") or [])
            if policy.get("reject_spoofed_models", False) and quarantine:
                members = [m for m in members if m.get("provider") not in quarantine]

            if eff_strategy == "smart-routing":
                cls = self._classify_task(messages, has_tools)
                desired = cls["desired_role"]
                if desired == "uncensored" and "auto/uncensored" in self.combos:
                    members = list(self.combos["auto/uncensored"].get("members") or []) + members
                if cls["exclude_cookies"] and settings.get("smart_exclude_cookies_on_tools", True):
                    kept = []
                    for m in members:
                        p = self.providers.get(m["provider"]) or {}
                        if p.get("auth_mode") == "cookie" or p.get("supports_tools") is False:
                            excluded_lanes.append(m["provider"])
                        else:
                            kept.append(m)
                    members = kept
                members.sort(key=lambda m: (0 if m.get("role") == desired else (1 if m.get("role") != "keyless" else 2)))
                decision = f"smart-routing task={cls['task_type']} pool={desired} excl={len(excluded_lanes)}"
                self._last_smart_meta = {**cls, "combo": req_clean, "excluded_lanes": excluded_lanes}
            elif eff_strategy in ("abuz-rank", "weighted-abuz"):
                members.sort(
                    key=lambda m: (
                        -self.effective_reliability(m["provider"])[0],
                        self.effective_reliability(m["provider"])[1],
                    )
                )
                decision = f"{eff_strategy} empirical reliability x TTFT"
            elif eff_strategy == "least-latency":
                members.sort(
                    key=lambda m: (
                        self.effective_reliability(m["provider"])[1],
                        -self.effective_reliability(m["provider"])[0],
                    )
                )
                decision = "least-latency empirical TTFT fastest-first"
            elif eff_strategy == "round-robin" and members:
                idx = self.rr_cursor.get(req_clean, 0) % len(members)
                self.rr_cursor[req_clean] = idx + 1
                members = members[idx:] + members[:idx]
                decision = f"round-robin offset={idx}"
            elif eff_strategy == "sticky-session":
                decision = "sticky-session kv-cache affinity"
            elif eff_strategy == "hedged-race":
                members.sort(key=lambda m: self.effective_reliability(m["provider"])[1])
                decision = "hedged-race fastest-2 parallel"

            ready_members = [m for m in members if self.is_provider_ready(m["provider"])]
            seen_p = {m["provider"] for m in ready_members}
            if policy.get("auto_failover_keyless", True):
                kl_fallbacks = sorted(
                    self.combos.get("auto/keyless", {}).get("members", []),
                    key=lambda fm: (-self.effective_reliability(fm["provider"])[0], self.effective_reliability(fm["provider"])[1]),
                )
                for fallback_m in kl_fallbacks:
                    if fallback_m["provider"] not in seen_p and self.is_provider_ready(fallback_m["provider"]):
                        if not (policy.get("reject_spoofed_models", False) and fallback_m["provider"] in quarantine):
                            ready_members.append(fallback_m)
                            seen_p.add(fallback_m["provider"])
            max_hops = max(1, min(int(policy.get("max_fallback_hops") or 6), 12))
            ready_members = ready_members[:max_hops]
            return req_clean, eff_strategy, bool(c.get("token_saver", True)), bool(c.get("terse", False)), bool(c.get("cache", True)), ready_members, decision

        # 3. Direct provider/model route
        if "/" in req_clean:
            pid, mid = req_clean.split("/", 1)
            if pid in self.providers:
                return req_clean, "direct", True, False, True, [{"provider": pid, "model": mid}], f"direct={pid}/{mid}"

        # 4. Exact or fuzzy match across ready providers
        ml = req_clean.lower()
        family_tokens = [tok for tok in re.split(r"[-_./:\s]+", ml) if len(tok) >= 3 and tok not in {"latest", "preview", "chat", "instruct"}]
        matched: list[dict[str, Any]] = []
        for pid, p in self.providers.items():
            if not self.is_provider_ready(pid):
                continue
            pmodels = p.get("models") or []
            pfams = [f.lower() for f in (p.get("model_families") or [])]
            exact_m = next((m for m in pmodels if ml in m.lower()), None)
            if exact_m:
                matched.append({"provider": pid, "model": exact_m, "_match": 2})
                continue
            if any(ml in f for f in pfams) or (family_tokens and any(tok in pfams for tok in family_tokens[:2])):
                chosen_m = next((m for m in pmodels if any(tok in m.lower() for tok in family_tokens)), p.get("default_model") or req_clean)
                matched.append({"provider": pid, "model": chosen_m, "_match": 1})
        if matched:
            matched.sort(key=lambda m: (-m["_match"], -((self.providers.get(m["provider"]) or {}).get("abuz_score") or 50)))
            clean_matched = [{"provider": m["provider"], "model": m["model"]} for m in matched[:8]]
            return req_clean, "abuz-rank", True, False, True, clean_matched, f"model-match={req_clean} ({len(matched)} ready)"

        # 5. Smart client-model intent routing (Claude Code / Cursor / Codex sending Opus 5.6, GPT-6.3 Astra, Gemini 4, etc.)
        if any(k in ml for k in ("opus", "astra", "carbon", "o3", "o1", "r1", "reason", "grok-4.7", "deepseek-v4.1-pro")):
            return self._resolve_targets("auto/smart" if "auto/smart" in self.combos else "auto/abuz", messages, has_tools)
        if any(k in ml for k in ("claude", "sonnet", "codex", "gpt-6", "gpt-5", "sol", "kimi-k3", "glm-5", "deepseek-v4")):
            return self._resolve_targets("auto/coding" if "auto/coding" in self.combos else "auto/free", messages, has_tools)
        return self._resolve_targets("auto/free", messages, has_tools)

    async def _call_openai_upstream(self, pid: str, model: str, oai_payload: dict[str, Any]) -> tuple[int, dict[str, Any] | None, str, int]:
        p = self.providers[pid]
        base = (p.get("api_base") or "").rstrip("/")
        if not base:
            return 400, None, "Provider has no OpenAI api_base", 0
        url = base if base.endswith("/chat/completions") else f"{base}/chat/completions"

        pool_len = len(self.key_pools.get(pid) or [])
        max_key_tries = min(max(pool_len, 1), 3)
        last_st, last_err, last_lat = 401, "No API key configured", 0

        for _attempt in range(max_key_tries):
            slot = self._pick_key(pid)
            headers = {"Content-Type": "application/json", "User-Agent": "iishkoRouter/3.0"}
            if slot and slot.key:
                if p.get("auth_mode") == "cookie":
                    headers["Cookie"] = slot.key
                else:
                    headers["Authorization"] = f"Bearer {slot.key}"
            elif not p.get("keyless"):
                return 401, None, "No API key configured", 0

            body = {**oai_payload, "model": model, "stream": False}
            t0 = time.perf_counter()
            try:
                r = await self.client.post(url, headers=headers, json=body)
                lat = int((time.perf_counter() - t0) * 1000)
                self._apply_ratelimit_headers(pid, slot, r.headers)
                if r.status_code == 200:
                    data = r.json()
                    if isinstance(data, dict) and data.get("error") and not data.get("choices"):
                        err = str(data.get("error"))[:240]
                        self._record_failure(pid, slot, 502, err, latency_ms=lat)
                        last_st, last_err, last_lat = 502, err, lat
                        continue
                    self._record_success(pid, slot, latency_ms=lat)
                    return 200, data, "", lat
                err = r.text[:240]
                self._record_failure(pid, slot, r.status_code, err, latency_ms=lat)
                last_st, last_err, last_lat = r.status_code, err, lat
                # Rotate to next key in pool on auth/rate-limit errors
                if r.status_code in (401, 403, 429) and pool_len > 1:
                    continue
                return r.status_code, None, err, lat
            except Exception as exc:
                lat = int((time.perf_counter() - t0) * 1000)
                self._record_failure(pid, slot, 502, str(exc), latency_ms=lat)
                return 502, None, str(exc), lat

        return last_st, None, last_err, last_lat

    async def _stream_openai_upstream(self, pid: str, model: str, oai_payload: dict[str, Any]) -> tuple[int, AsyncIterator[str] | None, str]:
        p = self.providers[pid]
        base = (p.get("api_base") or "").rstrip("/")
        if not base:
            return 400, None, "Provider has no OpenAI api_base"
        url = base if base.endswith("/chat/completions") else f"{base}/chat/completions"

        pool_len = len(self.key_pools.get(pid) or [])
        max_key_tries = min(max(pool_len, 1), 3)
        last_st, last_err = 401, "No API key configured"

        for _attempt in range(max_key_tries):
            slot = self._pick_key(pid)
            headers = {"Content-Type": "application/json", "User-Agent": "iishkoRouter/4.0"}
            if slot and slot.key:
                if p.get("auth_mode") == "cookie":
                    headers["Cookie"] = slot.key
                else:
                    headers["Authorization"] = f"Bearer {slot.key}"
            elif not p.get("keyless"):
                return 401, None, "No API key configured"

            body = {**oai_payload, "model": model, "stream": True}
            req = self.client.build_request("POST", url, headers=headers, json=body)
            try:
                resp = await self.client.send(req, stream=True)
                self._apply_ratelimit_headers(pid, slot, resp.headers)
                if resp.status_code != 200:
                    err_txt = (await resp.aread()).decode("utf-8", errors="ignore")[:240]
                    await resp.aclose()
                    self._record_failure(pid, slot, resp.status_code, err_txt)
                    last_st, last_err = resp.status_code, err_txt
                    if resp.status_code in (401, 403, 429) and pool_len > 1:
                        continue
                    return resp.status_code, None, err_txt

                # Pre-first-chunk validation: peek first non-empty line to catch empty/JSON-error 200 streams
                aiter = resp.aiter_lines()
                first_lines: list[str] = []
                first_non_empty = ""
                try:
                    async for ln in aiter:
                        first_lines.append(ln)
                        if ln.strip():
                            first_non_empty = ln.strip()
                            break
                except Exception as exc:
                    await resp.aclose()
                    self._record_failure(pid, slot, 502, str(exc))
                    return 502, None, str(exc)

                if not first_non_empty:
                    await resp.aclose()
                    self._record_failure(pid, slot, 502, "Empty SSE stream")
                    return 502, None, "Empty SSE stream"
                if first_non_empty.startswith("{") and '"error"' in first_non_empty and '"choices"' not in first_non_empty:
                    await resp.aclose()
                    self._record_failure(pid, slot, 502, first_non_empty[:200])
                    return 502, None, first_non_empty[:200]

                async def _gen(_resp=resp, _aiter=aiter, _first=first_lines, _slot=slot) -> AsyncIterator[str]:
                    try:
                        for fl in _first:
                            yield fl
                        async for line in _aiter:
                            yield line
                        self._record_success(pid, _slot)
                    finally:
                        await _resp.aclose()

                return 200, _gen(), ""
            except Exception as exc:
                self._record_failure(pid, slot, 502, str(exc))
                return 502, None, str(exc)

        return last_st, None, last_err

    async def _stream_anthropic_upstream(self, pid: str, model: str, anth_payload: dict[str, Any]) -> tuple[int, AsyncIterator[bytes] | None, str]:
        p = self.providers[pid]
        abase = (p.get("anthropic_base") or "").rstrip("/")
        if not abase:
            return 400, None, "Provider has no anthropic_base"
        url = abase if abase.endswith("/v1/messages") else f"{abase}/v1/messages"

        pool_len = len(self.key_pools.get(pid) or [])
        max_key_tries = min(max(pool_len, 1), 3)
        last_st, last_err = 401, "No API key configured"

        for _attempt in range(max_key_tries):
            slot = self._pick_key(pid)
            headers = {"Content-Type": "application/json", "anthropic-version": "2023-06-01", "User-Agent": "iishkoRouter/3.0"}
            if slot and slot.key:
                headers["x-api-key"] = slot.key
                headers["Authorization"] = f"Bearer {slot.key}"
            elif not p.get("keyless"):
                return 401, None, "No API key configured"

            body = {**anth_payload, "model": model, "stream": True}
            req = self.client.build_request("POST", url, headers=headers, json=body)
            try:
                resp = await self.client.send(req, stream=True)
                if resp.status_code != 200:
                    err_txt = (await resp.aread()).decode("utf-8", errors="ignore")[:240]
                    await resp.aclose()
                    self._record_failure(pid, slot, resp.status_code, err_txt)
                    last_st, last_err = resp.status_code, err_txt
                    if resp.status_code in (401, 403, 429) and pool_len > 1:
                        continue
                    return resp.status_code, None, err_txt

                aiter = resp.aiter_lines()
                first_lines: list[str] = []
                first_non_empty = ""
                try:
                    async for ln in aiter:
                        first_lines.append(ln)
                        if ln.strip():
                            first_non_empty = ln.strip()
                            break
                except Exception as exc:
                    await resp.aclose()
                    self._record_failure(pid, slot, 502, str(exc))
                    return 502, None, str(exc)

                if not first_non_empty or (first_non_empty.startswith("{") and '"error"' in first_non_empty):
                    await resp.aclose()
                    self._record_failure(pid, slot, 502, first_non_empty[:200] or "Empty Anthropic SSE stream")
                    last_st, last_err = 502, first_non_empty[:200] or "Empty Anthropic SSE stream"
                    continue

                async def _bgen(_resp=resp, _aiter=aiter, _first=first_lines, _slot=slot) -> AsyncIterator[bytes]:
                    try:
                        for fl in _first:
                            yield (fl + "\n").encode("utf-8")
                        async for line in _aiter:
                            yield (line + "\n").encode("utf-8")
                        self._record_success(pid, _slot)
                    finally:
                        await _resp.aclose()

                return 200, _bgen(), ""
            except Exception as exc:
                self._record_failure(pid, slot, 502, str(exc))
                return 502, None, str(exc)

        return last_st, None, last_err

    @staticmethod
    def _unwrap_json_fence(data: dict[str, Any]) -> None:
        choices = data.get("choices") or []
        if not choices or not isinstance(choices[0], dict):
            return
        msg = choices[0].get("message")
        if not isinstance(msg, dict) or not isinstance(msg.get("content"), str):
            return
        txt = msg["content"].strip()
        m = re.match(r"^```(?:json)?\s*\n(.*?)\n```$", txt, re.S | re.I)
        if m:
            inner = m.group(1).strip()
            try:
                json.loads(inner)
                msg["content"] = inner
            except Exception:
                pass

    def _check_combo_admission(self, combo: str, tenant_id: str) -> tuple[bool, str, dict[str, Any]]:
        settings = self.cp.get_settings()
        max_conc = int(settings.get("max_concurrency_per_key") or 0)
        if max_conc > 0 and self.active_inflight.get(tenant_id, 0) >= max_conc:
            return False, f"Concurrency limit exceeded ({max_conc} active requests for key)", {}
        budgets = self.cp.get_combo_budgets()
        b = budgets.get(combo) or {}
        max_calls = int(b.get("max_calls_day") or 0)
        max_cost = float(b.get("max_cost_usd_day") or 0.0)
        if max_calls > 0 or max_cost > 0:
            since = time.time() - 86400
            with db_conn(self.db_path) as conn:
                row = conn.execute(
                    "SELECT COUNT(*), COALESCE(SUM(prompt_tokens),0), COALESCE(SUM(completion_tokens),0) FROM telemetry WHERE combo=? AND ts>=?",
                    (combo, since),
                ).fetchone()
            calls_today = int(row[0] or 0)
            est_cost = (int(row[1] or 0) * 3.0 + int(row[2] or 0) * 15.0) / 1_000_000.0
            if max_calls > 0 and calls_today >= max_calls:
                return False, f"Combo '{combo}' daily call ceiling reached ({calls_today}/{max_calls})", b
            if max_cost > 0 and est_cost >= max_cost:
                return False, f"Combo '{combo}' daily cost ceiling reached (${est_cost:.2f}/${max_cost:.2f})", b
        return True, "", b

    async def _run_fusion(self, targets: list[dict[str, Any]], oai_payload: dict[str, Any], combo: str, saved: int) -> dict[str, Any]:
        panel = targets[:3]
        results = await asyncio.gather(*(self._call_openai_upstream(m["provider"], m["model"], oai_payload) for m in panel))
        good = [
            (m["provider"], m["model"], data, lat)
            for m, (st, data, _, lat) in zip(panel, results)
            if st == 200 and data and (((data.get("choices") or [{}])[0].get("message") or {}).get("content") or "").strip()
        ]
        if not good:
            raise RuntimeError("Fusion panel failed across all healthy providers")
        if len(good) == 1:
            pid, mid, data, lat = good[0]
            self._log_telemetry(combo=combo, strategy="fusion", provider_id=pid, model=mid, protocol="openai", status_code=200, ok=True, latency_ms=lat, saved_tokens=saved, decision="fusion single survivor")
            data["_iishko"] = {"provider": pid, "model": mid, "strategy": "fusion", "panel_ok": 1, "saved_tokens": saved}
            return data

        judge_pid, judge_mid, _, _ = good[0]
        user_q = next((str(m.get("content", "")) for m in reversed(oai_payload.get("messages", [])) if m.get("role") == "user"), "")
        candidates = "\n\n".join(f"### Candidate {i+1} ({pid}/{mid}):\n{((d.get('choices') or [{}])[0].get('message') or {}).get('content', '')}" for i, (pid, mid, d, _) in enumerate(good))
        st, jdata, _, jlat = await self._call_openai_upstream(
            judge_pid, judge_mid,
            {"messages": [{"role": "system", "content": "Synthesize the strongest, most accurate final answer from the candidates below. Output ONLY the final answer."}, {"role": "user", "content": f"Request:\n{user_q}\n\n{candidates}"}], "temperature": 0.2},
        )
        if st == 200 and jdata:
            self._log_telemetry(combo=combo, strategy="fusion", provider_id=judge_pid, model=judge_mid, protocol="openai", status_code=200, ok=True, latency_ms=jlat, saved_tokens=saved, decision=f"fusion panel={len(good)}")
            jdata["_iishko"] = {"provider": judge_pid, "model": judge_mid, "strategy": "fusion", "panel_ok": len(good), "saved_tokens": saved}
            return jdata
        return good[0][2]

    async def _run_swarm(self, targets: list[dict[str, Any]], oai_payload: dict[str, Any], combo: str, saved: int, budget_cfg: dict[str, Any] | None = None) -> dict[str, Any]:
        """5-Stage Hierarchical Swarm: Gatekeeper (AutoScale) -> Manager -> Parallel Workers -> Audit -> Synthesis."""
        if len(targets) < 2:
            return await self.chat_completions({**oai_payload, "model": "auto/free", "stream": False})  # type: ignore[return-value]
        t_start = time.perf_counter()
        run_id = f"sw_{secrets.token_hex(4)}"
        manager = next((m for m in targets if m.get("role") == "manager"), targets[0])
        workers = [m for m in targets if m is not manager][:3] or [manager]
        auditor = workers[-1]
        user_q = next((str(m.get("content", "")) for m in reversed(oai_payload.get("messages", [])) if m.get("role") == "user"), "")
        mgr_thinking = (budget_cfg or {}).get("manager_thinking", "high")
        wrk_thinking = (budget_cfg or {}).get("worker_thinking", "medium")
        stages: list[dict[str, Any]] = []

        def _stage(name: str, status: str, detail: str, ms: int = 0) -> None:
            item = {"stage": name, "status": status, "detail": detail, "ms": ms}
            stages.append(item)
            self._emit_event({"type": "swarm_stage", "run_id": run_id, "combo": combo, **item})

        # Stage 1: Gatekeeper (AutoScale complexity triage)
        q_len = len(user_q)
        if q_len < 120 and not re.search(r"\b(and|also|compare|architect|full|multiple|step|сравни|архитектур|и еще)\b", user_q, re.I):
            complexity, target_workers = "simple", 1
        elif q_len < 420:
            complexity, target_workers = "medium", 2
        else:
            complexity, target_workers = "hard", 3
        _stage("gatekeeper", "ok", f"complexity={complexity} autoscale_workers={target_workers}", 1)

        # Stage 2: Manager (plan & split subtasks)
        st, pdata, _, plat = await self._call_openai_upstream(
            manager["provider"], manager["model"],
            {
                "messages": [
                    {"role": "system", "content": f"You are Swarm Manager (thinking={mgr_thinking}). Split the request into exactly {target_workers} independent, concise subtasks as a JSON array of strings. Output ONLY JSON."},
                    {"role": "user", "content": user_q},
                ],
                "temperature": 0.2,
            },
        )
        subtasks: list[str] = []
        if st == 200 and pdata:
            raw = ((pdata.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
            m_arr = re.search(r"\[.*\]", raw, re.S)
            if m_arr:
                try:
                    parsed = json.loads(m_arr.group(0))
                    if isinstance(parsed, list):
                        subtasks = [str(x) for x in parsed[:target_workers] if str(x).strip()]
                except Exception:
                    pass
        if not subtasks:
            subtasks = [user_q] if target_workers == 1 else [f"Core solution: {user_q}", f"Edge cases & checks: {user_q}"][:target_workers]
        _stage("manager", "ok", f"planned {len(subtasks)} subtasks via {manager['provider']} (thinking={mgr_thinking})", plat)

        # Stage 3: Parallel Workers
        w_t0 = time.perf_counter()
        w_res = await asyncio.gather(
            *(
                self._call_openai_upstream(
                    workers[i % len(workers)]["provider"],
                    workers[i % len(workers)]["model"],
                    {
                        "messages": [
                            {"role": "system", "content": f"Swarm Worker #{i+1} (thinking={wrk_thinking}). Solve your assigned subtask accurately."},
                            {"role": "user", "content": sub},
                        ],
                        "temperature": 0.3,
                    },
                )
                for i, sub in enumerate(subtasks)
            )
        )
        w_lat = int((time.perf_counter() - w_t0) * 1000)
        notes = [f"## Worker #{i+1} ({workers[i % len(workers)]['provider']}): {sub}\n{((d.get('choices') or [{}])[0].get('message') or {}).get('content', '')}" for i, (sub, (wst, d, _, _)) in enumerate(zip(subtasks, w_res)) if wst == 200 and d]
        _stage("workers", "ok" if notes else "err", f"{len(notes)}/{len(subtasks)} workers succeeded", w_lat)

        # Stage 4: Audit (review worker notes for gaps/errors when >1 worker)
        audit_note = ""
        if len(notes) >= 2:
            ast, adata, _, alat = await self._call_openai_upstream(
                auditor["provider"], auditor["model"],
                {
                    "messages": [
                        {"role": "system", "content": "You are Swarm Auditor. Briefly list any factual contradictions, missing edge cases, or bugs in the worker notes below (max 4 bullets)."},
                        {"role": "user", "content": f"Request: {user_q}\n\n" + "\n\n".join(notes)},
                    ],
                    "temperature": 0.1,
                    "max_tokens": 250,
                },
            )
            if ast == 200 and adata:
                audit_note = ((adata.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
            _stage("audit", "ok" if audit_note else "skip", f"audited via {auditor['provider']}", alat)
        else:
            _stage("audit", "skip", "single-worker fast path", 0)

        # Stage 5: Synthesis
        synth_prompt = f"Request:\n{user_q}\n\nWorker Outputs:\n" + "\n\n".join(notes)
        if audit_note:
            synth_prompt += f"\n\nAudit Review:\n{audit_note}"
        sst, sdata, _, slat = await self._call_openai_upstream(
            manager["provider"], manager["model"],
            {"messages": [{"role": "system", "content": "Synthesize the worker findings and audit notes into one cohesive, accurate final answer."}, {"role": "user", "content": synth_prompt}], "temperature": 0.2},
        )
        total_lat = int((time.perf_counter() - t_start) * 1000)
        if sst == 200 and sdata:
            _stage("synthesis", "ok", f"synthesized via {manager['provider']}", slat)
            self.cp.save_swarm_run(
                run_id=run_id, combo=combo, prompt_preview=user_q, complexity=complexity,
                worker_count=len(subtasks), stages=stages, final_provider=manager["provider"], latency_ms=total_lat, ok=True,
            )
            self._log_telemetry(combo=combo, strategy="swarm", provider_id=manager["provider"], model=manager["model"], protocol="openai", status_code=200, ok=True, latency_ms=total_lat, saved_tokens=saved, decision=f"swarm5 {complexity} w={len(subtasks)} ok={len(notes)}")
            sdata["_iishko"] = {"provider": manager["provider"], "model": manager["model"], "strategy": "swarm", "run_id": run_id, "complexity": complexity, "stages": stages, "saved_tokens": saved}
            return sdata
        _stage("synthesis", "err", "synthesis failed", slat)
        self.cp.save_swarm_run(
            run_id=run_id, combo=combo, prompt_preview=user_q, complexity=complexity,
            worker_count=len(subtasks), stages=stages, final_provider=manager["provider"], latency_ms=total_lat, ok=False,
        )
        raise RuntimeError("Swarm synthesis failed")

    async def chat_completions(self, payload: dict[str, Any], tenant_id: str = "default") -> dict[str, Any] | tuple[AsyncIterator[bytes], dict[str, str]]:
        req_model = str(payload.get("model") or "auto/abuz")
        stream = bool(payload.get("stream", False))
        raw_messages = list(payload.get("messages") or [])
        has_tools = bool(payload.get("tools"))
        self._last_smart_meta: dict[str, Any] | None = None

        combo, strategy, token_saver, terse, use_cache, targets, decision = self._resolve_targets(req_model, raw_messages, has_tools)
        if not targets:
            raise RuntimeError("No ready providers available. Add a free API key in iishkoRouter dashboard or reset circuit breakers.")

        admitted, adm_err, budget_cfg = self._check_combo_admission(combo, tenant_id)
        if not admitted:
            raise PermissionError(adm_err)

        settings = self.cp.get_settings()
        gr = evaluate_guardrails(raw_messages, settings.get("guardrails") or {})
        if gr["blocked"]:
            raise PermissionError(gr["reason"])
        safe_messages, payload, _pp_actions = apply_prompt_policy(gr["messages"], payload, settings.get("prompt_policy") or {})
        eff_token_saver = bool(token_saver and settings.get("token_saver", True))
        eff_terse = bool(terse or settings.get("terse_mode", False))
        eff_yagni = bool(settings.get("yagni_mode", False))
        eff_cache = bool(use_cache and settings.get("cache_enabled", True))
        max_out_cap = int(budget_cfg.get("max_output_tokens") or settings.get("max_output_tokens") or 0)
        wants_json = isinstance(payload.get("response_format"), dict) and payload["response_format"].get("type") in ("json_object", "json_schema")

        compacted_msgs, saved_tokens = compact_openai_messages(
            safe_messages,
            enable_tool_compact=eff_token_saver,
            terse=eff_terse,
            yagni=eff_yagni,
            recall_store=self.recall_store,
        )

        # Tenant-isolated direct hash cache (never hits on streaming or tool calls)
        ckey = None
        if eff_cache and not stream and not has_tools:
            ckey = self._make_cache_key(tenant_id, combo, compacted_msgs, payload.get("temperature"))
            cached = self._cache_get(ckey)
            if cached:
                self._log_telemetry(
                    combo=combo, strategy=strategy, provider_id=cached["_iishko"]["provider"], model=cached["_iishko"]["model"],
                    protocol="cache-hit", status_code=200, ok=True, latency_ms=1, saved_tokens=saved_tokens, cache_hit=True, decision="tenant-cache HIT",
                )
                return cached

        oai_req = {**payload, "messages": compacted_msgs}
        if max_out_cap > 0 and (not oai_req.get("max_tokens") or int(oai_req["max_tokens"]) > max_out_cap):
            oai_req["max_tokens"] = max_out_cap

        est_prompt_tok = estimate_tokens(json.dumps(compacted_msgs, ensure_ascii=False))
        last_user_preview = next((str(m.get("content", "")) for m in reversed(raw_messages) if m.get("role") == "user"), "")
        smart_meta = self._last_smart_meta

        def _make_tracked_stream(
            line_iter: AsyncIterator[str],
            *,
            pid: str,
            mid: str,
            ttft_ms: int,
            dec_note: str,
        ) -> tuple[AsyncIterator[bytes], dict[str, str]]:
            async def _byte_stream() -> AsyncIterator[bytes]:
                out_parts: list[str] = []
                in_tok = est_prompt_tok
                out_tok = 0
                try:
                    async for ln in line_iter:
                        yield (ln + "\n").encode("utf-8")
                        s = ln.strip()
                        if s.startswith("data:") and s[5:].strip() not in ("", "[DONE]"):
                            try:
                                ch = json.loads(s[5:].strip())
                                d = ((ch.get("choices") or [{}])[0].get("delta") or {})
                                piece = d.get("content") or d.get("reasoning_content") or d.get("reasoning") or ""
                                if piece:
                                    out_parts.append(str(piece))
                                u = ch.get("usage")
                                if isinstance(u, dict):
                                    if u.get("prompt_tokens"):
                                        in_tok = int(u["prompt_tokens"])
                                    if u.get("completion_tokens"):
                                        out_tok = int(u["completion_tokens"])
                            except Exception:
                                pass
                finally:
                    full_out = "".join(out_parts)
                    if out_tok <= 0:
                        out_tok = estimate_tokens(full_out)
                    self._log_telemetry(
                        combo=combo, strategy=strategy, provider_id=pid, model=mid, protocol="openai-sse",
                        status_code=200, ok=True, latency_ms=ttft_ms, prompt_tokens=in_tok,
                        completion_tokens=out_tok, saved_tokens=saved_tokens, decision=dec_note,
                    )
                    if smart_meta:
                        self.cp.add_smart_routing_log(
                            combo=combo, task_type=smart_meta["task_type"], reason=smart_meta["reason"],
                            selected_pool=smart_meta["desired_role"], excluded_lanes=smart_meta["excluded_lanes"],
                            provider_id=pid, model=mid, latency_ms=ttft_ms, ok=True,
                        )
                    if settings.get("enable_request_logs"):
                        self.cp.add_request_log(
                            protocol="openai-sse", model_req=req_model, provider_id=pid, model_used=mid,
                            status_code=200, latency_ms=ttft_ms, saved_tokens=saved_tokens,
                            req_preview=last_user_preview, resp_preview=full_out[:400],
                        )

            hdrs = {
                "X-Iishko-Provider": pid,
                "X-Iishko-Model": mid,
                "X-Iishko-Strategy": strategy,
                "X-Iishko-TTFT-Ms": str(ttft_ms),
                "X-Iishko-Saved-Tokens": str(saved_tokens),
                "X-Iishko-Cache": "MISS",
            }
            return _byte_stream(), hdrs

        self.active_inflight[tenant_id] = self.active_inflight.get(tenant_id, 0) + 1
        try:
            if not stream and strategy == "fusion":
                return await self._run_fusion(targets, oai_req, combo, saved_tokens)
            if not stream and strategy == "swarm":
                return await self._run_swarm(targets, oai_req, combo, saved_tokens, budget_cfg=budget_cfg)

            # Strategy #8: Hedged TTFT Race (fire top-2 ready gateways concurrently, return first 200 OK!)
            if strategy == "race" and len(targets) >= 2:
                racers = targets[:2]
                if stream:
                    t_race0 = time.perf_counter()

                    async def _race_s(tgt: dict[str, Any]):
                        st, it, err = await self._stream_openai_upstream(tgt["provider"], tgt["model"], oai_req)
                        return tgt, st, it, err, int((time.perf_counter() - t_race0) * 1000)

                    pending = {asyncio.create_task(_race_s(t)) for t in racers}
                    winner = None
                    while pending:
                        done, pending = await asyncio.wait(pending, return_when=asyncio.FIRST_COMPLETED)
                        for task in done:
                            try:
                                res_tuple = task.result()
                            except Exception:
                                continue
                            if res_tuple[1] == 200 and res_tuple[2] is not None and winner is None:
                                winner = res_tuple
                            elif res_tuple[2] is not None:
                                # Close losing stream cleanly
                                aclose = getattr(res_tuple[2], "aclose", None)
                                if callable(aclose):
                                    try:
                                        await aclose()
                                    except Exception:
                                        pass
                        if winner is not None:
                            for ptask in pending:
                                ptask.cancel()
                            break
                    if winner is not None:
                        wtgt, _st, witer, _err, wttft = winner
                        return _make_tracked_stream(
                            witer, pid=wtgt["provider"], mid=wtgt["model"], ttft_ms=wttft,
                            dec_note=f"race-sse winner of {len(racers)} ({wttft}ms)",
                        )
                    targets = targets[2:]
                else:
                    async def _race_n(tgt: dict[str, Any]):
                        st, data, err, lat = await self._call_openai_upstream(tgt["provider"], tgt["model"], oai_req)
                        return tgt, st, data, err, lat

                    pending = {asyncio.create_task(_race_n(t)) for t in racers}
                    winner_n = None
                    while pending:
                        done, pending = await asyncio.wait(pending, return_when=asyncio.FIRST_COMPLETED)
                        for task in done:
                            try:
                                res_tuple = task.result()
                            except Exception:
                                continue
                            if res_tuple[1] == 200 and res_tuple[2] and winner_n is None:
                                winner_n = res_tuple
                        if winner_n is not None:
                            for ptask in pending:
                                ptask.cancel()
                            break
                    if winner_n is not None:
                        wtgt, _st, wdata, _err, wlat = winner_n
                        pid, mid = wtgt["provider"], wtgt["model"]
                        if wants_json and settings.get("json_unwrap", True):
                            self._unwrap_json_fence(wdata)
                        txt = ((wdata.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
                        usage = wdata.get("usage") or {}
                        self._log_telemetry(
                            combo=combo, strategy="race", provider_id=pid, model=mid, protocol="openai", status_code=200, ok=True,
                            latency_ms=wlat, prompt_tokens=int(usage.get("prompt_tokens") or est_prompt_tok),
                            completion_tokens=int(usage.get("completion_tokens") or estimate_tokens(txt)),
                            saved_tokens=saved_tokens, decision=f"race winner of {len(racers)} ({wlat}ms)",
                        )
                        if settings.get("enable_request_logs"):
                            self.cp.add_request_log(
                                protocol="openai", model_req=req_model, provider_id=pid, model_used=mid,
                                status_code=200, latency_ms=wlat, saved_tokens=saved_tokens,
                                req_preview=last_user_preview, resp_preview=txt,
                            )
                        wdata["_iishko"] = {"provider": pid, "model": mid, "strategy": "race", "latency_ms": wlat, "saved_tokens": saved_tokens, "cache": "MISS", "decision": f"race winner ({wlat}ms)"}
                        if ckey:
                            self._cache_put(ckey, wdata, pid, mid)
                        return wdata
                    targets = targets[2:]

            errors: list[str] = []

            for idx, target in enumerate(targets):
                pid, mid = target["provider"], target["model"]
                if stream:
                    t_s0 = time.perf_counter()
                    st, line_iter, err = await self._stream_openai_upstream(pid, mid, oai_req)
                    ttft_ms = int((time.perf_counter() - t_s0) * 1000)
                    if st == 200 and line_iter is not None:
                        return _make_tracked_stream(
                            line_iter, pid=pid, mid=mid, ttft_ms=ttft_ms,
                            dec_note=f"{decision} try={idx+1} ttft={ttft_ms}ms",
                        )
                    errors.append(f"{pid}/{mid}: HTTP {st}")
                    self._log_telemetry(combo=combo, strategy=strategy, provider_id=pid, model=mid, protocol="openai-sse", status_code=st, ok=False, latency_ms=ttft_ms, saved_tokens=saved_tokens, decision=f"failover: {err[:120]}")
                else:
                    st, data, err, lat = await self._call_openai_upstream(pid, mid, oai_req)
                    if st == 200 and data:
                        if wants_json and settings.get("json_unwrap", True):
                            self._unwrap_json_fence(data)
                        txt = ((data.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
                        if strategy == "cascade" and idx < len(targets) - 1 and (not txt.strip() or (len(txt) < 120 and re.search(r"\b(cannot|sorry|unable|i don't know)\b", txt, re.I))):
                            errors.append(f"{pid}/{mid}: cascade escalated")
                            continue
                        usage = data.get("usage") or {}
                        self._log_telemetry(
                            combo=combo, strategy=strategy, provider_id=pid, model=mid, protocol="openai", status_code=200, ok=True,
                            latency_ms=lat, prompt_tokens=int(usage.get("prompt_tokens") or est_prompt_tok),
                            completion_tokens=int(usage.get("completion_tokens") or estimate_tokens(txt)), saved_tokens=saved_tokens, decision=f"{decision} try={idx+1}",
                        )
                        if smart_meta:
                            self.cp.add_smart_routing_log(
                                combo=combo, task_type=smart_meta["task_type"], reason=smart_meta["reason"],
                                selected_pool=smart_meta["desired_role"], excluded_lanes=smart_meta["excluded_lanes"],
                                provider_id=pid, model=mid, latency_ms=lat, ok=True,
                            )
                        if settings.get("enable_request_logs"):
                            self.cp.add_request_log(
                                protocol="openai", model_req=req_model, provider_id=pid, model_used=mid,
                                status_code=200, latency_ms=lat, saved_tokens=saved_tokens,
                                req_preview=last_user_preview, resp_preview=txt,
                            )
                        data["_iishko"] = {"provider": pid, "model": mid, "strategy": strategy, "latency_ms": lat, "saved_tokens": saved_tokens, "cache": "MISS", "decision": decision}
                        if ckey:
                            self._cache_put(ckey, data, pid, mid)
                        return data
                    errors.append(f"{pid}/{mid}: HTTP {st}")
                    self._log_telemetry(combo=combo, strategy=strategy, provider_id=pid, model=mid, protocol="openai", status_code=st, ok=False, latency_ms=lat, saved_tokens=saved_tokens, decision=f"failover: {err[:120]}")

            raise RuntimeError("All providers in chain failed: " + " | ".join(errors[:5]))
        finally:
            self.active_inflight[tenant_id] = max(0, self.active_inflight.get(tenant_id, 1) - 1)

    async def anthropic_messages(self, payload: dict[str, Any]) -> dict[str, Any] | tuple[AsyncIterator[bytes], dict[str, str]]:
        req_model = str(payload.get("model") or "auto/coding")
        stream = bool(payload.get("stream", False))
        compacted_anth, saved_tokens = compact_anthropic_payload(payload, enable_tool_compact=True, terse=False, recall_store=self.recall_store)
        oai_equiv = anthropic_to_openai_request(compacted_anth, req_model)
        combo, strategy, _ts, _terse, _uc, targets, decision = self._resolve_targets(req_model, oai_equiv["messages"], bool(payload.get("tools")))
        if not targets:
            raise RuntimeError("No ready providers available for Anthropic Messages API.")

        errors: list[str] = []
        for idx, target in enumerate(targets):
            pid, mid = target["provider"], target["model"]
            p = self.providers[pid]
            if p.get("anthropic_compatible") and p.get("anthropic_base"):
                if stream:
                    st, bstream, err = await self._stream_anthropic_upstream(pid, mid, compacted_anth)
                    if st == 200 and bstream is not None:
                        self._log_telemetry(combo=combo, strategy=strategy, provider_id=pid, model=mid, protocol="anthropic-native-sse", status_code=200, ok=True, latency_ms=0, saved_tokens=saved_tokens, decision=f"{decision} native-sse try={idx+1}")
                        return bstream, {"X-Iishko-Provider": pid, "X-Iishko-Model": mid, "X-Iishko-Translated": "native"}
                    errors.append(f"{pid}/{mid}: native-sse HTTP {st}")
                else:
                    pool_len = len(self.key_pools.get(pid) or [])
                    max_key_tries = min(max(pool_len, 1), 3)
                    for _attempt in range(max_key_tries):
                        slot = self._pick_key(pid)
                        if not (slot or p.get("keyless")):
                            break
                        abase = p["anthropic_base"].rstrip("/")
                        url = abase if abase.endswith("/v1/messages") else f"{abase}/v1/messages"
                        headers = {"Content-Type": "application/json", "anthropic-version": "2023-06-01", "User-Agent": "iishkoRouter/2.0"}
                        if slot and slot.key:
                            headers["x-api-key"] = slot.key
                            headers["Authorization"] = f"Bearer {slot.key}"
                        t0 = time.perf_counter()
                        try:
                            r = await self.client.post(url, headers=headers, json={**compacted_anth, "model": mid, "stream": False})
                            lat = int((time.perf_counter() - t0) * 1000)
                            if r.status_code == 200:
                                self._record_success(pid, slot)
                                self._log_telemetry(combo=combo, strategy=strategy, provider_id=pid, model=mid, protocol="anthropic-native", status_code=200, ok=True, latency_ms=lat, saved_tokens=saved_tokens, decision=f"{decision} native try={idx+1}")
                                return r.json()
                            self._record_failure(pid, slot, r.status_code, r.text[:160])
                            errors.append(f"{pid}/{mid}: HTTP {r.status_code}")
                            if r.status_code in (401, 403, 429) and pool_len > 1:
                                continue
                            break
                        except Exception as exc:
                            self._record_failure(pid, slot, 502, str(exc))
                            errors.append(f"{pid}/{mid}: {exc}")
                            break

            if p.get("api_base"):
                if stream:
                    st, line_iter, err = await self._stream_openai_upstream(pid, mid, oai_equiv)
                    if st == 200 and line_iter is not None:
                        self._log_telemetry(combo=combo, strategy=strategy, provider_id=pid, model=mid, protocol="anthropic-xlat-sse", status_code=200, ok=True, latency_ms=0, saved_tokens=saved_tokens, decision=f"{decision} xlat-sse try={idx+1}")
                        return openai_sse_to_anthropic_sse(line_iter, req_model), {"X-Iishko-Provider": pid, "X-Iishko-Model": mid, "X-Iishko-Translated": "openai->anthropic"}
                    errors.append(f"{pid}/{mid}: HTTP {st}")
                else:
                    st, data, err, lat = await self._call_openai_upstream(pid, mid, oai_equiv)
                    if st == 200 and data:
                        self._log_telemetry(combo=combo, strategy=strategy, provider_id=pid, model=mid, protocol="anthropic-xlat", status_code=200, ok=True, latency_ms=lat, saved_tokens=saved_tokens, decision=f"{decision} xlat try={idx+1}")
                        return openai_to_anthropic_response(data, req_model)
                    errors.append(f"{pid}/{mid}: HTTP {st}")

        raise RuntimeError("All providers failed for /v1/messages: " + " | ".join(errors[:5]))

    async def embeddings(self, payload: dict[str, Any]) -> dict[str, Any]:
        req_model = str(payload.get("model") or "text-embedding-3-small")
        candidates: list[tuple[str, str]] = []
        if "/" in req_model:
            pid, mid = req_model.split("/", 1)
            if pid in self.providers and self.providers[pid].get("api_base"):
                candidates.append((pid, mid))
        if not candidates:
            emb_keywords = ("embed", "jina", "voyage", "mistral", "nvidia", "together", "siliconflow", "cloudflare", "openrouter", "cohere")
            ready = [p for p in self.list_providers(only_configured=True) if p.get("ready") and p.get("api_base")]
            ready.sort(key=lambda p: (0 if any(k in (p["id"] + " " + " ".join(p.get("models") or [])).lower() for k in emb_keywords) else 1, -(p.get("abuz_score") or 0)))
            for p in ready[:8]:
                candidates.append((p["id"], req_model))
        if not candidates:
            raise RuntimeError("No ready OpenAI-compatible providers available for /v1/embeddings.")

        errors: list[str] = []
        for pid, mid in candidates:
            p = self.providers[pid]
            base = (p.get("api_base") or "").rstrip("/")
            url = base if base.endswith("/embeddings") else f"{base}/embeddings"
            slot = self._pick_key(pid)
            headers = {"Content-Type": "application/json", "User-Agent": "iishkoRouter/2.0"}
            if slot and slot.key:
                headers["Authorization"] = f"Bearer {slot.key}"
            elif not p.get("keyless"):
                continue
            t0 = time.perf_counter()
            try:
                r = await self.client.post(url, headers=headers, json={**payload, "model": mid})
                lat = int((time.perf_counter() - t0) * 1000)
                if r.status_code == 200:
                    data = r.json()
                    if isinstance(data, dict) and data.get("data"):
                        self._record_success(pid, slot)
                        self._log_telemetry(combo="embeddings", strategy="fallback", provider_id=pid, model=mid, protocol="openai-embed", status_code=200, ok=True, latency_ms=lat, decision=f"embed={pid}/{mid}")
                        data["_iishko"] = {"provider": pid, "model": mid, "latency_ms": lat}
                        return data
                errors.append(f"{pid}: HTTP {r.status_code}")
                self._record_failure(pid, slot, r.status_code, r.text[:160])
            except Exception as exc:
                errors.append(f"{pid}: {exc}")
                self._record_failure(pid, slot, 502, str(exc))
        raise RuntimeError("All embedding providers failed: " + " | ".join(errors[:5]))

    def add_custom_provider(self, payload: dict[str, Any]) -> dict[str, Any]:
        pid = re.sub(r"[^a-z0-9_-]+", "-", str(payload.get("id") or payload.get("name") or "").strip().lower()).strip("-")
        if not pid:
            raise ValueError("Provider id or name is required")
        api_base = str(payload.get("api_base") or "").strip().rstrip("/")
        anthropic_base = str(payload.get("anthropic_base") or "").strip().rstrip("/")
        if not api_base and not anthropic_base:
            raise ValueError("Specify api_base (OpenAI) or anthropic_base (Anthropic)")
        models = payload.get("models") or []
        if isinstance(models, str):
            models = [m.strip() for m in re.split(r"[\n,]+", models) if m.strip()]
        keys = payload.get("api_keys") or []
        if isinstance(keys, str):
            keys = [k.strip() for k in re.split(r"[\n,]+", keys) if k.strip()]
        cfg = {
            "id": pid,
            "name": str(payload.get("name") or pid).strip(),
            "url": str(payload.get("url") or api_base or anthropic_base).strip(),
            "api_base": api_base,
            "anthropic_base": anthropic_base,
            "keyless": bool(payload.get("keyless", False)),
            "uncensored": bool(payload.get("uncensored", False)),
            "models": models or ["auto"],
            "default_model": (models or ["auto"])[0],
            "quota_summary": str(payload.get("quota_summary") or "Custom OpenAI/Anthropic gateway"),
            "api_keys": keys,
        }
        self.cp.save_custom_provider(cfg)
        self.reload()
        return self.provider_view(pid)

    def get_uncensored_hub(self) -> dict[str, Any]:
        hosted = []
        for item in UNCENSORED_HOSTED:
            pid = item["id"]
            v = self.provider_view(pid) if pid in self.providers else {}
            hosted.append(
                {
                    **item,
                    "configured": bool(v.get("configured", item.get("keyless"))),
                    "ready": bool(v.get("ready", item.get("keyless"))),
                    "key_count": int(v.get("key_count", 0)),
                    "breaker": v.get("breaker", "CLOSED"),
                }
            )
        return {
            "combo": "auto/uncensored",
            "combo_config": self.combos.get("auto/uncensored", {}),
            "hosted": hosted,
            "local_recipes": LOCAL_UNCENSORED_RECIPES,
        }

    def get_starter_pack(self, role: str = "vibecoder", port: int = 20128) -> dict[str, Any]:
        return build_starter_pack(role, self.providers, self.key_pools, port=port)

    async def ab_compare(self, prompt: str, targets: list[str], max_tokens: int = 256) -> dict[str, Any]:
        clean_targets = [t.strip() for t in targets if t and t.strip()][:3]
        if not clean_targets:
            clean_targets = ["auto/abuz", "auto/coding"]

        async def _run_one(model_id: str) -> dict[str, Any]:
            t0 = time.perf_counter()
            try:
                res = await self.chat_completions(
                    {"model": model_id, "messages": [{"role": "user", "content": prompt}], "max_tokens": max_tokens, "stream": False},
                    tenant_id="ab_lab",
                )
                lat = int((time.perf_counter() - t0) * 1000)
                if isinstance(res, dict):
                    meta = res.get("_iishko") or {}
                    txt = ((res.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
                    return {"target": model_id, "ok": True, "provider": meta.get("provider", ""), "model": meta.get("model", model_id), "latency_ms": lat, "saved_tokens": meta.get("saved_tokens", 0), "cache": meta.get("cache", "MISS"), "output": txt}
                return {"target": model_id, "ok": False, "error": "Unexpected stream"}
            except Exception as exc:
                return {"target": model_id, "ok": False, "latency_ms": int((time.perf_counter() - t0) * 1000), "error": str(exc)[:220]}

        results = await asyncio.gather(*(_run_one(t) for t in clean_targets))
        return {"prompt": prompt, "results": list(results)}

    async def test_provider(self, pid: str) -> dict[str, Any]:
        if pid not in self.providers:
            raise KeyError(pid)
        p = self.providers[pid]
        mid = p.get("default_model") or "auto"
        if not p.get("api_base") and p.get("anthropic_base"):
            abase = p["anthropic_base"].rstrip("/")
            url = abase if abase.endswith("/v1/messages") else f"{abase}/v1/messages"
            slot = self._pick_key(pid)
            headers = {"Content-Type": "application/json", "anthropic-version": "2023-06-01", "User-Agent": "iishkoRouter/3.8"}
            if slot and slot.key:
                headers["x-api-key"] = slot.key
                headers["Authorization"] = f"Bearer {slot.key}"
            t0 = time.perf_counter()
            try:
                r = await self.client.post(url, headers=headers, json={"model": mid, "max_tokens": 64, "messages": [{"role": "user", "content": "Reply with OK"}]})
                lat = int((time.perf_counter() - t0) * 1000)
                if r.status_code == 200:
                    data = r.json()
                    reply = " ".join(str(b.get("text") or b.get("thinking") or "") for b in (data.get("content") or []) if isinstance(b, dict)).strip()[:120]
                    return {"provider": pid, "model": mid, "ok": True, "status": 200, "latency_ms": lat, "reply": reply or "OK", "error": ""}
                return {"provider": pid, "model": mid, "ok": False, "status": r.status_code, "latency_ms": lat, "reply": "", "error": r.text[:200]}
            except Exception as exc:
                return {"provider": pid, "model": mid, "ok": False, "status": 502, "latency_ms": int((time.perf_counter() - t0) * 1000), "reply": "", "error": str(exc)[:200]}

        st, data, err, lat = await self._call_openai_upstream(pid, mid, {"messages": [{"role": "user", "content": "Reply with OK"}], "max_tokens": 64})
        reply = ""
        if st == 200 and data:
            msg = ((data.get("choices") or [{}])[0].get("message") or {})
            reply = str(msg.get("content") or msg.get("reasoning_content") or msg.get("reasoning") or "").strip()[:120]
        return {"provider": pid, "model": mid, "ok": st == 200, "status": st, "latency_ms": lat, "reply": reply, "error": err[:200]}

    # ==========================================================================
    # 1-Click Quick-Add, Local Auto-Import, Enable Keyless & Config Sync
    # ==========================================================================

    def quick_add(self, raw_text: str) -> dict[str, Any]:
        parsed = parse_quick_add_input(raw_text, self.providers)
        added: list[dict[str, Any]] = []
        errors: list[str] = []
        for item in parsed:
            kind = item.get("kind")
            if kind == "key":
                pid = item["provider_id"]
                if pid not in self.providers:
                    errors.append(f"Провайдер '{pid}' не найден")
                    continue
                existing = [s.key for s in (self.key_pools.get(pid) or [])]
                if item["key"] not in existing:
                    existing.append(item["key"])
                self.save_provider_config(pid, api_keys=existing, enabled=True)
                added.append({"provider_id": pid, "name": self.providers[pid]["name"], "kind": "key", "source": item.get("source", "")})
            elif kind == "custom":
                v = self.add_custom_provider(
                    {
                        "id": item["provider_id"],
                        "name": item["name"],
                        "api_base": item["api_base"],
                        "api_keys": [item["key"]] if item.get("key") else [],
                        "keyless": not bool(item.get("key")),
                        "models": [item.get("default_model") or "auto"],
                    }
                )
                added.append({"provider_id": v["id"], "name": v["name"], "kind": "custom", "source": item.get("source", "")})
            else:
                errors.append(item.get("error") or "Не удалось распознать строку")
        return {"ok": bool(added), "added": added, "errors": errors, "added_count": len(added)}

    def auto_import_local(self) -> dict[str, Any]:
        found = scan_local_environment(self.providers)
        imported: list[dict[str, Any]] = []
        for item in found:
            pid = item["provider_id"]
            if pid not in self.providers:
                continue
            existing = [s.key for s in (self.key_pools.get(pid) or [])]
            if item["key"] not in existing:
                existing.append(item["key"])
                self.save_provider_config(pid, api_keys=existing, enabled=True)
                imported.append({"provider_id": pid, "name": self.providers[pid]["name"], "source": item["source"]})
        # Also detect local Ollama on 127.0.0.1:11434 if running
        ollama_models: list[str] = []
        local_engines: list[dict[str, Any]] = []
        try:
            r = httpx.get("http://127.0.0.1:11434/api/tags", timeout=0.8)
            if r.status_code == 200:
                ollama_models = [m.get("name", "") for m in (r.json().get("models") or []) if m.get("name")]
                if ollama_models:
                    self.add_custom_provider(
                        {
                            "id": "ollama-local",
                            "name": "Ollama Local (Auto-Detected)",
                            "api_base": "http://127.0.0.1:11434/v1",
                            "keyless": True,
                            "uncensored": any("abliterated" in m.lower() or "dolphin" in m.lower() for m in ollama_models),
                            "models": ollama_models[:12],
                            "quota_summary": f"Local GPU · {len(ollama_models)} models",
                        }
                    )
                    imported.append({"provider_id": "ollama-local", "name": "Ollama Local", "source": "http://127.0.0.1:11434"})
                    local_engines.append({"id": "ollama-local", "models": len(ollama_models)})
        except Exception:
            pass

        # Detect local OpenAI-compatible inference servers (LM Studio, vLLM, llama.cpp)
        for lid, lname, lbase in (
            ("lmstudio-local", "LM Studio Local (Auto-Detected)", "http://127.0.0.1:1234/v1"),
            ("vllm-local", "vLLM Local (Auto-Detected)", "http://127.0.0.1:8000/v1"),
            ("llamacpp-local", "llama.cpp Server (Auto-Detected)", "http://127.0.0.1:8080/v1"),
        ):
            try:
                r = httpx.get(f"{lbase}/models", timeout=0.6)
                if r.status_code == 200:
                    data = r.json()
                    models = [str(m.get("id") or "") for m in (data.get("data") or []) if isinstance(m, dict) and m.get("id")]
                    if models:
                        self.add_custom_provider(
                            {
                                "id": lid,
                                "name": lname,
                                "api_base": lbase,
                                "keyless": True,
                                "uncensored": any("abliterated" in m.lower() or "dolphin" in m.lower() or "heretic" in m.lower() for m in models),
                                "models": models[:12],
                                "quota_summary": f"Local Server · {len(models)} models",
                            }
                        )
                        imported.append({"provider_id": lid, "name": lname, "source": lbase})
                        local_engines.append({"id": lid, "models": len(models)})
            except Exception:
                pass
        return {
            "ok": True,
            "imported": imported,
            "imported_count": len(imported),
            "scanned_candidates": len(found),
            "ollama_models": ollama_models,
            "local_engines": local_engines,
        }

    def enable_all_keyless(self) -> dict[str, Any]:
        enabled_ids: list[str] = []
        for pid, p in list(self.providers.items()):
            if p.get("keyless") and p.get("api_base") and "{" not in (p.get("api_base") or ""):
                p["enabled"] = True
                self.reset_circuit(pid)
                enabled_ids.append(pid)
        return {"ok": True, "enabled_count": len(enabled_ids), "providers": enabled_ids[:30]}

    def export_sync_bundle(self, include_secrets: bool = False) -> dict[str, Any]:
        prov_keys: dict[str, Any] = {}
        for pid, pool in self.key_pools.items():
            prov_keys[pid] = [s.key for s in pool] if include_secrets else [f"***{s.key[-4:]}" if len(s.key) > 6 else "***" for s in pool]
        return {
            "schema": "iishkorouter-sync/v3",
            "exported_at": time.time(),
            "include_secrets": include_secrets,
            "settings": self.cp.get_settings(),
            "aliases": dict(self.aliases),
            "combos": dict(self.combos),
            "budgets": self.cp.get_combo_budgets(),
            "custom_providers": self.cp.load_custom_providers(),
            "provider_keys": prov_keys,
        }

    def import_sync_bundle(self, bundle: dict[str, Any]) -> dict[str, Any]:
        applied = {"settings": 0, "aliases": 0, "combos": 0, "budgets": 0, "custom_providers": 0, "keys": 0}
        if isinstance(bundle.get("settings"), dict):
            self.cp.update_settings(bundle["settings"])
            applied["settings"] = len(bundle["settings"])
        for a, t in (bundle.get("aliases") or {}).items():
            try:
                self.save_alias(str(a), str(t))
                applied["aliases"] += 1
            except Exception:
                pass
        for cname, ccfg in (bundle.get("combos") or {}).items():
            if isinstance(ccfg, dict) and ccfg.get("members"):
                self.save_combo(str(cname), ccfg)
                applied["combos"] += 1
        for cname, bcfg in (bundle.get("budgets") or {}).items():
            if isinstance(bcfg, dict):
                self.cp.save_combo_budget(str(cname), bcfg)
                applied["budgets"] += 1
        for _pid, pcfg in (bundle.get("custom_providers") or {}).items():
            if isinstance(pcfg, dict) and (pcfg.get("api_base") or pcfg.get("anthropic_base")):
                try:
                    self.cp.save_custom_provider(pcfg)
                    applied["custom_providers"] += 1
                except Exception:
                    pass
        if bundle.get("include_secrets") and isinstance(bundle.get("provider_keys"), dict):
            for pid, keys in bundle["provider_keys"].items():
                clean_k = [k for k in (keys or []) if isinstance(k, str) and not k.startswith("***")]
                if pid in self.providers and clean_k:
                    self.save_provider_config(pid, api_keys=clean_k, enabled=True)
                    applied["keys"] += len(clean_k)
        self.reload()
        return {"ok": True, "applied": applied}

    # ==========================================================================
    # Native Gemini v1beta + Multimodal (Images, Audio STT/TTS, Search, Fetch)
    # ==========================================================================

    async def gemini_generate_content(
        self,
        model: str,
        payload: dict[str, Any],
        stream: bool = False,
        tenant_id: str = "local",
    ) -> dict[str, Any] | tuple[AsyncIterator[bytes], dict[str, str]]:
        """Translate Gemini v1beta generateContent / streamGenerateContent -> chat_completions -> Gemini response."""
        msgs: list[dict[str, Any]] = []
        sys_inst = payload.get("systemInstruction") or payload.get("system_instruction")
        if isinstance(sys_inst, dict):
            parts = sys_inst.get("parts") or []
            sys_txt = "\n".join(str(p.get("text", "")) for p in parts if isinstance(p, dict) and p.get("text"))
            if sys_txt:
                msgs.append({"role": "system", "content": sys_txt})
        for c in (payload.get("contents") or []):
            role = "assistant" if c.get("role") == "model" else "user"
            parts = c.get("parts") or []
            txt_parts: list[str] = []
            mm_parts: list[dict[str, Any]] = []
            has_img = False
            tool_calls: list[dict[str, Any]] = []
            for p in parts:
                if not isinstance(p, dict):
                    continue
                if p.get("text"):
                    tval = str(p["text"])
                    txt_parts.append(tval)
                    mm_parts.append({"type": "text", "text": tval})
                elif isinstance(p.get("inlineData") or p.get("inline_data"), dict):
                    inl = p.get("inlineData") or p.get("inline_data") or {}
                    mt = str(inl.get("mimeType") or inl.get("mime_type") or "image/png")
                    b64 = str(inl.get("data") or "")
                    if b64:
                        mm_parts.append({"type": "image_url", "image_url": {"url": f"data:{mt};base64,{b64}"}})
                        has_img = True
                elif isinstance(p.get("fileData") or p.get("file_data"), dict):
                    fd_img = p.get("fileData") or p.get("file_data") or {}
                    furi = str(fd_img.get("fileUri") or fd_img.get("file_uri") or "")
                    if furi.startswith(("http://", "https://")):
                        mm_parts.append({"type": "image_url", "image_url": {"url": furi}})
                        has_img = True
                elif isinstance(p.get("functionCall"), dict):
                    fc = p["functionCall"]
                    tool_calls.append({
                        "id": f"call_{secrets.token_hex(6)}",
                        "type": "function",
                        "function": {
                            "name": str(fc.get("name") or "tool"),
                            "arguments": json.dumps(fc.get("args") or {}, ensure_ascii=False),
                        },
                    })
                elif isinstance(p.get("functionResponse"), dict):
                    fr = p["functionResponse"]
                    msgs.append({
                        "role": "tool",
                        "tool_call_id": str(fr.get("name") or "tool"),
                        "content": json.dumps(fr.get("response") or {}, ensure_ascii=False),
                    })
            if tool_calls:
                msgs.append({"role": "assistant", "content": "\n".join(txt_parts) or None, "tool_calls": tool_calls})
            elif has_img:
                msgs.append({"role": role, "content": mm_parts})
            elif txt_parts:
                msgs.append({"role": role, "content": "\n".join(txt_parts)})

        gen_cfg = payload.get("generationConfig") or {}
        oai_req: dict[str, Any] = {
            "model": model,
            "messages": msgs or [{"role": "user", "content": "Hello"}],
            "stream": bool(stream),
        }
        if gen_cfg.get("maxOutputTokens"):
            oai_req["max_tokens"] = int(gen_cfg["maxOutputTokens"])
        if gen_cfg.get("temperature") is not None:
            oai_req["temperature"] = float(gen_cfg["temperature"])

        # Translate Gemini tools[].functionDeclarations -> OpenAI tools
        oai_tools: list[dict[str, Any]] = []
        for t in (payload.get("tools") or []):
            if not isinstance(t, dict):
                continue
            for fd in (t.get("functionDeclarations") or t.get("function_declarations") or []):
                if isinstance(fd, dict) and fd.get("name"):
                    oai_tools.append({
                        "type": "function",
                        "function": {
                            "name": str(fd["name"]),
                            "description": str(fd.get("description") or ""),
                            "parameters": fd.get("parameters") or {"type": "object", "properties": {}},
                        },
                    })
        if oai_tools:
            oai_req["tools"] = oai_tools

        res = await self.chat_completions(oai_req, tenant_id=tenant_id)
        if stream and isinstance(res, tuple):
            stream_iter, hdrs = res
            return openai_sse_to_gemini_sse(stream_iter), {**hdrs, "X-Iishko-Protocol": "gemini-v1beta-sse"}
        assert isinstance(res, dict)
        msg = ((res.get("choices") or [{}])[0].get("message") or {})
        reply = str(msg.get("content") or msg.get("reasoning_content") or msg.get("reasoning") or "")
        out_parts: list[dict[str, Any]] = []
        if reply or not msg.get("tool_calls"):
            out_parts.append({"text": reply})
        for tc in (msg.get("tool_calls") or []):
            fn = tc.get("function") or {}
            raw_args = fn.get("arguments") or "{}"
            try:
                parsed_args = json.loads(raw_args) if isinstance(raw_args, str) else raw_args
            except Exception:
                parsed_args = {}
            out_parts.append({"functionCall": {"name": str(fn.get("name") or "tool"), "args": parsed_args}})
        usage = res.get("usage") or {}
        return {
            "candidates": [{"content": {"role": "model", "parts": out_parts}, "finishReason": "STOP", "index": 0}],
            "usageMetadata": {
                "promptTokenCount": int(usage.get("prompt_tokens") or 0),
                "candidatesTokenCount": int(usage.get("completion_tokens") or 0),
                "totalTokenCount": int(usage.get("total_tokens") or 0),
            },
            "_iishko": res.get("_iishko") or {},
        }

    async def images_generations(self, payload: dict[str, Any]) -> dict[str, Any]:
        """OpenAI-compatible /v1/images/generations with keyless Pollinations FLUX default."""
        prompt = str(payload.get("prompt") or "").strip()
        if not prompt:
            raise ValueError("prompt is required")
        model = str(payload.get("model") or "flux")
        size = str(payload.get("size") or "1024x1024")
        w, h = (size.split("x") + ["1024"])[:2]
        # Try explicit provider/model first if user passed provider prefix
        if "/" in model and model.split("/", 1)[0] in self.providers:
            pid, mid = model.split("/", 1)
            p = self.providers[pid]
            base = (p.get("api_base") or "").rstrip("/")
            slot = self._pick_key(pid)
            if base and (slot or p.get("keyless")):
                headers = {"Content-Type": "application/json"}
                if slot:
                    headers["Authorization"] = f"Bearer {slot.key}"
                r = await self.client.post(f"{base}/images/generations", headers=headers, json={**payload, "model": mid})
                if r.status_code == 200:
                    return r.json()
        # Instant keyless Pollinations FLUX URL
        from urllib.parse import quote
        img_url = f"https://image.pollinations.ai/prompt/{quote(prompt)}?width={w}&height={h}&model={quote(model)}&nologo=true"
        self._log_telemetry(combo="images", strategy="keyless", provider_id="pollinations", model=model, protocol="openai-images", status_code=200, ok=True, latency_ms=1, decision="pollinations keyless image")
        return {"created": int(time.time()), "data": [{"url": img_url, "revised_prompt": prompt}], "_iishko": {"provider": "pollinations", "model": model}}

    async def audio_transcriptions(self, file_bytes: bytes, filename: str, model: str = "whisper-large-v3-turbo") -> dict[str, Any]:
        """OpenAI-compatible /v1/audio/transcriptions routing via Groq / OpenAI / configured STT providers."""
        candidates = [pid for pid in ("groq", "openai", "deepinfra", "fireworks") if pid in self.providers and self.is_provider_ready(pid)]
        if not candidates:
            raise RuntimeError("No ready STT provider configured (add a free Groq key for 7,200 audio sec/hr Whisper).")
        errors: list[str] = []
        for pid in candidates:
            p = self.providers[pid]
            base = (p.get("api_base") or "").rstrip("/")
            slot = self._pick_key(pid)
            if not base or not slot:
                continue
            t0 = time.perf_counter()
            try:
                r = await self.client.post(
                    f"{base}/audio/transcriptions",
                    headers={"Authorization": f"Bearer {slot.key}"},
                    files={"file": (filename or "audio.wav", file_bytes)},
                    data={"model": model},
                )
                lat = int((time.perf_counter() - t0) * 1000)
                if r.status_code == 200:
                    self._record_success(pid, slot, latency_ms=lat)
                    self._log_telemetry(combo="audio-stt", strategy="fallback", provider_id=pid, model=model, protocol="openai-stt", status_code=200, ok=True, latency_ms=lat, decision=f"stt={pid}")
                    return r.json()
                errors.append(f"{pid}: HTTP {r.status_code}")
                self._record_failure(pid, slot, r.status_code, r.text[:160], latency_ms=lat)
            except Exception as exc:
                errors.append(f"{pid}: {exc}")
        raise RuntimeError("STT failed: " + " | ".join(errors))

    async def audio_speech(self, payload: dict[str, Any]) -> tuple[bytes, str]:
        """OpenAI-compatible /v1/audio/speech TTS proxy."""
        candidates = [pid for pid in ("openai", "groq", "siliconflow", "together") if pid in self.providers and self.is_provider_ready(pid)]
        if not candidates:
            raise RuntimeError("No ready TTS provider configured (add OpenAI/Groq/SiliconFlow key).")
        for pid in candidates:
            p = self.providers[pid]
            base = (p.get("api_base") or "").rstrip("/")
            slot = self._pick_key(pid)
            if not base or not slot:
                continue
            r = await self.client.post(f"{base}/audio/speech", headers={"Authorization": f"Bearer {slot.key}", "Content-Type": "application/json"}, json=payload)
            if r.status_code == 200:
                return r.content, r.headers.get("content-type", "audio/mpeg")
        raise RuntimeError("TTS upstream request failed")

    async def web_search(self, query: str, limit: int = 5) -> dict[str, Any]:
        """Free web search endpoint (/v1/search): uses configured Keenable key or keyless DuckDuckGo instant HTML/API."""
        q = (query or "").strip()
        if not q:
            raise ValueError("query is required")
        # Try Keenable if user configured a key
        if "keenable" in self.key_pools and self.key_pools["keenable"]:
            slot = self._pick_key("keenable")
            if slot:
                try:
                    r = await self.client.post("https://api.keenable.ai/v1/search", headers={"Authorization": f"Bearer {slot.key}", "Content-Type": "application/json"}, json={"query": q, "limit": limit})
                    if r.status_code == 200:
                        return {"provider": "keenable", "query": q, "results": r.json()}
                except Exception:
                    pass
        # Keyless DuckDuckGo Instant Answer fallback
        r = await self.client.get("https://api.duckduckgo.com/", params={"q": q, "format": "json", "no_html": "1", "skip_disambig": "1"})
        data = r.json() if r.status_code == 200 else {}
        items = []
        if data.get("AbstractText"):
            items.append({"title": data.get("Heading", q), "url": data.get("AbstractURL", ""), "snippet": data.get("AbstractText", "")})
        for rt in (data.get("RelatedTopics") or [])[:limit]:
            if isinstance(rt, dict) and rt.get("Text"):
                items.append({"title": rt.get("Text", "")[:80], "url": rt.get("FirstURL", ""), "snippet": rt.get("Text", "")})
        return {"provider": "duckduckgo-keyless", "query": q, "results": items[:limit]}

    async def web_fetch(self, url: str) -> dict[str, Any]:
        """Keyless URL-to-Markdown fetch via Jina Reader (r.jina.ai) with strict SSRF guard."""
        u = (url or "").strip()
        ok_u, err_u = validate_external_url(u)
        if not ok_u:
            raise ValueError(err_u)
        r = await self.client.get(f"https://r.jina.ai/{u}", headers={"Accept": "text/markdown", "User-Agent": "iishkoRouter/4.0"}, timeout=20.0)
        return {"url": u, "status": r.status_code, "markdown": r.text[:25000]}

    async def close(self) -> None:
        self.tunnels.stop()
        await self.client.aclose()

