"""iishkoRouter core gateway engine.

  - Preloaded free LLM gateways (presets.json), uncensored hosts and the vendors' own APIs for keys you already have
  - 7 Combo Strategies: smart-routing, swarm (5-stage hierarchical), fusion, cascade, abuz-rank, fallback, round-robin
  - Capability Gating, Per-Combo Budgets & Admission Control, Sliding-Window Health Monitor + Circuit Breakers
  - Structured Output JSON Fence Unwrapper, Reversible Context Compaction & Token Savers (RTK / Caveman / Ponytail)
  - Multi-Protocol & Multimodal: OpenAI /v1, Anthropic /v1/messages, Responses, Gemini /v1beta, Embeddings, Images, Audio STT/TTS, Search & Web Fetch
  - 1-Click Quick-Add, Local Auto-Import, CLI Tool Config Writer, Cloudflare/Tailscale Tunnels & Config Sync
"""
from __future__ import annotations

import asyncio
import base64
import hashlib
import itertools
import json
import logging
import os
import re
import secrets
import sqlite3
import time
from datetime import datetime, timedelta, timezone
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Any, AsyncIterator, NamedTuple
from urllib.parse import quote

import httpx

from features import (
    CLIToolManager,
    ControlPlaneStore,
    DEFAULT_ROUTING_POLICY,
    DIRECT_VENDORS,
    ENV_NAME_TO_PROVIDER,
    LOCAL_UNCENSORED_RECIPES,
    SERVICE_PROVIDERS,
    TunnelManager,
    UNCENSORED_HOSTED,
    VENDOR_IDS,
    build_starter_pack,
    parse_quick_add_input,
    resolve_provider_id,
    scan_local_environment,
    vendor_entry,
)
from routing_extras import (
    CLIENT_KEY,
    REQUEST_OPTS,
    ModelMemory,
    add_to_last_user,
    apply_preferences,
    daily_limit,
    is_context_error,
    is_model_missing,
    last_question,
    search_note,
    split_variants,
    used_last_day,
    window_in_row,
)
from token_compactor import ContextRecallStore, compact_anthropic_payload, compact_openai_messages, estimate_payload_tokens, estimate_tokens, scrub_secrets
from translator import (
    anthropic_error_event,
    anthropic_to_openai_request,
    chunk_error,
    gemini_call_parts,
    gemini_to_openai_request,
    openai_sse_to_anthropic_sse,
    openai_sse_to_gemini_sse,
    openai_to_anthropic_response,
    without_cache_marks,
    without_unsigned_thinking,
)
from v34_tools import apply_prompt_policy, evaluate_guardrails, evaluate_routing_rules
try:
    from cookie_adapters import (
        COOKIE_ADAPTERS,
        HAS_CURL_CFFI,
        WEB_COOKIE_PROVIDERS,
        get_cookie_adapter,
        parse_cookie_blob,
    )
    from security import AdminAuth, KeyVault, db_conn, parse_ratelimit_headers, validate_external_url
    from version import USER_AGENT
except ImportError:
    from iishkorouter.cookie_adapters import (
        COOKIE_ADAPTERS,
        HAS_CURL_CFFI,
        WEB_COOKIE_PROVIDERS,
        get_cookie_adapter,
        parse_cookie_blob,
    )
    from iishkorouter.security import AdminAuth, KeyVault, db_conn, parse_ratelimit_headers, validate_external_url
    from iishkorouter.version import USER_AGENT

log = logging.getLogger("iishkorouter")

STRATEGIES = ("fallback", "round-robin", "smart-routing", "abuz-rank", "cascade", "fusion", "swarm", "race", "quota-aware", "last-good")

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
    picked: int = 0  # number of the last request that took this key


_NOT_CHAT = re.compile(r"embed|rerank|whisper|tts|speech|audio|voice|transcri|realtime|image|dall-?e|flux|sdxl|diffusion|video|sora|veo|moderation|guard|ocr|babbage|davinci", re.I)
_SMALL = re.compile(r"mini|flash|small|haiku|lite|nano|fast|instant|\b[1-9]b\b", re.I)


def _pick_chat_model(names: list[str]) -> str:
    """A chat model to use when the user named none: a free one if the gateway marks them, else a small one."""
    chat = [n for n in names if not _NOT_CHAT.search(n)]
    return next((n for n in chat if re.search(r"\bfree\b", n, re.I)), "") or next((n for n in chat if _SMALL.search(n)), "") or (chat or [""])[0]


class Plan(NamedTuple):
    """Who may answer a request and in what way. `_resolve_targets` decides it once per request."""

    combo: str
    strategy: str
    token_saver: bool
    terse: bool
    use_cache: bool
    targets: list[dict[str, Any]]
    decision: str
    smart: dict[str, Any] | None = None  # what the smart router saw in the task, for its log
    online: bool = False  # `:online`: put web search results into the prompt


class GuardrailBlocked(PermissionError):
    """The prompt itself is not allowed. Unlike a rate limit, retrying will not help."""


async def _answer_as_sse(data: dict[str, Any]) -> AsyncIterator[bytes]:
    """A finished chat completion as an OpenAI SSE stream."""
    choice = (data.get("choices") or [{}])[0]
    msg = choice.get("message") or {}
    delta = {"role": "assistant", **{k: msg[k] for k in ("reasoning_content", "content") if msg.get(k)}}
    if msg.get("tool_calls"):
        delta["tool_calls"] = [{**tc, "index": i} for i, tc in enumerate(msg["tool_calls"])]
    head = {"id": data.get("id") or f"chatcmpl-{secrets.token_hex(8)}", "object": "chat.completion.chunk", "created": int(time.time()), "model": data.get("model", "")}
    last = {**head, "choices": [{"index": 0, "delta": {}, "finish_reason": choice.get("finish_reason") or "stop"}], "usage": data.get("usage")}
    for chunk in ({**head, "choices": [{"index": 0, "delta": delta, "finish_reason": None}]}, last):
        yield f"data: {json.dumps(chunk, ensure_ascii=False)}\n\n".encode("utf-8")
    yield b"data: [DONE]\n\n"


async def _lines_of(chunks: AsyncIterator[bytes]) -> AsyncIterator[str]:
    async for chunk in chunks:
        for line in chunk.decode("utf-8").split("\n")[:-1]:
            yield line


_SSE_LINE = ("data:", "event:", "id:", "retry:")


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
        self._picks = 0
        self.models = ModelMemory()
        self.last_good: dict[str, tuple[str, str]] = {}  # combo -> who answered last
        self._auto_models: dict[str, tuple[str, float]] = {}  # provider -> (what `auto` means there, valid until)
        self.started_at = time.time()
        self.client = httpx.AsyncClient(
            timeout=httpx.Timeout(90.0, connect=12.0),
            limits=httpx.Limits(max_connections=120, max_keepalive_connections=40, keepalive_expiry=30.0),
            follow_redirects=True,
        )
        self._init_db()
        self.reload()

    def _load_live_status(self) -> None:
        """Results of the hourly public probes. An installed copy does not get new ones, so old results are ignored."""
        self.live_status_map = {}
        for cand in (ROUTER_DIR / "status.json", ROUTER_DIR.parent / "docs" / "status.json"):
            if cand.exists():
                try:
                    doc = json.loads(cand.read_text(encoding="utf-8"))
                    probed = datetime.strptime(doc["updated_at"], "%Y-%m-%d %H:%M UTC").replace(tzinfo=timezone.utc)
                    if datetime.now(timezone.utc) - probed > timedelta(days=3):
                        break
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
            conn.execute("CREATE INDEX IF NOT EXISTS telemetry_ts ON telemetry (ts)")
            conn.commit()

    def reload(self) -> None:
        self.providers.clear()
        self.key_pools.clear()
        self._load_live_status()
        self.presets = json.loads(PRESETS_PATH.read_text(encoding="utf-8")) if PRESETS_PATH.exists() else {"providers": [], "combos": {}}

        for p in self.presets.get("providers", []):
            self.providers[p["id"]] = {**p, "enabled": True}
        for up in UNCENSORED_HOSTED:
            if up["id"] in self.providers:
                self.providers[up["id"]]["uncensored"] = True
                continue
            self.providers[up["id"]] = {
                "id": up["id"],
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
                "env_key": up["id"].upper().replace("-", "_") + "_API_KEY",
                "enabled": True,
            }
        for v in (*DIRECT_VENDORS, *SERVICE_PROVIDERS):
            self.providers.setdefault(v["id"], vendor_entry(v))
        for wc in WEB_COOKIE_PROVIDERS:
            wc_models = list(wc.get("models") or ["auto"])
            self.providers.setdefault(
                wc["id"],
                {
                    "id": wc["id"],
                    "name": wc["name"],
                    "url": wc["url"],
                    "api_base": wc["api_base"],
                    "anthropic_base": "",
                    "openai_compatible": True,
                    "anthropic_compatible": False,
                    "keyless": bool(wc.get("keyless", False)),
                    "uncensored": bool(wc.get("uncensored", False)),
                    "auth_mode": "cookie",
                    "protocol_adapter": wc["protocol_adapter"],
                    "required_cookies": list(wc.get("required_cookies") or []),
                    "cookie_domains": list(wc.get("cookie_domains") or []),
                    "cookie_hint": wc.get("cookie_hint", ""),
                    "needs_cf_tls": bool(wc.get("needs_cf_tls", False)),
                    "supports_tools": bool(wc.get("supports_tools", False)),
                    "flagship": False,
                    "abuz_score": int(wc.get("abuz_score", 82)),
                    "abuz_grade": "A+" if int(wc.get("abuz_score", 82)) >= 88 else "A",
                    "default_model": wc_models[0],
                    "models": wc_models,
                    "quota_summary": wc.get("quota", ""),
                    "free_offer": wc.get("quota", ""),
                    "env_key": wc["id"].upper().replace("-", "_") + "_COOKIE",
                    "enabled": True,
                },
            )

        # Keys from the environment. A vendor's key is never picked up by itself: that could cost the user money.
        env_names: dict[str, list[str]] = {}
        for var, pid in ENV_NAME_TO_PROVIDER.items():
            if var.endswith(("_API_KEY", "_COOKIE", "_TOKEN")):
                env_names.setdefault(pid, []).append(var)
        for pid, p in self.providers.items():
            if p.get("vendor"):
                continue
            vars_for_pid = dict.fromkeys((p.get("env_key") or "", *env_names.get(pid, ())))
            if p.get("auth_mode") == "cookie":
                keys = [ln.strip() for var in vars_for_pid if var for ln in os.environ.get(var, "").splitlines() if ln.strip()]
            else:
                keys = [k for var in vars_for_pid if var for k in re.split(r"[\s,;]+", os.environ.get(var, "")) if k]
            if keys:
                self.key_pools[pid] = [KeySlot(k) for k in dict.fromkeys(keys)]

        user_file_combos: dict[str, dict[str, Any]] = {}
        if USER_PROVIDERS_PATH.exists():
            try:
                ucfg = json.loads(USER_PROVIDERS_PATH.read_text(encoding="utf-8"))
                for name, pcfg in (ucfg.get("providers") or {}).items():
                    pid = name if pcfg.get("api_base") else resolve_provider_id(name, self.providers) or name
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
            except (OSError, ValueError, AttributeError, TypeError) as exc:
                log.warning("%s is not readable, its keys and combos are ignored: %s", USER_PROVIDERS_PATH, exc)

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
            if ccfg.get("api_keys"):
                self.key_pools[pid] = [KeySlot(k) for k in self.vault.decrypt_list(ccfg["api_keys"]) if k]

        with db_conn(self.db_path) as conn:
            rows = conn.execute("SELECT provider_id, api_keys_json, enabled, custom_base, custom_model FROM provider_keys").fetchall()
            for saved_id, keys_json, enabled, cbase, cmodel in sorted(rows, key=lambda r: r[0] not in self.providers):
                pid = resolve_provider_id(saved_id, self.providers)
                if not pid:
                    continue
                try:
                    keys = self.vault.decrypt_list([k.strip() for k in json.loads(keys_json) if isinstance(k, str) and k.strip()])
                except Exception as exc:
                    log.warning("saved keys of %s cannot be read: %s", saved_id, exc)
                    continue
                if pid != saved_id:  # saved under a former id: add the keys, leave the rest of the settings alone
                    have = {slot.key for slot in self.key_pools.get(pid, [])}
                    self.key_pools.setdefault(pid, []).extend(KeySlot(k) for k in keys if k not in have)
                    continue
                self.providers[pid]["enabled"] = bool(enabled)
                if cbase:
                    self.providers[pid]["api_base"] = cbase.rstrip("/")
                if cmodel:
                    self.providers[pid]["default_model"] = cmodel
                if keys:
                    self.key_pools[pid] = [KeySlot(k) for k in keys]
                else:
                    self.key_pools.pop(pid, None)
            for pid in self.providers:
                self.breakers.setdefault(pid, BreakerState())

            base_combos = dict(self.presets.get("combos", {}))
            base_combos["auto/uncensored"] = {
                "strategy": "fallback",
                "description": "Флагманы без цензуры: Venice Uncensored 1.2 → DeepSeek V4.1 Raw → GLM-5.4 Heretic → Hermes 4 405B → Gemma 4 31B Heretic TEE ($0).",
                "token_saver": True,
                "terse": False,
                "cache": True,
                "members": [
                    {"provider": "venice-ai", "model": "venice-uncensored-1.2"},
                    {"provider": "venice-ai", "model": "deepseek-v4.1-flash-uncensored"},
                    {"provider": "venice-web", "model": "venice-uncensored-1.2"},
                    {"provider": "openrouter", "model": "cognitivecomputations/dolphin-mistral-24b-venice-edition:free"},
                    {"provider": "nous-research", "model": "Hermes-4-405B"},
                    {"provider": "mancer", "model": "mytholite"},
                    {"provider": "derouter", "model": "coder3101/gemma-4-31B-it-heretic-TEE"},
                    {"provider": "chub-venus-web", "model": "mythomax"},
                ],
            }
            base_combos["auto/cookies"] = {
                "strategy": "fallback",
                "description": f"Web-Cookie и браузерные сессии ({len(WEB_COOKIE_PROVIDERS)} платформ с реальными протокольными адаптерами: Claude, ChatGPT, Gemini, AI Studio, Grok/X, Copilot, LMArena, Qwen, Z.AI, DeepSeek, Kimi, Perplexity, Venice, NewAPI и др.).",
                "token_saver": True,
                "terse": False,
                "cache": True,
                "members": [
                    {"provider": wc["id"], "model": (wc.get("models") or ["auto"])[0]}
                    for wc in WEB_COOKIE_PROVIDERS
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
            for combo in base_combos.values():
                combo["members"] = [{**m, "provider": resolve_provider_id(m["provider"], self.providers) or m["provider"]} for m in combo.get("members") or [] if m.get("provider")]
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

    def _make_cache_key(self, tenant: str, model: str, request: dict[str, Any]) -> str:
        """Everything that can change the answer is part of the key: max_tokens, stop, seed, response_format..."""
        params = {k: v for k, v in request.items() if k not in ("model", "stream", "stream_options", "user", "metadata")}
        raw = json.dumps({"t": tenant, "m": model, "req": params}, sort_keys=True, ensure_ascii=False, default=str)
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
        custom_base: str | None = None,
        custom_model: str | None = None,
    ) -> dict[str, Any]:
        """`None` keeps what is saved, an empty base or model goes back to the built-in one after a reload."""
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
                   VALUES (:pid, :keys, :enabled, COALESCE(:base, ''), COALESCE(:model, ''), :now)
                   ON CONFLICT(provider_id) DO UPDATE SET
                     api_keys_json=excluded.api_keys_json,
                     enabled=excluded.enabled,
                     custom_base=COALESCE(:base, custom_base),
                     custom_model=COALESCE(:model, custom_model),
                     updated_at=excluded.updated_at""",
                {
                    "pid": provider_id,
                    "keys": json.dumps(enc_keys),
                    "enabled": int(enabled),
                    "base": None if custom_base is None else custom_base.strip(),
                    "model": None if custom_model is None else custom_model.strip(),
                    "now": time.time(),
                },
            )
        self._auto_models.pop(provider_id, None)  # a new key may open other models
        self.providers[provider_id]["enabled"] = bool(enabled)
        if custom_base and custom_base.strip():
            self.providers[provider_id]["api_base"] = custom_base.strip().rstrip("/")
        if custom_model and custom_model.strip():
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
        if strategy not in STRATEGIES:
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
        self.models.unlock(provider_id)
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
        if not avail:
            return min(pool, key=lambda s: (s.cooldown_until, s.failures))
        mode = self._policy()["key_rotation_mode"] if len(avail) > 1 else ""
        if mode == "round-robin":
            slot = min(avail, key=lambda s: s.picked)
        elif mode == "least-used":
            slot = min(avail, key=lambda s: (s.uses, s.failures))
        else:  # sticky-until-429
            slot = avail[0]
        self._picks += 1
        slot.picked = self._picks
        return slot

    def _policy(self) -> dict[str, Any]:
        return {**DEFAULT_ROUTING_POLICY, **(self.cp.get_settings().get("routing_policy") or {})}

    def _timeout(self) -> httpx.Timeout:
        """For a stream this is the longest silence between two chunks."""
        return httpx.Timeout(float(self._policy()["request_timeout_sec"]), connect=12.0)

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

    def _blame_request(self, pid: str, model: str, status: int, err: str, request: dict[str, Any]) -> bool:
        """A prompt that does not fit or a model that is gone: remember it, and do not punish the whole provider."""
        if is_context_error(status, err):
            self.models.refused_size(pid, model, estimate_payload_tokens(request.get("system"), request.get("messages"), request.get("tools")), err)
            return True
        if is_model_missing(status, err):
            self.models.lock(pid, model, err)
            self._emit_event({"type": "model_locked", "ts": time.time(), "provider_id": pid, "model": model, "error": err[:140]})
            return True
        return False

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
        policy = self._policy()
        if all_cool or br.failures >= policy["circuit_fail_threshold"] or (status in (401, 402) and len(pool) <= 1):
            br.state = "OPEN"
            br.open_until = now + max(policy["circuit_cooldown_sec"], 120 if status in (401, 402) else 0)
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
                    "locked_models": self.models.locked(pid),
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
        if ok and not cache_hit:
            self.last_good[combo] = (provider_id, model)
            self.models.unlock(provider_id, model)
        if CLIENT_KEY.get():
            self.cp.add_key_tokens(CLIENT_KEY.get(), prompt_tokens + completion_tokens)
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
            ok_lats = sorted(int(lat) for _, o, lat, _ in hw if o and lat > 0)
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
            "supports_tools": bool(p.get("supports_tools", True)),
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
            "locked_models": self.models.locked(pid),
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
        cookie_pids = [pid for pid, p in self.providers.items() if p.get("auth_mode") == "cookie"]
        cookie_ready = sum(1 for pid in cookie_pids if self.is_provider_ready(pid))
        return {
            "summary": {
                **agg,
                "saved_usd_est": saved_usd,
                "cache_entries": cache_rows,
                "total_providers": len(self.providers),
                "ready_providers": ready_count,
                "cookie_providers": len(cookie_pids),
                "cookie_ready": cookie_ready,
                "has_curl_cffi": HAS_CURL_CFFI,
                "combos_count": len(self.combos),
                "open_breakers": open_breakers,
            },
            "podium": podium,
            "recent": rows,
        }

    def _classify_task(self, messages: list[dict[str, Any]], has_tools: bool) -> dict[str, Any]:
        last_txt = " ".join(str(m.get("content", "")) for m in messages[-3:])
        if has_tools:
            return {"task_type": "tool_calling", "desired_role": "tools", "reason": "Request contains tools/functions -> API-only tool-capable lane"}
        if re.search(r"```|\b(def |class |function |import |SELECT |traceback|bug|refactor|patch|typescript|dockerfile)\b", last_txt, re.I):
            return {"task_type": "coding", "desired_role": "tools", "reason": "Code / patch prompt -> high-throughput coding API pool"}
        if re.search(r"\b(uncensored|roleplay|raw mode|unfiltered|без цензуры|ролеплей)\b", last_txt, re.I):
            return {"task_type": "uncensored", "desired_role": "uncensored", "reason": "Unfiltered prompt -> uncensored open-weights pool"}
        if len(last_txt) > 900 or re.search(r"\b(analyz|architect|prove|compare|plan|step by step|почему|разбери|сравни|архитектур)\b", last_txt, re.I):
            return {"task_type": "reasoning", "desired_role": "reasoning", "reason": "Complex reasoning / architecture -> flagship reasoning pool"}
        return {"task_type": "research", "desired_role": "research", "reason": "Research / general query -> fast free API pool"}

    def quota_left(self) -> dict[str, float]:
        """Share of the free daily requests that is left, 0 to 1, for providers that state a limit."""
        with db_conn(self.db_path) as conn:
            used = used_last_day(conn)
        left = {}
        for pid, p in self.providers.items():
            if limit := daily_limit(p):
                left[pid] = max(0.0, 1.0 - used.get(pid, 0) / (limit * max(1, len(self.key_pools.get(pid) or []))))
        return left

    def plan_request(self, payload: dict[str, Any], messages: list[dict[str, Any]], has_tools: bool, default_model: str) -> tuple[Plan, dict[str, Any]]:
        """Who answers, with the OpenRouter fields `models` (a fallback list) and `provider` taken into account.
        Returns the plan and the payload without the fields that were used up."""
        prefs = payload.get("provider") if isinstance(payload.get("provider"), dict) else {}
        more = payload.get("models") if isinstance(payload.get("models"), list) else []
        names = list(dict.fromkeys(str(n) for n in (payload.get("model"), *more) if n)) or [default_model]
        first = self._resolve_targets(names[0], messages, has_tools, prefs)
        if first.strategy == "direct" and first.targets[0]["provider"] == "openrouter":
            return first, payload  # OpenRouter knows both fields itself
        drop = {"models"} | ({"provider"} if self._is_ours(names[0]) else set())
        targets = list(first.targets)
        for name in names[1:]:
            have = {(t["provider"], t["model"]) for t in targets}
            targets += [t for t in self._resolve_targets(name, messages, has_tools, prefs).targets if (t["provider"], t["model"]) not in have]
        if prefs:
            first = first._replace(use_cache=False)  # the stored answer may come from a provider that is not wanted now
        if len(names) > 1:
            first = first._replace(targets=targets[:12], decision=f"{first.decision} + models[{len(names) - 1}]")
        return first, {k: v for k, v in payload.items() if k not in drop}

    def _is_ours(self, name: str) -> bool:
        """A combo or an alias, with or without `:fast`, `:online` and the like."""
        base = split_variants(name.strip())[0]
        return base in self.combos or base.lower() in self.aliases

    def _resolve_targets(
        self, model_req: str, messages: list[dict[str, Any]], has_tools: bool, prefs: dict[str, Any] | None = None, variants: frozenset[str] = frozenset()
    ) -> Plan:
        req_clean = model_req.strip()
        # 0. `auto/coding:fast`. A model whose real name ends like this is left alone.
        if req_clean not in self.combos and req_clean.lower() not in self.aliases and self._is_ours(req_clean):
            base, found = split_variants(req_clean)
            plan = self._resolve_targets(base, messages, has_tools, prefs, variants | found)
            return plan._replace(online=plan.online or "online" in found)
        # 1. Persistent user-configured model alias
        aliased = self.aliases.get(req_clean.lower())
        if aliased and aliased.lower() != req_clean.lower():
            return self._resolve_targets(aliased, messages, has_tools, prefs, variants)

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
            smart: dict[str, Any] | None = None

            policy = self._policy()
            rot_override = str(policy["rotation_mode"])
            eff_strategy = strategy if rot_override == "combo-default" else rot_override
            quarantine = set(settings.get("spoof_quarantine") or [])
            if policy["reject_spoofed_models"] and quarantine:
                members = [m for m in members if m.get("provider") not in quarantine]

            excl_cookies_on_tools = bool(settings.get("smart_exclude_cookies_on_tools", True))
            if has_tools and req_clean == "auto/cookies":
                members.sort(key=lambda m: 0 if (self.providers.get(m["provider"]) or {}).get("supports_tools") else 1)

            if eff_strategy == "smart-routing":
                cls = self._classify_task(messages, has_tools)
                desired = cls["desired_role"]
                if desired == "uncensored" and "auto/uncensored" in self.combos:
                    members = list(self.combos["auto/uncensored"].get("members") or []) + members
                excluded_lanes = [
                    m["provider"]
                    for m in members
                    if has_tools
                    and (self.providers.get(m["provider"]) or {}).get("supports_tools") is False
                    and (excl_cookies_on_tools or (self.providers.get(m["provider"]) or {}).get("auth_mode") != "cookie")
                ]
                members = [m for m in members if m["provider"] not in excluded_lanes]
                members.sort(key=lambda m: (0 if m.get("role") == desired else (1 if m.get("role") != "keyless" else 2)))
                decision = f"smart-routing task={cls['task_type']} pool={desired} excl={len(excluded_lanes)}"
                smart = {**cls, "excluded_lanes": excluded_lanes}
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
            elif eff_strategy == "quota-aware":
                left = self.quota_left()  # nobody knows the limit of the others: they go between the full and the empty ones
                members.sort(key=lambda m: -left.get(m["provider"], 0.5))
                decision = "quota-aware most free requests left first"
            elif eff_strategy == "last-good":
                lucky = self.last_good.get(req_clean)
                members.sort(key=lambda m: (m["provider"], m["model"]) != lucky)
                decision = f"last-good {lucky[0]}" if lucky else "last-good nobody answered yet"
            elif eff_strategy == "hedged-race":
                eff_strategy = "race"  # the name `chat_completions` knows
                members.sort(key=lambda m: self.effective_reliability(m["provider"])[1])
                decision = "hedged-race fastest-2 parallel"

            ready_members = [m for m in members if self.is_provider_ready(m["provider"])]
            seen_p = {m["provider"] for m in ready_members}
            if policy["auto_failover_keyless"]:
                kl_fallbacks = sorted(
                    self.combos.get("auto/keyless", {}).get("members", []),
                    key=lambda fm: (-self.effective_reliability(fm["provider"])[0], self.effective_reliability(fm["provider"])[1]),
                )
                for fallback_m in kl_fallbacks:
                    if fallback_m["provider"] not in seen_p and self.is_provider_ready(fallback_m["provider"]):
                        if not (policy["reject_spoofed_models"] and fallback_m["provider"] in quarantine):
                            ready_members.append(fallback_m)
                            seen_p.add(fallback_m["provider"])
            if "fast" in variants or (prefs or {}).get("sort") in ("latency", "throughput"):
                ready_members.sort(key=lambda m: self.effective_reliability(m["provider"])[1])
                decision += " :fast"
            elif "best" in variants:
                ready_members.sort(key=lambda m: -self.effective_reliability(m["provider"])[0])
                decision += " :best"
            ready_members = self.models.not_locked(ready_members)
            if prefs:
                ready_members = apply_preferences(ready_members, prefs, lambda n: resolve_provider_id(n, self.providers))
            max_hops = max(1, min(int(policy["max_fallback_hops"]), 12))
            ready_members = ready_members[:max_hops]
            return Plan(req_clean, eff_strategy, bool(c.get("token_saver", True)), bool(c.get("terse", False)), bool(c.get("cache", True)), ready_members, decision, smart)

        # 3. Direct provider/model route. `openai/...`, `deepseek/...`, `nvidia/...` are also how OpenRouter names
        # models, so a vendor or a short name counts as a provider only with a key and if nobody lists the full name.
        if "/" in req_clean:
            head, mid = req_clean.split("/", 1)
            pid = resolve_provider_id(head, self.providers)
            sure = pid == head and pid not in VENDOR_IDS
            if sure or (self.key_pools.get(pid) and not any(req_clean in (p.get("models") or ()) for q, p in self.providers.items() if q != pid and self.is_provider_ready(q))):
                return Plan(req_clean, "direct", True, False, True, [{"provider": pid, "model": mid}], f"direct={pid}/{mid}")

        # 4. Exact or fuzzy match across ready providers
        ml = req_clean.lower()
        family_tokens = [tok for tok in re.split(r"[-_./:\s]+", ml) if len(tok) >= 3 and tok not in {"latest", "preview", "chat", "instruct"}]
        matched: list[dict[str, Any]] = []
        for pid, p in self.providers.items():
            if not self.is_provider_ready(pid):
                continue
            if p.get("vendor"):
                if self._may_use(p, ml):
                    matched.append({"provider": pid, "model": req_clean, "_match": 2})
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
            return Plan(req_clean, "abuz-rank", True, False, True, clean_matched, f"model-match={req_clean} ({len(matched)} ready)")

        # 5. Smart client-model intent routing (Claude Code / Cursor / Codex sending Opus 5.6, GPT-6.3 Astra, Gemini 4, etc.)
        if any(k in ml for k in ("opus", "astra", "carbon", "o3", "o1", "r1", "reason", "grok-4.7", "deepseek-v4.1-pro")):
            return self._resolve_targets("auto/smart" if "auto/smart" in self.combos else "auto/abuz", messages, has_tools)
        if any(k in ml for k in ("claude", "sonnet", "codex", "gpt-6", "gpt-5", "sol", "kimi-k3", "glm-5", "deepseek-v4")):
            return self._resolve_targets("auto/coding" if "auto/coding" in self.combos else "auto/free", messages, has_tools)
        return self._resolve_targets("auto/free", messages, has_tools)

    def keyless_warning(self, combo: str) -> str:
        """Text for the person if nobody with their own key serves the combo, else ""."""
        targets = self._resolve_targets(combo, [], True).targets
        if any(self.key_pools.get(t["provider"]) for t in targets):
            return ""
        names = ", ".join(dict.fromkeys(self.providers[t["provider"]]["name"] for t in targets))
        return f"Своих ключей для {combo} пока нет: отвечать будут {names}. Модель они выбирают сами, и код из запросов уходит к ним" if names else f"Для {combo} нет ни одного готового провайдера"

    @staticmethod
    def _may_use(p: dict[str, Any], model: str) -> bool:
        """Free gateways take any request, a vendor that may charge only one for its own model."""
        return not p.get("vendor") or model.lower().startswith(tuple(p["own_models"]))

    @staticmethod
    def _anthropic_headers(p: dict[str, Any], slot: KeySlot | None, client_headers: dict[str, str] | None = None) -> dict[str, str]:
        headers = {"Content-Type": "application/json", "anthropic-version": "2023-06-01", "User-Agent": USER_AGENT, **(client_headers or {})}
        if slot and slot.key:
            headers["x-api-key"] = slot.key
            if not p.get("vendor"):  # gateways differ in which one they read, Anthropic itself wants only x-api-key
                headers["Authorization"] = f"Bearer {slot.key}"
        return headers

    async def discover_models(self, pid: str) -> dict[str, Any]:
        """Ask the provider for its model list and remember it until the next reload."""
        p = self.providers[pid]
        if p.get("auth_mode") == "cookie":
            c_models = list(p.get("models") or [p.get("default_model") or "auto"])
            return {"ok": True, "provider_id": pid, "models": c_models, "models_count": len(c_models), "all_models": c_models, "status_code": 200, "latency_ms": 0}
        base = (p.get("api_base") or "").rstrip("/").removesuffix("/chat/completions")
        if not base and p.get("anthropic_base"):
            base = p["anthropic_base"].rstrip("/").removesuffix("/v1/messages").removesuffix("/v1") + "/v1"
        if not base or "{" in base:
            return {"ok": False, "provider_id": pid, "error": "У провайдера не задан адрес API", "models": []}
        headers = {"User-Agent": USER_AGENT}
        slot = self._pick_key(pid)
        if slot and slot.key:
            headers["Authorization"] = f"Bearer {slot.key}"
            if p.get("anthropic_base"):
                headers.update({"x-api-key": slot.key, "anthropic-version": "2023-06-01"})
        out: dict[str, Any] = {"ok": False, "provider_id": pid, "models": [], "models_count": 0}
        t0 = time.perf_counter()
        try:
            r = await self.client.get(f"{base}/models", headers=headers, timeout=8.0)
            out |= {"status_code": r.status_code, "latency_ms": int((time.perf_counter() - t0) * 1000)}
            data = r.json() if r.status_code == 200 else None
        except (httpx.HTTPError, ValueError) as exc:
            return out | {"latency_ms": int((time.perf_counter() - t0) * 1000), "error": str(exc)[:160] or type(exc).__name__}
        rows = data.get("data") if isinstance(data, dict) else data
        models = [str(m.get("id") or m.get("name") or "") if isinstance(m, dict) else str(m) for m in rows] if isinstance(rows, list) else []
        for row, name in zip(rows if isinstance(rows, list) else [], models):
            if isinstance(row, dict) and name:
                self.models.learn_window(pid, name, window_in_row(row))
        models = [m for m in models if m]
        if not models:
            return out | {"error": r.text[:160]}
        p["models"], p["api_models_count"] = models[:60], len(models)
        return out | {"ok": True, "models": models[:60], "models_count": len(models), "all_models": models}

    async def _real_model(self, pid: str, model: str) -> str:
        """`auto` is a word of ours that most gateways do not know: pick one of their chat models instead."""
        if model != "auto" or pid in VERIFIED_KEYLESS_PRIORITY:
            return model
        p = self.providers.get(pid) or {}
        if p.get("auth_mode") == "cookie":
            return str((p.get("models") or [p.get("default_model") or "auto"])[0])
        known, valid_until = self._auto_models.get(pid, ("", 0.0))
        if valid_until < time.time():
            names = (await self.discover_models(pid)).get("all_models") or []
            known = "auto" if "auto" in names else _pick_chat_model(names) or "auto"
            self._auto_models[pid] = (known, time.time() + (6 * 3600 if names else 600))
        return known

    @staticmethod
    def _openai_body(pid: str, model: str, request: dict[str, Any], stream: bool) -> dict[str, Any]:
        """Claude Code marks every request with `cache_control`. In the OpenAI format only Claude, and Gemini at
        OpenRouter, know this field, and a strict gateway refuses the whole request because of it."""
        body = {**request, "model": model, "stream": stream}
        if not ("claude" in model.lower() or (pid == "openrouter" and "gemini" in model.lower())):
            body.update({k: without_cache_marks(body[k]) for k in ("messages", "tools") if body.get(k)})
        return body

    async def _dispatch_cookie_adapter(
        self,
        pid: str,
        model: str,
        oai_payload: dict[str, Any],
        *,
        stream: bool,
    ) -> tuple[int, Any, str, int]:
        p = self.providers[pid]
        adapter = get_cookie_adapter(p)
        if not adapter:
            return 400, None, f"No cookie protocol adapter registered for {pid}", 0
        pool_len = len(self.key_pools.get(pid) or [])
        max_key_tries = min(max(pool_len, 1), 3)
        timeout_sec = float(self._policy()["request_timeout_sec"])
        last_st, last_err, last_lat = 401, "No browser cookie / session token configured", 0
        for _attempt in range(max_key_tries):
            slot = self._pick_key(pid)
            secret = slot.key if slot else ""
            if not secret and pid != "duck-ai":
                return 401, None, "No browser cookie / session token configured", 0
            t0 = time.perf_counter()
            try:
                st, out, err, lat = await adapter.complete(
                    self.client,
                    secret,
                    model,
                    oai_payload,
                    p,
                    stream=stream,
                    timeout=timeout_sec,
                )
            except Exception as exc:
                lat = int((time.perf_counter() - t0) * 1000)
                self._record_failure(pid, slot, 502, str(exc), latency_ms=lat)
                return 502, None, str(exc), lat
            if st == 200 and out is not None:
                self._record_success(pid, slot, latency_ms=lat)
                return 200, out, "", lat
            self._record_failure(pid, slot, st, err, latency_ms=lat)
            last_st, last_err, last_lat = st, err, lat
            if st in (401, 403, 429) and pool_len > 1:
                continue
            return st, None, err, lat
        return last_st, None, last_err, last_lat

    async def _call_openai_upstream(self, pid: str, model: str, oai_payload: dict[str, Any]) -> tuple[int, dict[str, Any] | None, str, int]:
        asked, model = model, await self._real_model(pid, model)
        p = self.providers[pid]
        if p.get("auth_mode") == "cookie":
            return await self._dispatch_cookie_adapter(pid, model, oai_payload, stream=False)
        base = (p.get("api_base") or "").rstrip("/")
        if not base:
            return 400, None, "Provider has no OpenAI api_base", 0
        url = base if base.endswith("/chat/completions") else f"{base}/chat/completions"

        pool_len = len(self.key_pools.get(pid) or [])
        max_key_tries = min(max(pool_len, 1), 3)
        last_st, last_err, last_lat = 401, "No API key configured", 0

        for _attempt in range(max_key_tries):
            slot = self._pick_key(pid)
            headers = {"Content-Type": "application/json", "User-Agent": USER_AGENT}
            if slot and slot.key:
                headers["Authorization"] = f"Bearer {slot.key}"
            elif not p.get("keyless"):
                return 401, None, "No API key configured", 0

            body = self._openai_body(pid, model, oai_payload, False)
            t0 = time.perf_counter()
            try:
                r = await self.client.post(url, headers=headers, json=body, timeout=self._timeout())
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
                if self._blame_request(pid, asked, r.status_code, err, oai_payload):
                    return r.status_code, None, err, lat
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
        asked, model = model, await self._real_model(pid, model)
        p = self.providers[pid]
        if p.get("auth_mode") == "cookie":
            st, stream_iter, err, _lat = await self._dispatch_cookie_adapter(pid, model, oai_payload, stream=True)
            return st, stream_iter, err
        base = (p.get("api_base") or "").rstrip("/")
        if not base:
            return 400, None, "Provider has no OpenAI api_base"
        url = base if base.endswith("/chat/completions") else f"{base}/chat/completions"

        pool_len = len(self.key_pools.get(pid) or [])
        max_key_tries = min(max(pool_len, 1), 3)
        last_st, last_err = 401, "No API key configured"

        for _attempt in range(max_key_tries):
            slot = self._pick_key(pid)
            headers = {"Content-Type": "application/json", "User-Agent": USER_AGENT}
            if slot and slot.key:
                headers["Authorization"] = f"Bearer {slot.key}"
            elif not p.get("keyless"):
                return 401, None, "No API key configured"

            body = self._openai_body(pid, model, oai_payload, True)
            req = self.client.build_request("POST", url, headers=headers, json=body, timeout=self._timeout())
            t0 = time.perf_counter()
            try:
                resp = await self.client.send(req, stream=True)
                self._apply_ratelimit_headers(pid, slot, resp.headers)
                if resp.status_code != 200:
                    err_txt = (await resp.aread()).decode("utf-8", errors="ignore")[:240]
                    await resp.aclose()
                    if self._blame_request(pid, asked, resp.status_code, err_txt, oai_payload):
                        return resp.status_code, None, err_txt
                    self._record_failure(pid, slot, resp.status_code, err_txt)
                    last_st, last_err = resp.status_code, err_txt
                    if resp.status_code in (401, 403, 429) and pool_len > 1:
                        continue
                    return resp.status_code, None, err_txt

                # Look at the first line before the client gets anything: a 200 with an error, a web page or nothing means failover
                aiter = resp.aiter_lines()
                first_lines: list[str] = []
                first_non_empty = ""
                try:
                    async for ln in aiter:
                        first_lines.append(ln)
                        if ln.strip() and not ln.startswith(":"):  # a comment (": OPENROUTER PROCESSING") is not an answer yet
                            first_non_empty = ln.strip()
                            break
                except Exception as exc:
                    await resp.aclose()
                    self._record_failure(pid, slot, 502, str(exc))
                    return 502, None, str(exc)

                ttft = int((time.perf_counter() - t0) * 1000)
                refusal = chunk_error(first_non_empty)
                if not first_non_empty.startswith(_SSE_LINE):  # nothing, a web page, or the whole answer at once
                    try:
                        whole = json.loads("\n".join([*first_lines, *[ln async for ln in aiter]]))
                    except ValueError:
                        whole = None
                    if isinstance(whole, dict) and whole.get("choices"):
                        await resp.aclose()
                        self._record_success(pid, slot, ttft)
                        return 200, _lines_of(_answer_as_sse(whole)), ""
                    refusal = str((whole.get("error") if isinstance(whole, dict) else "") or f"200 OK, but not a stream: {first_non_empty[:160]!r}")
                if refusal:
                    await resp.aclose()
                    self._record_failure(pid, slot, 502, refusal)
                    return 502, None, refusal[:240]

                async def _gen(_resp=resp, _aiter=aiter, _first=first_lines, _slot=slot, _ttft=ttft) -> AsyncIterator[str]:
                    try:
                        for fl in _first:
                            yield fl
                        async for line in _aiter:
                            if err := chunk_error(line):  # OpenRouter reports a failure like this
                                raise httpx.ReadError(err)
                            yield line
                        self._record_success(pid, _slot, _ttft)
                    except httpx.HTTPError as exc:
                        self._record_failure(pid, _slot, 502, f"stream broke off: {exc or type(exc).__name__}")
                        raise
                    finally:
                        await _resp.aclose()

                return 200, _gen(), ""
            except Exception as exc:
                self._record_failure(pid, slot, 502, str(exc))
                return 502, None, str(exc)

        return last_st, None, last_err

    async def _stream_anthropic_upstream(self, pid: str, model: str, anth_payload: dict[str, Any], client_headers: dict[str, str] | None = None) -> tuple[int, AsyncIterator[bytes] | None, str]:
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
            if not (slot and slot.key) and not p.get("keyless"):
                return 401, None, "No API key configured"
            headers = self._anthropic_headers(p, slot, client_headers)

            body = {**anth_payload, "model": model, "stream": True}
            req = self.client.build_request("POST", url, headers=headers, json=body, timeout=self._timeout())
            t0 = time.perf_counter()
            try:
                resp = await self.client.send(req, stream=True)
                if resp.status_code != 200:
                    err_txt = (await resp.aread()).decode("utf-8", errors="ignore")[:240]
                    await resp.aclose()
                    if self._blame_request(pid, model, resp.status_code, err_txt, anth_payload):
                        return resp.status_code, None, err_txt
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
                        if ln.strip() and not ln.startswith(":"):  # a comment (": OPENROUTER PROCESSING") is not an answer yet
                            first_non_empty = ln.strip()
                            break
                except Exception as exc:
                    await resp.aclose()
                    self._record_failure(pid, slot, 502, str(exc))
                    return 502, None, str(exc)

                if not first_non_empty.startswith(_SSE_LINE) or first_non_empty.startswith("event: error"):
                    first_non_empty = " ".join([first_non_empty, *[ln async for ln in aiter]])[:200]
                    await resp.aclose()
                    self._record_failure(pid, slot, 502, first_non_empty or "Empty Anthropic SSE stream")
                    last_st, last_err = 502, first_non_empty or "Empty Anthropic SSE stream"
                    continue

                ttft = int((time.perf_counter() - t0) * 1000)

                async def _bgen(_resp=resp, _aiter=aiter, _first=first_lines, _slot=slot, _ttft=ttft) -> AsyncIterator[bytes]:
                    try:
                        for fl in _first:
                            yield (fl + "\n").encode("utf-8")
                        async for line in _aiter:
                            if line.startswith("event: error"):
                                raise httpx.ReadError(await anext(_aiter, ""))  # the next line says why
                            yield (line + "\n").encode("utf-8")
                        self._record_success(pid, _slot, _ttft)
                    except httpx.HTTPError as exc:
                        self._record_failure(pid, _slot, 502, f"stream broke off: {exc or type(exc).__name__}")
                        raise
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
                    "SELECT COALESCE(SUM(ok),0), COALESCE(SUM(prompt_tokens),0), COALESCE(SUM(completion_tokens),0) FROM telemetry WHERE combo=? AND ts>=?",
                    (combo, since),
                ).fetchone()
            calls_today = int(row[0] or 0)
            est_cost = (int(row[1] or 0) * 3.0 + int(row[2] or 0) * 15.0) / 1_000_000.0
            if max_calls > 0 and calls_today >= max_calls:
                return False, f"Combo '{combo}' daily call ceiling reached ({calls_today}/{max_calls})", b
            if max_cost > 0 and est_cost >= max_cost:
                return False, f"Combo '{combo}' daily cost ceiling reached (${est_cost:.2f}/${max_cost:.2f})", b
        return True, "", b

    def _admit(self, combo: str, tenant_id: str, messages: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, Any], dict[str, Any]]:
        """Limits, budgets and guardrails, the same for every protocol. Returns (messages, settings, budget)."""
        admitted, why, budget = self._check_combo_admission(combo, tenant_id)
        if not admitted:
            raise PermissionError(why)
        settings = self.cp.get_settings()
        rails = dict(settings.get("guardrails") or {})
        if not rails.get("enabled", True):
            rails = {}  # the panel is off, which leaves only the separate "Secret Scrub" switch
        rails["redact_secrets"] = bool(rails.get("redact_secrets", True) and settings.get("secret_scrub", True))
        res = evaluate_guardrails(messages, rails)
        if res["blocked"]:
            raise GuardrailBlocked(res["reason"])
        return res["messages"], settings, budget

    @staticmethod
    def _cap_output(request: dict[str, Any], settings: dict[str, Any], budget: dict[str, Any]) -> None:
        cap = int(budget.get("max_output_tokens") or settings.get("max_output_tokens") or 0)
        field = "max_completion_tokens" if request.get("max_completion_tokens") else "max_tokens"
        if cap > 0 and (not request.get(field) or int(request[field]) > cap):
            request[field] = cap

    async def _run_fusion(self, targets: list[dict[str, Any]], oai_payload: dict[str, Any], combo: str, saved: int) -> dict[str, Any]:
        panel = targets[:3]
        results = await asyncio.gather(*(self._call_openai_upstream(m["provider"], m["model"], oai_payload) for m in panel))
        good = [
            (m["provider"], m["model"], data, lat)
            for m, (st, data, _, lat) in zip(panel, results)
            if st == 200 and data and (((data.get("choices") or [{}])[0].get("message") or {}).get("content") or "").strip()
        ]
        for m, (st, _, err, lat) in zip(panel, results):
            if st != 200:
                self._log_telemetry(combo=combo, strategy="fusion", provider_id=m["provider"], model=m["model"], protocol="openai", status_code=st, ok=False, latency_ms=lat, saved_tokens=saved, decision=f"fusion panel: {err[:120]}")
        if not good:
            raise RuntimeError("Fusion panel failed across all healthy providers")

        judge_pid, judge_mid, answer, lat = good[0]
        note = "fusion single survivor"
        if len(good) > 1:
            user_q = next((str(m.get("content", "")) for m in reversed(oai_payload.get("messages", [])) if m.get("role") == "user"), "")
            candidates = "\n\n".join(f"### Candidate {i+1} ({pid}/{mid}):\n{((d.get('choices') or [{}])[0].get('message') or {}).get('content', '')}" for i, (pid, mid, d, _) in enumerate(good))
            st, jdata, _, jlat = await self._call_openai_upstream(
                judge_pid, judge_mid,
                {"messages": [{"role": "system", "content": "Synthesize the strongest, most accurate final answer from the candidates below. Output ONLY the final answer."}, {"role": "user", "content": f"Request:\n{user_q}\n\n{candidates}"}], "temperature": 0.2},
            )
            if st == 200 and jdata:
                answer, lat, note = jdata, jlat, f"fusion panel={len(good)}"
            else:
                note = f"fusion judge failed (HTTP {st}), first answer of {len(good)}"
        self._log_telemetry(combo=combo, strategy="fusion", provider_id=judge_pid, model=judge_mid, protocol="openai", status_code=200, ok=True, latency_ms=lat, saved_tokens=saved, decision=note)
        answer["_iishko"] = {"provider": judge_pid, "model": judge_mid, "strategy": "fusion", "panel_ok": len(good), "saved_tokens": saved}
        return answer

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
        self._log_telemetry(combo=combo, strategy="swarm", provider_id=manager["provider"], model=manager["model"], protocol="openai", status_code=sst, ok=False, latency_ms=total_lat, saved_tokens=saved, decision="swarm synthesis failed")
        raise RuntimeError("Swarm synthesis failed")

    async def chat_completions(
        self,
        payload: dict[str, Any],
        tenant_id: str = "default",
        plan: Plan | None = None,
        protocol: str = "openai",
    ) -> dict[str, Any] | tuple[AsyncIterator[bytes], dict[str, str]]:
        """Route an OpenAI chat request. `plan` is for callers that have already resolved it, `protocol` is what the client speaks (for logs)."""
        req_model = str(payload.get("model") or "auto/abuz")
        stream = bool(payload.get("stream", False))
        raw_messages = list(payload.get("messages") or [])
        has_tools = bool(payload.get("tools"))
        if plan is None:
            plan, payload = self.plan_request(payload, raw_messages, has_tools, req_model)
        combo, strategy, token_saver, terse, use_cache, targets, decision, smart_meta, online = plan
        opts = REQUEST_OPTS.get()
        if not targets:
            raise RuntimeError("No ready providers available. Add a free API key in iishkoRouter dashboard or reset circuit breakers.")
        if has_tools and strategy in ("fusion", "swarm"):
            strategy = "fallback"  # they merge texts, a tool call cannot be merged
        if stream and strategy in ("fusion", "swarm", "cascade"):
            # These have to see the whole answer before they can judge it, so it is streamed in one piece.
            data = await self.chat_completions({**payload, "stream": False}, tenant_id, plan, protocol)
            meta = data["_iishko"]
            return _answer_as_sse(data), {
                "X-Iishko-Provider": meta["provider"],
                "X-Iishko-Model": meta["model"],
                "X-Iishko-Strategy": strategy,
                "X-Iishko-Prompt-Tokens": str((data.get("usage") or {}).get("prompt_tokens") or estimate_payload_tokens(raw_messages, payload.get("tools"))),
                "X-Iishko-Saved-Tokens": str(meta.get("saved_tokens", 0)),
                "X-Iishko-Cache": "MISS",
            }

        safe_messages, settings, budget_cfg = self._admit(combo, tenant_id, raw_messages)
        if online:
            safe_messages, found = await self._with_web_search(safe_messages)
            decision += f" :online {found}"
        safe_messages, payload, _pp_actions = apply_prompt_policy(safe_messages, payload, settings.get("prompt_policy") or {})
        untouched = opts.get("token_saver") == "off"
        eff_token_saver = bool(token_saver and settings.get("token_saver", True)) and not untouched
        eff_terse = bool(terse or settings.get("terse_mode", False)) and not untouched
        eff_yagni = bool(settings.get("yagni_mode", False)) and not untouched
        eff_cache = bool(use_cache and settings.get("cache_enabled", True)) and opts.get("cache") != "off"
        wants_json = isinstance(payload.get("response_format"), dict) and payload["response_format"].get("type") in ("json_object", "json_schema")

        compacted_msgs, saved_tokens = compact_openai_messages(
            safe_messages,
            enable_tool_compact=eff_token_saver,
            terse=eff_terse,
            yagni=eff_yagni,
            recall_store=self.recall_store,
        )

        oai_req = {**payload, "messages": compacted_msgs}
        self._cap_output(oai_req, settings, budget_cfg)

        # Tenant-isolated direct hash cache (never hits on streaming or tool calls)
        ckey = None
        if eff_cache and not stream and not has_tools:
            ckey = self._make_cache_key(tenant_id, combo, oai_req)
            cached = None if opts.get("cache") == "refresh" else self._cache_get(ckey)
            if cached:
                self._log_telemetry(
                    combo=combo, strategy=strategy, provider_id=cached["_iishko"]["provider"], model=cached["_iishko"]["model"],
                    protocol="cache-hit", status_code=200, ok=True, latency_ms=1, saved_tokens=saved_tokens, cache_hit=True, decision="tenant-cache HIT",
                )
                return cached

        est_prompt_tok = estimate_payload_tokens(compacted_msgs, oai_req.get("tools"))
        targets = self.models.that_fit(targets, est_prompt_tok)
        last_user_preview = next((str(m.get("content", "")) for m in reversed(raw_messages) if m.get("role") == "user"), "")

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
                count_wanted = bool((oai_req.get("stream_options") or {}).get("include_usage"))
                status, note = 200, dec_note
                try:
                    async for ln in line_iter:
                        s = ln.strip()
                        if count_wanted and s.startswith("data:") and s[5:].strip() == "[DONE]":  # the gateway did not count
                            n_out = estimate_tokens("".join(out_parts))
                            usage = {"prompt_tokens": in_tok, "completion_tokens": n_out, "total_tokens": in_tok + n_out}
                            chunk = {"id": "usage", "object": "chat.completion.chunk", "created": int(time.time()), "model": mid, "choices": [], "usage": usage}
                            yield f"data: {json.dumps(chunk)}\n\n".encode("utf-8")
                        yield (ln + "\n").encode("utf-8")
                        if s.startswith("data:") and s[5:].strip() not in ("", "[DONE]"):
                            try:
                                ch = json.loads(s[5:].strip())
                                d = ((ch.get("choices") or [{}])[0].get("delta") or {})
                                piece = d.get("content") or d.get("reasoning_content") or d.get("reasoning") or ""
                                if piece:
                                    out_parts.append(str(piece))
                                u = ch.get("usage")
                                if isinstance(u, dict):
                                    count_wanted = count_wanted and not u.get("prompt_tokens")
                                    if u.get("prompt_tokens"):
                                        in_tok = int(u["prompt_tokens"])
                                    if u.get("completion_tokens"):
                                        out_tok = int(u["completion_tokens"])
                            except Exception:
                                pass
                except httpx.HTTPError as exc:  # half an answer is not a success
                    status, note = 502, f"stream broke off: {exc or type(exc).__name__}"
                finally:
                    full_out = "".join(out_parts)
                    if out_tok <= 0:
                        out_tok = estimate_tokens(full_out)
                    self._log_telemetry(
                        combo=combo, strategy=strategy, provider_id=pid, model=mid, protocol=f"{protocol}-sse",
                        status_code=status, ok=status == 200, latency_ms=ttft_ms, prompt_tokens=in_tok,
                        completion_tokens=out_tok, saved_tokens=saved_tokens, decision=note,
                    )
                    if smart_meta:
                        self.cp.add_smart_routing_log(
                            combo=combo, task_type=smart_meta["task_type"], reason=smart_meta["reason"],
                            selected_pool=smart_meta["desired_role"], excluded_lanes=smart_meta["excluded_lanes"],
                            provider_id=pid, model=mid, latency_ms=ttft_ms, ok=status == 200,
                        )
                    if settings.get("enable_request_logs"):
                        self.cp.add_request_log(
                            protocol=f"{protocol}-sse", model_req=req_model, provider_id=pid, model_used=mid,
                            status_code=status, latency_ms=ttft_ms, saved_tokens=saved_tokens,
                            req_preview=last_user_preview, resp_preview=full_out[:400],
                        )
                if status != 200:  # otherwise the client takes the half for the whole answer
                    error = {"error": {"message": f"{pid}: {note}", "type": "upstream_error", "code": status}}
                    yield f"\ndata: {json.dumps(error, ensure_ascii=False)}\n\n".encode("utf-8")

            hdrs = {
                "X-Iishko-Provider": pid,
                "X-Iishko-Model": mid,
                "X-Iishko-Strategy": strategy,
                "X-Iishko-TTFT-Ms": str(ttft_ms),
                "X-Iishko-Prompt-Tokens": str(est_prompt_tok),
                "X-Iishko-Saved-Tokens": str(saved_tokens),
                "X-Iishko-Cache": "MISS",
            }
            return _byte_stream(), hdrs

        errors: list[str] = []

        def _missed(target: dict[str, Any], proto: str, status: int, err: str, lat: int) -> None:
            errors.append(f"{target['provider']}/{target['model']}: HTTP {status}")
            self._log_telemetry(
                combo=combo, strategy=strategy, provider_id=target["provider"], model=target["model"], protocol=proto,
                status_code=status, ok=False, latency_ms=lat, saved_tokens=saved_tokens, decision=f"failover: {err[:120]}",
            )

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
                            else:
                                _missed(res_tuple[0], f"{protocol}-sse", res_tuple[1], res_tuple[3], res_tuple[4])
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
                            if res_tuple[1] != 200 or not res_tuple[2]:
                                _missed(res_tuple[0], protocol, res_tuple[1], res_tuple[3], res_tuple[4])
                            elif winner_n is None:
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
                            combo=combo, strategy="race", provider_id=pid, model=mid, protocol=protocol, status_code=200, ok=True,
                            latency_ms=wlat, prompt_tokens=int(usage.get("prompt_tokens") or est_prompt_tok),
                            completion_tokens=int(usage.get("completion_tokens") or estimate_tokens(txt)),
                            saved_tokens=saved_tokens, decision=f"race winner of {len(racers)} ({wlat}ms)",
                        )
                        if settings.get("enable_request_logs"):
                            self.cp.add_request_log(
                                protocol=protocol, model_req=req_model, provider_id=pid, model_used=mid,
                                status_code=200, latency_ms=wlat, saved_tokens=saved_tokens,
                                req_preview=last_user_preview, resp_preview=txt,
                            )
                        wdata["_iishko"] = {"provider": pid, "model": mid, "strategy": "race", "latency_ms": wlat, "saved_tokens": saved_tokens, "cache": "MISS", "decision": f"race winner ({wlat}ms)"}
                        if ckey:
                            self._cache_put(ckey, wdata, pid, mid)
                        return wdata
                    targets = targets[2:]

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
                    _missed(target, f"{protocol}-sse", st, err, ttft_ms)
                else:
                    st, data, err, lat = await self._call_openai_upstream(pid, mid, oai_req)
                    if st == 200 and data:
                        if wants_json and settings.get("json_unwrap", True):
                            self._unwrap_json_fence(data)
                        txt = ((data.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
                        called_tool = bool(((data.get("choices") or [{}])[0].get("message") or {}).get("tool_calls"))
                        if strategy == "cascade" and not called_tool and idx < len(targets) - 1 and (not txt.strip() or (len(txt) < 120 and re.search(r"\b(cannot|sorry|unable|i don't know)\b", txt, re.I))):
                            errors.append(f"{pid}/{mid}: cascade escalated")
                            continue
                        usage = data.get("usage") or {}
                        self._log_telemetry(
                            combo=combo, strategy=strategy, provider_id=pid, model=mid, protocol=protocol, status_code=200, ok=True,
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
                                protocol=protocol, model_req=req_model, provider_id=pid, model_used=mid,
                                status_code=200, latency_ms=lat, saved_tokens=saved_tokens,
                                req_preview=last_user_preview, resp_preview=txt,
                            )
                        data["_iishko"] = {"provider": pid, "model": mid, "strategy": strategy, "latency_ms": lat, "saved_tokens": saved_tokens, "cache": "MISS", "decision": decision}
                        if ckey:
                            self._cache_put(ckey, data, pid, mid)
                        return data
                    _missed(target, protocol, st, err, lat)

            raise RuntimeError("All providers in chain failed: " + " | ".join(errors[:5]))
        finally:
            self.active_inflight[tenant_id] = max(0, self.active_inflight.get(tenant_id, 1) - 1)

    async def anthropic_messages(
        self, payload: dict[str, Any], tenant_id: str = "default", client_headers: dict[str, str] | None = None
    ) -> dict[str, Any] | tuple[AsyncIterator[bytes], dict[str, str]]:
        """Anthropic-native gateways get the payload as it is, with the client's `anthropic-*` headers. For all
        others the request goes through `chat_completions`, so settings, limits, cache, strategies and logs work
        for Claude Code as well.
        """
        req_model = str(payload.get("model") or "auto/coding")
        oai_req = anthropic_to_openai_request(payload, req_model)
        route, payload = self.plan_request({**payload, "model": req_model}, oai_req["messages"], bool(payload.get("tools")), req_model)
        if not route.targets:
            raise RuntimeError("No ready providers available for Anthropic Messages API.")

        def _is_native(target: dict[str, Any]) -> bool:
            p = self.providers[target["provider"]]
            return bool(p.get("anthropic_compatible") and p.get("anthropic_base"))

        errors: list[str] = []
        for native, group in itertools.groupby(route.targets, key=_is_native):  # keeps the order of the combo
            plan = route._replace(targets=list(group))
            if native:
                res = await self._anthropic_native(payload, tenant_id, plan, errors, client_headers)
                if res is not None:
                    return res
                continue
            try:
                answer = await self.chat_completions(oai_req, tenant_id, plan, protocol="anthropic")
            except RuntimeError as exc:
                errors.append(str(exc))
                continue
            if isinstance(answer, tuple):
                stream_iter, hdrs = answer
                return openai_sse_to_anthropic_sse(stream_iter, hdrs["X-Iishko-Model"], int(hdrs["X-Iishko-Prompt-Tokens"])), {**hdrs, "X-Iishko-Translated": "openai->anthropic"}
            return openai_to_anthropic_response(answer, answer["_iishko"]["model"], estimate_payload_tokens(oai_req["messages"], oai_req.get("tools")))
        raise RuntimeError("All providers failed for /v1/messages: " + " | ".join(errors[:5]))

    async def _with_web_search(self, messages: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], str]:
        """`:online`. Returns the messages and a word for the log. A search that fails does not stop the answer."""
        question = scrub_secrets(last_question(messages))[:300]
        if not question:
            return messages, "nothing to search for"
        try:
            note = search_note((await self.web_search(question))["results"])
        except (httpx.HTTPError, ValueError) as exc:
            return messages, f"search failed: {type(exc).__name__}"
        return (add_to_last_user(messages, note), "found") if note else (messages, "found nothing")

    async def _anthropic_native(
        self,
        payload: dict[str, Any],
        tenant_id: str,
        plan: Plan,
        errors: list[str],
        client_headers: dict[str, str] | None = None,
    ) -> dict[str, Any] | tuple[AsyncIterator[bytes], dict[str, str]] | None:
        """Try the Anthropic-compatible targets one by one. None means all of them failed."""
        combo, strategy, token_saver, terse, _cache, targets, decision, _smart, online = plan
        messages, settings, budget = self._admit(combo, tenant_id, list(payload.get("messages") or []))
        if online:
            messages, found = await self._with_web_search(messages)
            decision += f" :online {found}"
        untouched = REQUEST_OPTS.get().get("token_saver") == "off"
        policy_msgs, _, _ = apply_prompt_policy([], {}, settings.get("prompt_policy") or {})
        body, saved_tokens = compact_anthropic_payload(
            {**payload, "messages": without_unsigned_thinking(messages)},
            enable_tool_compact=bool(token_saver and settings.get("token_saver", True)) and not untouched,
            terse=bool(terse or settings.get("terse_mode", False)) and not untouched,
            yagni=bool(settings.get("yagni_mode", False)) and not untouched,
            extra_system=policy_msgs[0]["content"] if policy_msgs else "",
            recall_store=self.recall_store,
        )
        self._cap_output(body, settings, budget)
        targets = self.models.that_fit(targets, estimate_payload_tokens(body.get("system"), body.get("messages"), body.get("tools")))

        def _log(pid: str, mid: str, protocol: str, status: int, lat: int, usage: dict[str, Any], note: str) -> None:
            self._log_telemetry(
                combo=combo, strategy=strategy, provider_id=pid, model=mid, protocol=protocol, status_code=status, ok=status == 200, latency_ms=lat,
                prompt_tokens=int(usage.get("input_tokens") or 0), completion_tokens=int(usage.get("output_tokens") or 0), saved_tokens=saved_tokens, decision=f"{decision} {note}",
            )

        async def _counted(src: AsyncIterator[bytes], pid: str, mid: str, ttft: int, note: str) -> AsyncIterator[bytes]:
            usage: dict[str, Any] = {}
            status = 200
            try:
                async for chunk in src:
                    for kind, num in re.findall(rb'"(input|output)_tokens"\s*:\s*(\d+)', chunk):
                        usage[f"{kind.decode()}_tokens"] = int(num)
                    yield chunk
            except httpx.HTTPError as exc:
                status, note = 502, f"stream broke off: {exc or type(exc).__name__}"
            finally:
                _log(pid, mid, "anthropic-native-sse", status, ttft, usage, note)
            if status != 200:
                yield b"\n" + anthropic_error_event(f"{pid}: {note}")

        self.active_inflight[tenant_id] = self.active_inflight.get(tenant_id, 0) + 1
        try:
            for idx, target in enumerate(targets):
                pid = target["provider"]
                mid = await self._real_model(pid, target["model"])
                p = self.providers[pid]
                note = f"native try={idx + 1}"
                if payload.get("stream"):
                    t0 = time.perf_counter()
                    st, bstream, err = await self._stream_anthropic_upstream(pid, mid, body, client_headers)
                    ttft = int((time.perf_counter() - t0) * 1000)
                    if st == 200 and bstream is not None:
                        return _counted(bstream, pid, mid, ttft, note), {"X-Iishko-Provider": pid, "X-Iishko-Model": mid, "X-Iishko-Translated": "native"}
                    errors.append(f"{pid}/{mid}: native-sse HTTP {st}")
                    _log(pid, mid, "anthropic-native-sse", st, ttft, {}, f"failover: {err[:120]}")
                    continue
                pool_len = len(self.key_pools.get(pid) or [])
                for _attempt in range(min(max(pool_len, 1), 3)):
                    slot = self._pick_key(pid)
                    if not (slot or p.get("keyless")):
                        errors.append(f"{pid}/{mid}: no API key")
                        break
                    abase = p["anthropic_base"].rstrip("/")
                    url = abase if abase.endswith("/v1/messages") else f"{abase}/v1/messages"
                    headers = self._anthropic_headers(p, slot, client_headers)
                    t0 = time.perf_counter()
                    try:
                        r = await self.client.post(url, headers=headers, json={**body, "model": mid, "stream": False}, timeout=self._timeout())
                        lat = int((time.perf_counter() - t0) * 1000)
                        if r.status_code == 200:
                            data = r.json()
                            self._record_success(pid, slot, lat)
                            _log(pid, mid, "anthropic-native", 200, lat, data.get("usage") or {}, note)
                            return data
                        if not self._blame_request(pid, target["model"], r.status_code, r.text[:240], body):
                            self._record_failure(pid, slot, r.status_code, r.text[:160])
                        errors.append(f"{pid}/{mid}: HTTP {r.status_code}")
                        _log(pid, mid, "anthropic-native", r.status_code, lat, {}, f"failover: {r.text[:120]}")
                        if r.status_code not in (401, 403, 429) or pool_len <= 1:
                            break
                    except Exception as exc:
                        self._record_failure(pid, slot, 502, str(exc))
                        errors.append(f"{pid}/{mid}: {exc}")
                        break
            return None
        finally:
            self.active_inflight[tenant_id] = max(0, self.active_inflight.get(tenant_id, 1) - 1)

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
            candidates += [(p["id"], req_model) for p in ready if self._may_use(p, req_model)][:8]
        if not candidates:
            raise RuntimeError("No ready OpenAI-compatible providers available for /v1/embeddings.")

        errors: list[str] = []
        for pid, mid in candidates:
            p = self.providers[pid]
            base = (p.get("api_base") or "").rstrip("/")
            url = base if base.endswith("/embeddings") else f"{base}/embeddings"
            slot = self._pick_key(pid)
            headers = {"Content-Type": "application/json", "User-Agent": USER_AGENT}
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
                        self._record_success(pid, slot, lat)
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
        self._auto_models.pop(pid, None)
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
        mid = await self._real_model(pid, p.get("default_model") or "auto")
        if not p.get("api_base") and p.get("anthropic_base"):
            abase = p["anthropic_base"].rstrip("/")
            url = abase if abase.endswith("/v1/messages") else f"{abase}/v1/messages"
            slot = self._pick_key(pid)
            headers = self._anthropic_headers(p, slot)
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

    async def verify_cookie_session(self, pid: str, raw_cookie: str = "", custom_base: str = "") -> dict[str, Any]:
        resolved = resolve_provider_id(pid, self.providers) or pid
        if resolved not in self.providers:
            raise KeyError(f"Unknown provider: {pid}")
        p = dict(self.providers[resolved])
        adapter = get_cookie_adapter(p)
        if not adapter:
            return {"ok": False, "provider_id": resolved, "status": 400, "detail": "Провайдер не является Web-Cookie адаптером"}
        if custom_base and custom_base.strip():
            ok_u, err_u = validate_external_url(custom_base.strip())
            if not ok_u:
                return {"ok": False, "provider_id": resolved, "status": 400, "detail": err_u}
            p["api_base"] = custom_base.strip().rstrip("/")
        secret = (raw_cookie or "").strip()
        if secret:
            parsed = parse_cookie_blob(secret, resolved)
            if parsed.get("ok") and parsed.get("cookie"):
                secret = str(parsed["cookie"])
                if not custom_base and parsed.get("api_base") and resolved in ("openwebui-cookie", "newapi-cookie-bridge"):
                    ok_u, err_u = validate_external_url(str(parsed["api_base"]))
                    if not ok_u:
                        return {"ok": False, "provider_id": resolved, "status": 400, "detail": err_u}
                    p["api_base"] = str(parsed["api_base"]).rstrip("/")
        else:
            slot = self._pick_key(resolved)
            secret = slot.key if slot else ""
        if not secret and resolved != "duck-ai":
            return {"ok": False, "provider_id": resolved, "status": 401, "detail": "Cookie или токен сессии не заданы"}
        res = await adapter.verify_session(self.client, secret, p)
        return {"provider_id": resolved, "name": p.get("name", resolved), "has_curl_cffi": HAS_CURL_CFFI, **res}

    # ==========================================================================
    # 1-Click Quick-Add, Local Auto-Import, Enable Keyless & Config Sync
    # ==========================================================================

    def _add_key(self, pid: str, key: str) -> bool:
        keys = [slot.key for slot in self.key_pools.get(pid) or []]
        if key in keys:
            return False
        self.save_provider_config(pid, api_keys=[*keys, key], enabled=True)
        return True

    def quick_add(self, raw_text: str) -> dict[str, Any]:
        added: list[dict[str, Any]] = []
        errors: list[str] = []
        for item in parse_quick_add_input(raw_text, self.providers):
            if item["kind"] == "unknown":
                errors.append(item["error"])
                continue
            pid = item["provider_id"]
            if item["kind"] == "cookie":
                cbase = str(item.get("api_base") or "").strip()
                if cbase:
                    ok_u, err_u = validate_external_url(cbase)
                    if not ok_u:
                        errors.append(f"{pid}: {err_u}")
                        continue
                keys = [slot.key for slot in self.key_pools.get(pid) or []]
                ckey = item["key"]
                if ckey and ckey not in keys:
                    keys = [*keys, ckey]
                self.save_provider_config(pid, api_keys=keys, enabled=True, custom_base=cbase or None)
            elif item["kind"] == "key":
                self._add_key(pid, item["key"])
            else:
                key = item["key"]
                pid = self.add_custom_provider(
                    {"id": pid, "name": item["name"], "api_base": item["api_base"], "api_keys": [key] if key else [], "keyless": not key, "models": [item["default_model"]]}
                )["id"]
            added.append({"provider_id": pid, "name": self.providers[pid]["name"], "kind": item["kind"], "source": item["source"], "vendor": bool(self.providers[pid].get("vendor"))})
        return {"ok": bool(added), "added": added, "errors": errors, "added_count": len(added)}

    def auto_import_local(self) -> dict[str, Any]:
        found = scan_local_environment(self.providers)
        imported: list[dict[str, Any]] = []
        skipped = [{"name": self.providers[item["provider_id"]]["name"], "source": item["source"], "reason": item["skip"]} for item in found if item.get("skip")]
        for item in found:
            pid = item["provider_id"]
            if item.get("key") and self._add_key(pid, item["key"]):
                imported.append({"provider_id": pid, "name": self.providers[pid]["name"], "source": item["source"], "vendor": bool(self.providers[pid].get("vendor"))})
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
            "skipped": skipped,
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
            "combos": {name: c for name, c in self.combos.items() if c.get("custom")},  # the built-in ones must keep updating with the router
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
        oai_req = gemini_to_openai_request(payload, model, stream)
        res = await self.chat_completions(oai_req, tenant_id=tenant_id, protocol="gemini")
        if stream and isinstance(res, tuple):
            stream_iter, hdrs = res
            return openai_sse_to_gemini_sse(stream_iter, int(hdrs.get("X-Iishko-Prompt-Tokens") or 0)), {**hdrs, "X-Iishko-Protocol": "gemini-v1beta-sse"}
        assert isinstance(res, dict)
        msg = ((res.get("choices") or [{}])[0].get("message") or {})
        reply = str(msg.get("content") or msg.get("reasoning_content") or msg.get("reasoning") or "")
        called = gemini_call_parts(msg.get("tool_calls") or [])
        out_parts = [*([{"text": reply}] if reply or not called else []), *called]
        usage = res.get("usage") or {}
        tok_in = int(usage.get("prompt_tokens") or estimate_payload_tokens(oai_req["messages"], oai_req.get("tools")))
        tok_out = int(usage.get("completion_tokens") or estimate_payload_tokens(out_parts))
        cut = (res.get("choices") or [{}])[0].get("finish_reason") == "length"
        return {
            "candidates": [{"content": {"role": "model", "parts": out_parts}, "finishReason": "MAX_TOKENS" if cut else "STOP", "index": 0}],
            "usageMetadata": {"promptTokenCount": tok_in, "candidatesTokenCount": tok_out, "totalTokenCount": tok_in + tok_out},
            "_iishko": res.get("_iishko") or {},
        }

    async def images_generations(self, payload: dict[str, Any]) -> dict[str, Any]:
        """OpenAI-compatible /v1/images/generations: `provider/model`, or Pollinations when no provider is named."""
        prompt = str(payload.get("prompt") or "").strip()
        if not prompt:
            raise ValueError("prompt is required")
        model = str(payload.get("model") or "flux")
        size = str(payload.get("size") or "1024x1024")
        w, h = (size.split("x") + ["1024"])[:2]
        if "/" in model and model.split("/", 1)[0] in self.providers:
            pid, mid = model.split("/", 1)
            p = self.providers[pid]
            base = (p.get("api_base") or "").rstrip("/")
            slot = self._pick_key(pid)
            if not base or not (slot or p.get("keyless")):
                raise RuntimeError(f"{pid}: нет ключа или адреса API")
            headers = {"Authorization": f"Bearer {slot.key}"} if slot else {}
            r = await self.client.post(f"{base}/images/generations", headers=headers, json={**payload, "model": mid})
            if r.status_code != 200:
                raise RuntimeError(f"{pid}: HTTP {r.status_code} {r.text[:160]}")
            return r.json()
        img_url = f"https://image.pollinations.ai/prompt/{quote(prompt, safe='')}?width={w}&height={h}&model={quote(model, safe='')}&nologo=true"
        t0 = time.perf_counter()
        try:
            r = await self.client.get(img_url)
            status, ok = r.status_code, r.status_code == 200 and r.headers.get("content-type", "").startswith("image/")
        except httpx.HTTPError:
            status, ok = 502, False
        lat = int((time.perf_counter() - t0) * 1000)
        self._log_telemetry(combo="images", strategy="direct", provider_id="pollinations", model=model, protocol="openai-images", status_code=status, ok=ok, latency_ms=lat, decision="pollinations image")
        if not ok:
            raise RuntimeError(f"Pollinations не отдал картинку (HTTP {status}). Можно указать своего провайдера: «провайдер/модель»")
        image = {"b64_json": base64.b64encode(r.content).decode()} if payload.get("response_format") == "b64_json" else {"url": img_url}
        return {"created": int(time.time()), "data": [{**image, "revised_prompt": prompt}], "_iishko": {"provider": "pollinations", "model": model}}

    async def audio_transcriptions(self, file_bytes: bytes, filename: str, model: str = "whisper-large-v3-turbo") -> dict[str, Any]:
        """OpenAI-compatible /v1/audio/transcriptions routing via Groq / OpenAI / configured STT providers."""
        candidates = [pid for pid in ("groq", "openai", "deepinfra") if self.is_provider_ready(pid) and self._may_use(self.providers[pid], model)]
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
        candidates = [pid for pid in ("openai", "groq", "siliconflow") if self.is_provider_ready(pid) and self._may_use(self.providers[pid], str(payload.get("model") or ""))]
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
        """/v1/search: Keenable with a key, otherwise DuckDuckGo Instant Answers (topic summaries, not a web index)."""
        q = (query or "").strip()
        if not q:
            raise ValueError("query is required")
        note = "DuckDuckGo Instant Answers это справки по темам, а не поиск по вебу. Для настоящего поиска добавь ключ Keenable"
        slot = self._pick_key("keenable")
        if slot:
            try:
                r = await self.client.post(f"{self.providers['keenable']['search_base']}/search", headers={"Authorization": f"Bearer {slot.key}", "User-Agent": USER_AGENT}, json={"query": q, "limit": limit})
                if r.status_code == 200:
                    return {"provider": "keenable", "query": q, "results": r.json()}
                note = f"Keenable ответил HTTP {r.status_code}, искал через DuckDuckGo Instant Answers"
            except (httpx.HTTPError, ValueError) as exc:
                note = f"Keenable недоступен ({exc}), искал через DuckDuckGo Instant Answers"
        r = await self.client.get("https://api.duckduckgo.com/", params={"q": q, "format": "json", "no_html": "1", "skip_disambig": "1"})
        data = r.json() if r.status_code == 200 else {}
        items = []
        if data.get("AbstractText"):
            items.append({"title": data.get("Heading", q), "url": data.get("AbstractURL", ""), "snippet": data.get("AbstractText", "")})
        for rt in (data.get("RelatedTopics") or [])[:limit]:
            if isinstance(rt, dict) and rt.get("Text"):
                items.append({"title": rt.get("Text", "")[:80], "url": rt.get("FirstURL", ""), "snippet": rt.get("Text", "")})
        return {"provider": "duckduckgo-instant-answers", "query": q, "results": items[:limit], "note": note}

    async def web_fetch(self, url: str) -> dict[str, Any]:
        """URL to Markdown through Jina Reader: the address goes to r.jina.ai, which downloads the page itself."""
        u = (url or "").strip()
        ok_u, err_u = validate_external_url(u)
        if not ok_u:
            raise ValueError(err_u)
        r = await self.client.get(f"https://r.jina.ai/{u}", headers={"Accept": "text/markdown", "User-Agent": USER_AGENT}, timeout=20.0)
        return {"url": u, "via": "r.jina.ai", "status": r.status_code, "markdown": r.text[:25000]}

    async def close(self) -> None:
        self.tunnels.stop()
        await self.client.aclose()

