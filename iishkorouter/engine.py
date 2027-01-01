"""iishkoRouter v2.0 — Core Gateway Engine.

Clean-room high-performance Python async AI gateway featuring:
  - 204+ preloaded live-audited free LLM providers from iishkorouter/presets.json
  - 7 Combo Strategies: fallback, round-robin, smart-routing, abuz-rank, cascade, fusion, swarm
  - SQLite WAL persistence + Tenant-Isolated Exact-Hash Response Cache (cache_tool_call_responses=False)
  - Reversible Context Compaction + Cache-Aware Token Forge
  - Multi-Key Pools + 5h/24h/RPM Quota Gauges + Circuit Breakers (CLOSED/OPEN/HALF_OPEN)
  - Live SSE Telemetry Event Bus for Mission Control dashboard
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import os
import re
import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, AsyncIterator

import httpx

from features import ControlPlaneStore, LOCAL_UNCENSORED_RECIPES, UNCENSORED_HOSTED, build_starter_pack
from token_compactor import ContextRecallStore, compact_anthropic_payload, compact_openai_messages, estimate_tokens
from translator import anthropic_to_openai_request, openai_sse_to_anthropic_sse, openai_to_anthropic_response

ROUTER_DIR = Path(__file__).resolve().parent
PRESETS_PATH = ROUTER_DIR / "presets.json"
USER_PROVIDERS_PATH = ROUTER_DIR / "providers.json"
DB_PATH = ROUTER_DIR / "iishko_state.db"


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
    def __init__(self, db_path: Path = DB_PATH) -> None:
        self.db_path = db_path
        self.recall_store = ContextRecallStore(db_path)
        self.cp = ControlPlaneStore(db_path)
        self.presets = json.loads(PRESETS_PATH.read_text(encoding="utf-8")) if PRESETS_PATH.exists() else {"providers": [], "combos": {}}
        self.providers: dict[str, dict[str, Any]] = {}
        self.combos: dict[str, dict[str, Any]] = {}
        self.aliases: dict[str, str] = {}
        self.key_pools: dict[str, list[KeySlot]] = {}
        self.breakers: dict[str, BreakerState] = {}
        self.rr_cursor: dict[str, int] = {}
        self.req_timestamps: dict[str, list[float]] = {}
        self.sse_subscribers: list[asyncio.Queue[dict[str, Any]]] = []
        self.client = httpx.AsyncClient(timeout=httpx.Timeout(90.0, connect=12.0), follow_redirects=True)
        self._init_db()
        self.reload()

    def _init_db(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("PRAGMA journal_mode=WAL")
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
                    self.combos[cname] = ccfg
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
                self.key_pools[pid] = [KeySlot(k) for k in ccfg["api_keys"] if k]

        with sqlite3.connect(self.db_path) as conn:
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
                        keys = [k.strip() for k in json.loads(keys_json) if isinstance(k, str) and k.strip()]
                        if keys:
                            self.key_pools[pid] = [KeySlot(k) for k in keys]
                        else:
                            self.key_pools.pop(pid, None)
                    except Exception:
                        pass

            base_combos = dict(self.presets.get("combos", {}))
            if "auto/abuz" not in base_combos:
                top_abuz = sorted(
                    [p for p in self.providers.values() if p.get("api_base")],
                    key=lambda x: (-(x.get("abuz_score") or 0), -(x.get("api_models_count") or 0)),
                )[:8]
                base_combos["auto/abuz"] = {
                    "strategy": "abuz-rank",
                    "description": "Auto-picks the highest live Abuz Score (0-100) × speed healthy free provider.",
                    "token_saver": True,
                    "terse": False,
                    "cache": True,
                    "members": [{"provider": p["id"], "model": p.get("default_model", "auto")} for p in top_abuz],
                }
            if "auto/uncensored" not in base_combos:
                base_combos["auto/uncensored"] = {
                    "strategy": "fallback",
                    "description": "Zero-refusal / abliterated / raw open-weights failover chain (Dolphin Venice :free, Pollinations, Venice, Chutes, Nous Hermes, Mancer, HF).",
                    "token_saver": True,
                    "terse": False,
                    "cache": True,
                    "members": [
                        {"provider": "openrouter", "model": "cognitivecomputations/dolphin-mistral-24b-venice-edition:free"},
                        {"provider": "venice-ai", "model": "venice-uncensored"},
                        {"provider": "chutes-ai", "model": "NousResearch/Hermes-3-Llama-3.1-70B"},
                        {"provider": "nous-research", "model": "Hermes-3-Llama-3.1-70B"},
                        {"provider": "mancer-tech", "model": "mytholite"},
                        {"provider": "pollinations", "model": "evil"},
                        {"provider": "pollinations", "model": "mistral"},
                    ],
                }
            for cname, cjson in conn.execute("SELECT name, config_json FROM custom_combos"):
                try:
                    base_combos[cname] = json.loads(cjson)
                except Exception:
                    pass
            base_combos.update(self.combos)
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
        with sqlite3.connect(self.db_path) as conn:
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
        with sqlite3.connect(self.db_path) as conn:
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
            with sqlite3.connect(self.db_path) as conn:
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
            with sqlite3.connect(self.db_path) as conn:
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
        api_keys: list[str],
        enabled: bool = True,
        custom_base: str = "",
        custom_model: str = "",
    ) -> dict[str, Any]:
        if provider_id not in self.providers:
            raise KeyError(f"Unknown provider: {provider_id}")
        cleaned = [k.strip() for k in api_keys if k and k.strip()]
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """INSERT INTO provider_keys (provider_id, api_keys_json, enabled, custom_base, custom_model, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?)
                   ON CONFLICT(provider_id) DO UPDATE SET
                     api_keys_json=excluded.api_keys_json,
                     enabled=excluded.enabled,
                     custom_base=excluded.custom_base,
                     custom_model=excluded.custom_model,
                     updated_at=excluded.updated_at""",
                (provider_id, json.dumps(cleaned), int(enabled), custom_base.strip(), custom_model.strip(), time.time()),
            )
            conn.commit()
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
        if strategy not in ("fallback", "round-robin", "smart-routing", "abuz-rank", "cascade", "fusion", "swarm"):
            raise ValueError(f"Unsupported strategy: {strategy}")
        clean = {
            "strategy": strategy,
            "description": str(config.get("description", "")),
            "token_saver": bool(config.get("token_saver", True)),
            "terse": bool(config.get("terse", False)),
            "cache": bool(config.get("cache", True)),
            "members": config.get("members") or [],
        }
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """INSERT INTO custom_combos (name, config_json, updated_at)
                   VALUES (?, ?, ?)
                   ON CONFLICT(name) DO UPDATE SET config_json=excluded.config_json, updated_at=excluded.updated_at""",
                (name, json.dumps(clean, ensure_ascii=False), time.time()),
            )
            conn.commit()
        self.combos[name] = clean
        return clean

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

    def _record_success(self, pid: str, slot: KeySlot | None) -> None:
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

    def _record_failure(self, pid: str, slot: KeySlot | None, status: int, err: str) -> None:
        now = time.time()
        if slot:
            slot.failures += 1
            if status == 429:
                slot.cooldown_until = now + 60
            elif status in (401, 402, 403):
                slot.cooldown_until = now + 300
        br = self.breakers.setdefault(pid, BreakerState())
        br.failures += 1
        br.last_error = f"HTTP {status}: {err[:160]}"
        pool = self.key_pools.get(pid) or []
        all_cool = bool(pool) and all(s.cooldown_until > now for s in pool)
        if all_cool or br.failures >= 3 or (status in (401, 402) and len(pool) <= 1):
            br.state = "OPEN"
            br.open_until = now + (120 if status in (401, 402) else 45)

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
            with sqlite3.connect(self.db_path) as conn:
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

    def provider_view(self, pid: str) -> dict[str, Any]:
        p = self.providers[pid]
        br = self.breakers.get(pid) or BreakerState()
        keys = self.key_pools.get(pid) or []
        now = time.time()
        hist = self.req_timestamps.get(pid, [])
        rpm_now = sum(1 for t in hist if now - t < 60)
        win_5h = sum(1 for t in hist if now - t < 18000)
        win_24h = sum(1 for t in hist if now - t < 86400)
        return {
            **p,
            "configured": bool(keys) or bool(p.get("keyless")),
            "key_count": len(keys),
            "ready": self.is_provider_ready(pid),
            "breaker": br.state,
            "breaker_error": br.last_error,
            "breaker_cooldown_sec": max(0, int(br.open_until - now)) if br.state == "OPEN" else 0,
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
                    " ".join(v.get("models") or []), " ".join(v.get("model_families") or []),
                ]).lower()
                if ql not in hay:
                    continue
            out.append(v)
        out.sort(key=lambda x: (0 if x["ready"] else 1, -(x.get("abuz_score") or 0), 0 if x["keyless"] else 1, x["name"].lower()))
        return out

    def get_telemetry(self, limit: int = 50) -> dict[str, Any]:
        with sqlite3.connect(self.db_path) as conn:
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
        # Top S-tier podium
        podium = sorted(
            [self.provider_view(pid) for pid in self.providers],
            key=lambda x: (-(x.get("abuz_score") or 0), -(x.get("api_models_count") or 0), x.get("latency_ms") or 99999),
        )[:12]
        return {
            "summary": {
                **agg,
                "cache_entries": cache_rows,
                "total_providers": len(self.providers),
                "ready_providers": ready_count,
                "combos_count": len(self.combos),
                "open_breakers": open_breakers,
            },
            "podium": podium,
            "recent": rows,
        }

    def _resolve_targets(self, model_req: str, messages: list[dict[str, Any]], has_tools: bool) -> tuple[str, str, bool, bool, bool, list[dict[str, Any]], str]:
        req_clean = model_req.strip()
        # 1. Persistent user-configured model alias
        aliased = self.aliases.get(req_clean.lower())
        if aliased and aliased.lower() != req_clean.lower():
            return self._resolve_targets(aliased, messages, has_tools)

        # 2. Named combo
        if req_clean in self.combos:
            c = self.combos[req_clean]
            strategy = c.get("strategy", "fallback")
            members = list(c.get("members") or [])
            decision = f"combo={req_clean} strategy={strategy}"

            if strategy == "smart-routing":
                last_txt = " ".join(str(m.get("content", "")) for m in messages[-2:])
                is_code_or_tools = has_tools or bool(re.search(r"```|\b(def |class |function |import |SELECT |bug|refactor|patch)\b", last_txt, re.I))
                is_reasoning = len(last_txt) > 900 or bool(re.search(r"\b(analyz|architect|prove|compare|plan|research|step by step|почему|разбери|сравни)\b", last_txt, re.I))
                desired = "tools" if is_code_or_tools else ("reasoning" if is_reasoning else "fast")
                members.sort(key=lambda m: (0 if m.get("role") == desired else (1 if m.get("role") != "keyless" else 2)))
                decision = f"smart-routing intent={desired} tools={has_tools}"
            elif strategy == "abuz-rank":
                members.sort(
                    key=lambda m: (
                        -((self.providers.get(m["provider"]) or {}).get("abuz_score") or 50),
                        (self.providers.get(m["provider"]) or {}).get("latency_ms") or 2000,
                    )
                )
                decision = "abuz-rank score x speed"
            elif strategy == "round-robin" and members:
                idx = self.rr_cursor.get(req_clean, 0) % len(members)
                self.rr_cursor[req_clean] = idx + 1
                members = members[idx:] + members[:idx]
                decision = f"round-robin offset={idx}"

            ready_members = [m for m in members if self.is_provider_ready(m["provider"])]
            seen_p = {m["provider"] for m in ready_members}
            for fallback_m in self.combos.get("auto/keyless", {}).get("members", []):
                if fallback_m["provider"] not in seen_p and self.is_provider_ready(fallback_m["provider"]):
                    ready_members.append(fallback_m)
                    seen_p.add(fallback_m["provider"])
            return req_clean, strategy, bool(c.get("token_saver", True)), bool(c.get("terse", False)), bool(c.get("cache", True)), ready_members, decision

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

        # 5. Smart client-model intent routing (e.g. Claude Code / Cursor / Codex sending claude-opus-4-6 or gpt-5)
        if any(k in ml for k in ("opus", "o3", "o1", "r1", "reason")):
            return self._resolve_targets("auto/abuz" if "auto/abuz" in self.combos else "auto/free", messages, has_tools)
        if any(k in ml for k in ("claude", "sonnet", "codex", "gpt-5", "gpt-4", "qwen3-coder", "deepseek-v3")):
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
            headers = {"Content-Type": "application/json", "User-Agent": "iishkoRouter/2.0"}
            if slot and slot.key:
                headers["Authorization"] = f"Bearer {slot.key}"
            elif not p.get("keyless"):
                return 401, None, "No API key configured", 0

            body = {**oai_payload, "model": model, "stream": False}
            t0 = time.perf_counter()
            try:
                r = await self.client.post(url, headers=headers, json=body)
                lat = int((time.perf_counter() - t0) * 1000)
                if r.status_code == 200:
                    data = r.json()
                    if isinstance(data, dict) and data.get("error") and not data.get("choices"):
                        err = str(data.get("error"))[:240]
                        self._record_failure(pid, slot, 502, err)
                        last_st, last_err, last_lat = 502, err, lat
                        continue
                    self._record_success(pid, slot)
                    return 200, data, "", lat
                err = r.text[:240]
                self._record_failure(pid, slot, r.status_code, err)
                last_st, last_err, last_lat = r.status_code, err, lat
                # Rotate to next key in pool on auth/rate-limit errors
                if r.status_code in (401, 403, 429) and pool_len > 1:
                    continue
                return r.status_code, None, err, lat
            except Exception as exc:
                lat = int((time.perf_counter() - t0) * 1000)
                self._record_failure(pid, slot, 502, str(exc))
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
            headers = {"Content-Type": "application/json", "User-Agent": "iishkoRouter/2.0"}
            if slot and slot.key:
                headers["Authorization"] = f"Bearer {slot.key}"
            elif not p.get("keyless"):
                return 401, None, "No API key configured"

            body = {**oai_payload, "model": model, "stream": True}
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
            headers = {"Content-Type": "application/json", "anthropic-version": "2023-06-01", "User-Agent": "iishkoRouter/2.0"}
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

    async def _run_swarm(self, targets: list[dict[str, Any]], oai_payload: dict[str, Any], combo: str, saved: int) -> dict[str, Any]:
        if len(targets) < 2:
            return await self.chat_completions({**oai_payload, "model": "auto/free", "stream": False})  # type: ignore[return-value]
        manager = next((m for m in targets if m.get("role") == "manager"), targets[0])
        workers = [m for m in targets if m is not manager][:3] or [manager]
        user_q = next((str(m.get("content", "")) for m in reversed(oai_payload.get("messages", [])) if m.get("role") == "user"), "")

        st, pdata, _, plat = await self._call_openai_upstream(
            manager["provider"], manager["model"],
            {"messages": [{"role": "system", "content": "Split the request into 2-3 independent subtasks as a JSON array of strings. Output ONLY JSON."}, {"role": "user", "content": user_q}], "temperature": 0.2},
        )
        subtasks: list[str] = []
        if st == 200 and pdata:
            raw = ((pdata.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
            m_arr = re.search(r"\[.*\]", raw, re.S)
            if m_arr:
                try:
                    parsed = json.loads(m_arr.group(0))
                    if isinstance(parsed, list):
                        subtasks = [str(x) for x in parsed[:3] if str(x).strip()]
                except Exception:
                    pass
        if not subtasks:
            subtasks = [f"Solve core technical aspect: {user_q}", f"Check edge cases and verification for: {user_q}"]

        w_res = await asyncio.gather(
            *(self._call_openai_upstream(workers[i % len(workers)]["provider"], workers[i % len(workers)]["model"], {"messages": [{"role": "user", "content": sub}], "temperature": 0.3}) for i, sub in enumerate(subtasks))
        )
        notes = [f"## Subtask {i+1}: {sub}\n{((d.get('choices') or [{}])[0].get('message') or {}).get('content', '')}" for i, (sub, (wst, d, _, _)) in enumerate(zip(subtasks, w_res)) if wst == 200 and d]
        sst, sdata, _, slat = await self._call_openai_upstream(
            manager["provider"], manager["model"],
            {"messages": [{"role": "system", "content": "Synthesize the worker findings into one cohesive, accurate final answer."}, {"role": "user", "content": f"Request:\n{user_q}\n\nNotes:\n" + "\n\n".join(notes)}], "temperature": 0.2},
        )
        if sst == 200 and sdata:
            self._log_telemetry(combo=combo, strategy="swarm", provider_id=manager["provider"], model=manager["model"], protocol="openai", status_code=200, ok=True, latency_ms=plat + slat, saved_tokens=saved, decision=f"swarm subtasks={len(subtasks)} ok={len(notes)}")
            sdata["_iishko"] = {"provider": manager["provider"], "model": manager["model"], "strategy": "swarm", "subtasks": len(subtasks), "saved_tokens": saved}
            return sdata
        raise RuntimeError("Swarm synthesis failed")

    async def chat_completions(self, payload: dict[str, Any], tenant_id: str = "default") -> dict[str, Any] | tuple[AsyncIterator[bytes], dict[str, str]]:
        req_model = str(payload.get("model") or "auto/abuz")
        stream = bool(payload.get("stream", False))
        raw_messages = list(payload.get("messages") or [])
        has_tools = bool(payload.get("tools"))

        combo, strategy, token_saver, terse, use_cache, targets, decision = self._resolve_targets(req_model, raw_messages, has_tools)
        if not targets:
            raise RuntimeError("No ready providers available. Add a free API key in iishkoRouter dashboard or reset circuit breakers.")

        settings = self.cp.get_settings()
        eff_token_saver = bool(token_saver and settings.get("token_saver", True))
        eff_terse = bool(terse or settings.get("terse_mode", False))
        eff_yagni = bool(settings.get("yagni_mode", False))
        eff_cache = bool(use_cache and settings.get("cache_enabled", True))
        max_out_cap = int(settings.get("max_output_tokens") or 0)

        compacted_msgs, saved_tokens = compact_openai_messages(
            raw_messages,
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

        if not stream and strategy == "fusion":
            return await self._run_fusion(targets, oai_req, combo, saved_tokens)
        if not stream and strategy == "swarm":
            return await self._run_swarm(targets, oai_req, combo, saved_tokens)

        errors: list[str] = []
        last_user_preview = next((str(m.get("content", "")) for m in reversed(raw_messages) if m.get("role") == "user"), "")
        for idx, target in enumerate(targets):
            pid, mid = target["provider"], target["model"]
            if stream:
                st, line_iter, err = await self._stream_openai_upstream(pid, mid, oai_req)
                if st == 200 and line_iter is not None:
                    self._log_telemetry(combo=combo, strategy=strategy, provider_id=pid, model=mid, protocol="openai-sse", status_code=200, ok=True, latency_ms=0, saved_tokens=saved_tokens, decision=f"{decision} try={idx+1}")

                    async def _byte_stream() -> AsyncIterator[bytes]:
                        async for ln in line_iter:
                            yield (ln + "\n").encode("utf-8")

                    return _byte_stream(), {"X-Iishko-Provider": pid, "X-Iishko-Model": mid, "X-Iishko-Strategy": strategy, "X-Iishko-Saved-Tokens": str(saved_tokens), "X-Iishko-Cache": "MISS"}
                errors.append(f"{pid}/{mid}: HTTP {st}")
                self._log_telemetry(combo=combo, strategy=strategy, provider_id=pid, model=mid, protocol="openai-sse", status_code=st, ok=False, latency_ms=0, saved_tokens=saved_tokens, decision=f"failover: {err[:120]}")
            else:
                st, data, err, lat = await self._call_openai_upstream(pid, mid, oai_req)
                if st == 200 and data:
                    txt = ((data.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
                    if strategy == "cascade" and idx < len(targets) - 1 and (not txt.strip() or (len(txt) < 120 and re.search(r"\b(cannot|sorry|unable|i don't know)\b", txt, re.I))):
                        errors.append(f"{pid}/{mid}: cascade escalated")
                        continue
                    usage = data.get("usage") or {}
                    self._log_telemetry(
                        combo=combo, strategy=strategy, provider_id=pid, model=mid, protocol="openai", status_code=200, ok=True,
                        latency_ms=lat, prompt_tokens=int(usage.get("prompt_tokens") or estimate_tokens(json.dumps(compacted_msgs))),
                        completion_tokens=int(usage.get("completion_tokens") or estimate_tokens(txt)), saved_tokens=saved_tokens, decision=f"{decision} try={idx+1}",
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
        st, data, err, lat = await self._call_openai_upstream(pid, mid, {"messages": [{"role": "user", "content": "Reply with OK"}], "max_tokens": 12})
        reply = (((data.get("choices") or [{}])[0].get("message") or {}).get("content") or "")[:120] if (st == 200 and data) else ""
        return {"provider": pid, "model": mid, "ok": st == 200, "status": st, "latency_ms": lat, "reply": reply, "error": err[:200]}

    async def close(self) -> None:
        await self.client.aclose()
