"""AlStack Router — Core Routing Engine, Multi-Key Pool, Circuit Breaker, SQLite Telemetry & 6 Combo Strategies.

Loads all 204+ live-audited free LLM providers from router/presets.json, merges keys from
environment variables, router/providers.json, and local SQLite vault (router/alstack_state.db),
and routes OpenAI/Anthropic traffic with zero-downtime failover.
"""
from __future__ import annotations

import asyncio
import json
import os
import re
import sqlite3
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, AsyncIterator

import httpx

from token_compactor import compact_anthropic_payload, compact_openai_messages, estimate_tokens
from translator import anthropic_to_openai_request, openai_sse_to_anthropic_sse, openai_to_anthropic_response

ROUTER_DIR = Path(__file__).resolve().parent
PRESETS_PATH = ROUTER_DIR / "presets.json"
USER_PROVIDERS_PATH = ROUTER_DIR / "providers.json"
DB_PATH = ROUTER_DIR / "alstack_state.db"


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


class RouterEngine:
    def __init__(self, db_path: Path = DB_PATH) -> None:
        self.db_path = db_path
        self.presets = json.loads(PRESETS_PATH.read_text(encoding="utf-8")) if PRESETS_PATH.exists() else {"providers": [], "combos": {}}
        self.providers: dict[str, dict[str, Any]] = {}
        self.combos: dict[str, dict[str, Any]] = {}
        self.key_pools: dict[str, list[KeySlot]] = {}
        self.breakers: dict[str, BreakerState] = {}
        self.rr_cursor: dict[str, int] = {}
        self.rpm_window: dict[str, list[float]] = {}
        self.client = httpx.AsyncClient(timeout=httpx.Timeout(90.0, connect=12.0), follow_redirects=True)
        self._init_db()
        self.reload()

    def _init_db(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.db_path) as conn:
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
                    decision TEXT
                )"""
            )
            conn.commit()

    def reload(self) -> None:
        self.providers.clear()
        self.key_pools.clear()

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

        # Optional user providers.json exported from Web Explorer / scripts/find.py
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

        # Load SQLite saved keys & custom combos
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
            for cname, cjson in conn.execute("SELECT name, config_json FROM custom_combos"):
                try:
                    base_combos[cname] = json.loads(cjson)
                except Exception:
                    pass
            base_combos.update(self.combos)
            self.combos = base_combos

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
        if strategy not in ("fallback", "round-robin", "smart-routing", "cascade", "fusion", "swarm"):
            raise ValueError(f"Unsupported strategy: {strategy}")
        clean = {
            "strategy": strategy,
            "description": str(config.get("description", "")),
            "token_saver": bool(config.get("token_saver", True)),
            "terse": bool(config.get("terse", False)),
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
        if not avail:
            # Pick the one closest to waking up
            avail = sorted(pool, key=lambda s: s.cooldown_until)
        avail.sort(key=lambda s: (s.uses, s.failures))
        return avail[0]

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
        win = [t for t in self.rpm_window.get(pid, []) if now - t < 60]
        win.append(now)
        self.rpm_window[pid] = win

    def _record_failure(self, pid: str, slot: KeySlot | None, status: int, err: str) -> None:
        now = time.time()
        if slot:
            slot.failures += 1
            if status == 429:
                slot.cooldown_until = now + 60
            elif status in (401, 402, 403):
                slot.cooldown_until = now + 300
            else:
                slot.cooldown_until = now + 30
        br = self.breakers.setdefault(pid, BreakerState())
        br.failures += 1
        br.last_error = f"HTTP {status}: {err[:160]}"
        # Open breaker if all keys are cooled down or >= 2 consecutive failures
        pool = self.key_pools.get(pid) or []
        all_cool = bool(pool) and all(s.cooldown_until > now for s in pool)
        if all_cool or br.failures >= 2 or status in (401, 402):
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
        decision: str = "",
    ) -> None:
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    """INSERT INTO telemetry
                       (ts, combo, strategy, provider_id, model, protocol, status_code, ok, latency_ms,
                        prompt_tokens, completion_tokens, saved_tokens, decision)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        time.time(),
                        combo,
                        strategy,
                        provider_id,
                        model,
                        protocol,
                        status_code,
                        int(ok),
                        latency_ms,
                        prompt_tokens,
                        completion_tokens,
                        saved_tokens,
                        decision[:240],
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
        rpm_now = len([t for t in self.rpm_window.get(pid, []) if now - t < 60])
        return {
            **p,
            "configured": bool(keys) or bool(p.get("keyless")),
            "key_count": len(keys),
            "ready": self.is_provider_ready(pid),
            "breaker": br.state,
            "breaker_error": br.last_error,
            "breaker_cooldown_sec": max(0, int(br.open_until - now)) if br.state == "OPEN" else 0,
            "rpm_current": rpm_now,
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
                    v["id"],
                    v["name"],
                    v.get("free_offer", ""),
                    v.get("quota_summary", ""),
                    " ".join(v.get("models") or []),
                    " ".join(v.get("model_families") or []),
                ]).lower()
                if ql not in hay:
                    continue
            out.append(v)
        out.sort(key=lambda x: (0 if x["ready"] else 1, 0 if x["keyless"] else 1, 0 if x["flagship"] else 1, x["name"].lower()))
        return out

    def get_telemetry(self, limit: int = 50) -> dict[str, Any]:
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = [dict(r) for r in conn.execute("SELECT * FROM telemetry ORDER BY id DESC LIMIT ?", (limit,))]
            agg = dict(
                conn.execute(
                    """SELECT COUNT(*) as total_calls,
                              SUM(ok) as ok_calls,
                              COALESCE(SUM(prompt_tokens), 0) as prompt_tokens,
                              COALESCE(SUM(completion_tokens), 0) as completion_tokens,
                              COALESCE(SUM(saved_tokens), 0) as saved_tokens,
                              COALESCE(AVG(CASE WHEN ok=1 THEN latency_ms END), 0) as avg_latency_ms
                       FROM telemetry"""
                ).fetchone()
            )
        ready_count = sum(1 for pid in self.providers if self.is_provider_ready(pid))
        open_breakers = [
            {"provider": pid, "error": b.last_error, "cooldown_sec": max(0, int(b.open_until - time.time()))}
            for pid, b in self.breakers.items()
            if b.state == "OPEN" and b.open_until > time.time()
        ]
        return {
            "summary": {
                **agg,
                "total_providers": len(self.providers),
                "ready_providers": ready_count,
                "combos_count": len(self.combos),
                "open_breakers": open_breakers,
            },
            "recent": rows,
        }

    def _resolve_targets(self, model_req: str, messages: list[dict[str, Any]], has_tools: bool) -> tuple[str, str, bool, bool, list[dict[str, Any]], str]:
        """Resolve requested model into (combo_name, strategy, token_saver, terse, targets, decision_note)."""
        if model_req in self.combos:
            c = self.combos[model_req]
            strategy = c.get("strategy", "fallback")
            members = list(c.get("members") or [])
            decision = f"combo={model_req} strategy={strategy}"

            # Task-aware Smart Routing reorders members by detected prompt intent
            if strategy == "smart-routing":
                last_txt = " ".join(str(m.get("content", "")) for m in messages[-2:])
                is_code_or_tools = has_tools or bool(re.search(r"```|\b(def |class |function |import |SELECT |bug|refactor|patch)\b", last_txt, re.I))
                is_reasoning = len(last_txt) > 900 or bool(re.search(r"\b(analyz|architect|prove|compare|plan|research|step by step|почему|разбери|сравни)\b", last_txt, re.I))
                desired = "tools" if is_code_or_tools else ("reasoning" if is_reasoning else "fast")
                members.sort(key=lambda m: (0 if m.get("role") == desired else (1 if m.get("role") != "keyless" else 2)))
                decision = f"smart-routing intent={desired} tools={has_tools} len={len(last_txt)}"
            elif strategy == "round-robin" and members:
                idx = self.rr_cursor.get(model_req, 0) % len(members)
                self.rr_cursor[model_req] = idx + 1
                members = members[idx:] + members[:idx]
                decision = f"round-robin offset={idx}"

            ready_members = [m for m in members if self.is_provider_ready(m["provider"])]
            # Always append healthy keyless pool at the tail as an emergency $0 safety net
            seen_p = {m["provider"] for m in ready_members}
            for fallback_m in self.combos.get("auto/keyless", {}).get("members", []):
                if fallback_m["provider"] not in seen_p and self.is_provider_ready(fallback_m["provider"]):
                    ready_members.append(fallback_m)
                    seen_p.add(fallback_m["provider"])
            return model_req, strategy, bool(c.get("token_saver", True)), bool(c.get("terse", False)), ready_members, decision

        # Direct provider/model syntax: e.g. groq/llama-3.3-70b-versatile
        if "/" in model_req:
            pid, mid = model_req.split("/", 1)
            if pid in self.providers:
                return model_req, "direct", True, False, [{"provider": pid, "model": mid}], f"direct={pid}/{mid}"

        # Match any ready provider that advertises this model or family, else auto/free
        ml = model_req.lower()
        matched: list[dict[str, Any]] = []
        for pid, p in self.providers.items():
            if not self.is_provider_ready(pid):
                continue
            if any(ml in m.lower() for m in (p.get("models") or [])) or any(ml in f for f in (p.get("model_families") or [])):
                chosen_m = next((m for m in (p.get("models") or []) if ml in m.lower()), model_req)
                matched.append({"provider": pid, "model": chosen_m})
        if matched:
            return model_req, "fallback", True, False, matched[:8], f"model-match={model_req} ({len(matched)} ready)"

        return self._resolve_targets("auto/free", messages, has_tools)

    async def _call_openai_upstream(
        self,
        pid: str,
        model: str,
        oai_payload: dict[str, Any],
    ) -> tuple[int, dict[str, Any] | None, str, int]:
        p = self.providers[pid]
        base = (p.get("api_base") or "").rstrip("/")
        if not base:
            return 400, None, "Provider has no OpenAI api_base", 0
        url = base if base.endswith("/chat/completions") else f"{base}/chat/completions"

        slot = self._pick_key(pid)
        headers = {"Content-Type": "application/json", "User-Agent": "AlStack-Router/1.0"}
        if slot and slot.key:
            headers["Authorization"] = f"Bearer {slot.key}"
        elif not p.get("keyless"):
            return 401, None, "No API key configured", 0

        body = dict(oai_payload)
        body["model"] = model
        body["stream"] = False

        t0 = time.perf_counter()
        try:
            r = await self.client.post(url, headers=headers, json=body)
            lat = int((time.perf_counter() - t0) * 1000)
            if r.status_code == 200:
                data = r.json()
                self._record_success(pid, slot)
                return 200, data, "", lat
            err = r.text[:240]
            self._record_failure(pid, slot, r.status_code, err)
            return r.status_code, None, err, lat
        except Exception as exc:
            lat = int((time.perf_counter() - t0) * 1000)
            self._record_failure(pid, slot, 502, str(exc))
            return 502, None, str(exc), lat

    async def _stream_openai_upstream(
        self,
        pid: str,
        model: str,
        oai_payload: dict[str, Any],
    ) -> tuple[int, AsyncIterator[str] | None, str]:
        p = self.providers[pid]
        base = (p.get("api_base") or "").rstrip("/")
        if not base:
            return 400, None, "Provider has no OpenAI api_base"
        url = base if base.endswith("/chat/completions") else f"{base}/chat/completions"

        slot = self._pick_key(pid)
        headers = {"Content-Type": "application/json", "User-Agent": "AlStack-Router/1.0"}
        if slot and slot.key:
            headers["Authorization"] = f"Bearer {slot.key}"
        elif not p.get("keyless"):
            return 401, None, "No API key configured"

        body = dict(oai_payload)
        body["model"] = model
        body["stream"] = True

        req = self.client.build_request("POST", url, headers=headers, json=body)
        try:
            resp = await self.client.send(req, stream=True)
            if resp.status_code != 200:
                err_txt = (await resp.aread()).decode("utf-8", errors="ignore")[:240]
                await resp.aclose()
                self._record_failure(pid, slot, resp.status_code, err_txt)
                return resp.status_code, None, err_txt

            async def _gen() -> AsyncIterator[str]:
                try:
                    async for line in resp.aiter_lines():
                        yield line
                    self._record_success(pid, slot)
                finally:
                    await resp.aclose()

            return 200, _gen(), ""
        except Exception as exc:
            self._record_failure(pid, slot, 502, str(exc))
            return 502, None, str(exc)

    async def _run_fusion(self, targets: list[dict[str, Any]], oai_payload: dict[str, Any], combo: str, saved: int) -> dict[str, Any]:
        panel = targets[:3]
        tasks = [self._call_openai_upstream(m["provider"], m["model"], oai_payload) for m in panel]
        results = await asyncio.gather(*tasks)
        good: list[tuple[str, str, dict[str, Any], int]] = []
        for m, (st, data, _err, lat) in zip(panel, results):
            if st == 200 and data:
                txt = ((data.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
                if txt.strip():
                    good.append((m["provider"], m["model"], data, lat))
        if not good:
            raise RuntimeError("Fusion panel failed across all healthy providers")
        if len(good) == 1:
            pid, mid, data, lat = good[0]
            self._log_telemetry(combo=combo, strategy="fusion", provider_id=pid, model=mid, protocol="openai", status_code=200, ok=True, latency_ms=lat, saved_tokens=saved, decision="fusion single survivor")
            data["_alstack"] = {"provider": pid, "model": mid, "strategy": "fusion", "panel_ok": 1, "saved_tokens": saved}
            return data

        # Judge synthesis using first healthy panelist
        judge_pid, judge_mid, _, _ = good[0]
        user_q = next((str(m.get("content", "")) for m in reversed(oai_payload.get("messages", [])) if m.get("role") == "user"), "")
        candidates_md = "\n\n".join(
            f"### Candidate {i+1} ({pid}/{mid}):\n{((d.get('choices') or [{}])[0].get('message') or {}).get('content', '')}"
            for i, (pid, mid, d, _) in enumerate(good)
        )
        judge_payload = {
            "messages": [
                {"role": "system", "content": "You are an expert technical judge. Synthesize the strongest, most accurate final answer from the candidate responses below. Output ONLY the final answer."},
                {"role": "user", "content": f"Original request:\n{user_q}\n\n{candidates_md}"},
            ],
            "temperature": 0.2,
        }
        st, jdata, _err, jlat = await self._call_openai_upstream(judge_pid, judge_mid, judge_payload)
        if st == 200 and jdata:
            self._log_telemetry(combo=combo, strategy="fusion", provider_id=judge_pid, model=judge_mid, protocol="openai", status_code=200, ok=True, latency_ms=jlat, saved_tokens=saved, decision=f"fusion panel={len(good)} judge={judge_pid}")
            jdata["_alstack"] = {"provider": judge_pid, "model": judge_mid, "strategy": "fusion", "panel_ok": len(good), "saved_tokens": saved}
            return jdata
        return good[0][2]

    async def _run_swarm(self, targets: list[dict[str, Any]], oai_payload: dict[str, Any], combo: str, saved: int) -> dict[str, Any]:
        if len(targets) < 2:
            # Degrade cleanly to fallback
            return await self.chat_completions({**oai_payload, "model": "auto/free", "stream": False})

        manager = next((m for m in targets if m.get("role") == "manager"), targets[0])
        workers = [m for m in targets if m is not manager][:3] or [manager]
        user_q = next((str(m.get("content", "")) for m in reversed(oai_payload.get("messages", [])) if m.get("role") == "user"), "")

        # Step 1: Manager splits into 2-3 focused subtasks
        plan_payload = {
            "messages": [
                {"role": "system", "content": "Split the user's request into 2 to 3 crisp independent subtasks as a JSON array of strings. Output ONLY valid JSON array."},
                {"role": "user", "content": user_q},
            ],
            "temperature": 0.2,
        }
        st, pdata, _, plat = await self._call_openai_upstream(manager["provider"], manager["model"], plan_payload)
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
            subtasks = [f"Solve core technical aspect of: {user_q}", f"List edge cases, pitfalls, and verification steps for: {user_q}"]

        # Step 2: Parallel worker execution
        worker_tasks = []
        for idx, sub in enumerate(subtasks):
            w = workers[idx % len(workers)]
            worker_tasks.append(
                self._call_openai_upstream(
                    w["provider"],
                    w["model"],
                    {"messages": [{"role": "user", "content": sub}], "temperature": 0.3},
                )
            )
        w_results = await asyncio.gather(*worker_tasks)
        notes = []
        for idx, (sub, (wst, wdata, _, _)) in enumerate(zip(subtasks, w_results)):
            if wst == 200 and wdata:
                wtxt = ((wdata.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
                notes.append(f"## Subtask {idx+1}: {sub}\n{wtxt}")

        # Step 3: Manager synthesizes final answer
        synth_payload = {
            "messages": [
                {"role": "system", "content": "Synthesize the worker notes into one cohesive, accurate, well-structured final response to the user's original request."},
                {"role": "user", "content": f"Original request:\n{user_q}\n\nWorker outputs:\n" + "\n\n".join(notes)},
            ],
            "temperature": 0.2,
        }
        sst, sdata, _, slat = await self._call_openai_upstream(manager["provider"], manager["model"], synth_payload)
        if sst == 200 and sdata:
            self._log_telemetry(
                combo=combo,
                strategy="swarm",
                provider_id=manager["provider"],
                model=manager["model"],
                protocol="openai",
                status_code=200,
                ok=True,
                latency_ms=plat + slat,
                saved_tokens=saved,
                decision=f"swarm subtasks={len(subtasks)} workers_ok={len(notes)}",
            )
            sdata["_alstack"] = {
                "provider": manager["provider"],
                "model": manager["model"],
                "strategy": "swarm",
                "subtasks": len(subtasks),
                "workers_ok": len(notes),
                "saved_tokens": saved,
            }
            return sdata
        raise RuntimeError("Swarm synthesis failed")

    async def chat_completions(self, payload: dict[str, Any]) -> dict[str, Any] | tuple[AsyncIterator[bytes], dict[str, str]]:
        req_model = str(payload.get("model") or "auto/free")
        stream = bool(payload.get("stream", False))
        raw_messages = list(payload.get("messages") or [])
        has_tools = bool(payload.get("tools"))

        combo, strategy, token_saver, terse, targets, decision = self._resolve_targets(req_model, raw_messages, has_tools)
        if not targets:
            raise RuntimeError("No ready providers available. Add an API key in the dashboard or reset open circuit breakers.")

        compacted_msgs, saved_tokens = compact_openai_messages(
            raw_messages,
            enable_tool_compact=token_saver,
            terse=terse,
        )
        oai_req = {**payload, "messages": compacted_msgs}

        # Non-streaming multi-agent strategies
        if not stream and strategy == "fusion":
            return await self._run_fusion(targets, oai_req, combo, saved_tokens)
        if not stream and strategy == "swarm":
            return await self._run_swarm(targets, oai_req, combo, saved_tokens)

        errors: list[str] = []
        for idx, target in enumerate(targets):
            pid, mid = target["provider"], target["model"]
            if stream:
                st, line_iter, err = await self._stream_openai_upstream(pid, mid, oai_req)
                if st == 200 and line_iter is not None:
                    self._log_telemetry(
                        combo=combo, strategy=strategy, provider_id=pid, model=mid,
                        protocol="openai-sse", status_code=200, ok=True, latency_ms=0,
                        saved_tokens=saved_tokens, decision=f"{decision} attempt={idx+1}",
                    )

                    async def _byte_stream() -> AsyncIterator[bytes]:
                        async for ln in line_iter:
                            yield (ln + "\n").encode("utf-8")

                    return _byte_stream(), {
                        "X-AlStack-Provider": pid,
                        "X-AlStack-Model": mid,
                        "X-AlStack-Strategy": strategy,
                        "X-AlStack-Saved-Tokens": str(saved_tokens),
                    }
                errors.append(f"{pid}/{mid}: HTTP {st} {err[:80]}")
                self._log_telemetry(
                    combo=combo, strategy=strategy, provider_id=pid, model=mid,
                    protocol="openai-sse", status_code=st, ok=False, latency_ms=0,
                    saved_tokens=saved_tokens, decision=f"failover: {err[:120]}",
                )
            else:
                st, data, err, lat = await self._call_openai_upstream(pid, mid, oai_req)
                if st == 200 and data:
                    # Cascade confidence gate: escalate if short refusal/apology on early cheap hop
                    txt = ((data.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
                    if (
                        strategy == "cascade"
                        and idx < len(targets) - 1
                        and (not txt.strip() or (len(txt) < 120 and re.search(r"\b(cannot|sorry|unable|i don't know)\b", txt, re.I)))
                    ):
                        errors.append(f"{pid}/{mid}: cascade escalated (low confidence)")
                        continue

                    usage = data.get("usage") or {}
                    self._log_telemetry(
                        combo=combo, strategy=strategy, provider_id=pid, model=mid,
                        protocol="openai", status_code=200, ok=True, latency_ms=lat,
                        prompt_tokens=int(usage.get("prompt_tokens") or estimate_tokens(json.dumps(compacted_msgs))),
                        completion_tokens=int(usage.get("completion_tokens") or estimate_tokens(txt)),
                        saved_tokens=saved_tokens, decision=f"{decision} attempt={idx+1}",
                    )
                    data["_alstack"] = {
                        "provider": pid,
                        "model": mid,
                        "strategy": strategy,
                        "latency_ms": lat,
                        "saved_tokens": saved_tokens,
                        "decision": decision,
                    }
                    return data
                errors.append(f"{pid}/{mid}: HTTP {st} {err[:80]}")
                self._log_telemetry(
                    combo=combo, strategy=strategy, provider_id=pid, model=mid,
                    protocol="openai", status_code=st, ok=False, latency_ms=lat,
                    saved_tokens=saved_tokens, decision=f"failover: {err[:120]}",
                )

        raise RuntimeError("All providers in chain failed: " + " | ".join(errors[:5]))

    async def anthropic_messages(self, payload: dict[str, Any]) -> dict[str, Any] | tuple[AsyncIterator[bytes], dict[str, str]]:
        """Handle POST /v1/messages (Claude Code native) via native Anthropic passthrough OR OpenAI translation."""
        req_model = str(payload.get("model") or "auto/coding")
        stream = bool(payload.get("stream", False))

        compacted_anth, saved_tokens = compact_anthropic_payload(payload, enable_tool_compact=True, terse=False)
        oai_equiv = anthropic_to_openai_request(compacted_anth, req_model)
        combo, strategy, _ts, _terse, targets, decision = self._resolve_targets(
            req_model, oai_equiv["messages"], bool(payload.get("tools"))
        )
        if not targets:
            raise RuntimeError("No ready providers available for Anthropic Messages API.")

        errors: list[str] = []
        for idx, target in enumerate(targets):
            pid, mid = target["provider"], target["model"]
            p = self.providers[pid]

            # 1) Native Anthropic upstream passthrough if provider supports anthropic_base
            if p.get("anthropic_compatible") and p.get("anthropic_base") and not stream:
                slot = self._pick_key(pid)
                if slot or p.get("keyless"):
                    abase = p["anthropic_base"].rstrip("/")
                    url = abase if abase.endswith("/v1/messages") else f"{abase}/v1/messages"
                    headers = {
                        "Content-Type": "application/json",
                        "anthropic-version": "2023-06-01",
                        "User-Agent": "AlStack-Router/1.0",
                    }
                    if slot and slot.key:
                        headers["x-api-key"] = slot.key
                        headers["Authorization"] = f"Bearer {slot.key}"
                    body = {**compacted_anth, "model": mid, "stream": False}
                    t0 = time.perf_counter()
                    try:
                        r = await self.client.post(url, headers=headers, json=body)
                        lat = int((time.perf_counter() - t0) * 1000)
                        if r.status_code == 200:
                            self._record_success(pid, slot)
                            data = r.json()
                            self._log_telemetry(
                                combo=combo, strategy=strategy, provider_id=pid, model=mid,
                                protocol="anthropic-native", status_code=200, ok=True, latency_ms=lat,
                                saved_tokens=saved_tokens, decision=f"{decision} native-anthropic attempt={idx+1}",
                            )
                            return data
                        self._record_failure(pid, slot, r.status_code, r.text[:160])
                        errors.append(f"{pid}/{mid} (anth): HTTP {r.status_code}")
                        continue
                    except Exception as exc:
                        self._record_failure(pid, slot, 502, str(exc))
                        errors.append(f"{pid}/{mid} (anth): {exc}")
                        continue

            # 2) Universal Anthropic <-> OpenAI translation path
            if p.get("api_base"):
                if stream:
                    st, line_iter, err = await self._stream_openai_upstream(pid, mid, oai_equiv)
                    if st == 200 and line_iter is not None:
                        self._log_telemetry(
                            combo=combo, strategy=strategy, provider_id=pid, model=mid,
                            protocol="anthropic-xlat-sse", status_code=200, ok=True, latency_ms=0,
                            saved_tokens=saved_tokens, decision=f"{decision} xlat-sse attempt={idx+1}",
                        )
                        return openai_sse_to_anthropic_sse(line_iter, req_model), {
                            "X-AlStack-Provider": pid,
                            "X-AlStack-Model": mid,
                            "X-AlStack-Translated": "openai->anthropic",
                        }
                    errors.append(f"{pid}/{mid}: HTTP {st} {err[:80]}")
                else:
                    st, data, err, lat = await self._call_openai_upstream(pid, mid, oai_equiv)
                    if st == 200 and data:
                        self._log_telemetry(
                            combo=combo, strategy=strategy, provider_id=pid, model=mid,
                            protocol="anthropic-xlat", status_code=200, ok=True, latency_ms=lat,
                            saved_tokens=saved_tokens, decision=f"{decision} xlat attempt={idx+1}",
                        )
                        return openai_to_anthropic_response(data, req_model)
                    errors.append(f"{pid}/{mid}: HTTP {st} {err[:80]}")

        raise RuntimeError("All providers failed for /v1/messages: " + " | ".join(errors[:5]))

    async def test_provider(self, pid: str) -> dict[str, Any]:
        if pid not in self.providers:
            raise KeyError(pid)
        p = self.providers[pid]
        mid = p.get("default_model") or "auto"
        st, data, err, lat = await self._call_openai_upstream(
            pid,
            mid,
            {"messages": [{"role": "user", "content": "Reply with OK"}], "max_tokens": 12},
        )
        reply = ""
        if st == 200 and data:
            reply = (((data.get("choices") or [{}])[0].get("message") or {}).get("content") or "")[:120]
        return {"provider": pid, "model": mid, "ok": st == 200, "status": st, "latency_ms": lat, "reply": reply, "error": err[:200]}

    async def close(self) -> None:
        await self.client.aclose()
