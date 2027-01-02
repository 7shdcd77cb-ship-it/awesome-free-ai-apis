#!/usr/bin/env python3
"""Public 24h Live Status, TTFT, Throughput & Empirical Reliability Monitor for iishkoRouter.

Probes:
  1. All keyless LLM chat gateways from iishkorouter/presets.json with a REAL streaming
     POST /chat/completions request (measuring real HTTP status, TTFT ms, total latency ms,
     actual tokens/sec, and returned model). Zero fake numbers, zero substring scoring.
  2. Flagship free-tier BYOK endpoints without a key: GET /models, and where that says nothing,
     POST /chat/completions. An answer that asks for a key means the API is alive.

Keeps the probes of the last 24 hours in:
  - docs/status.json          (consumed by the live website & iishkoRouter stability ranker)
  - STATUS.md                 (human-readable public status report in repository root)
"""
from __future__ import annotations

import argparse
import asyncio
import json
import re
import statistics
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import httpx

ROOT = Path(__file__).resolve().parent.parent
PRESETS_PATH = ROOT / "iishkorouter" / "presets.json"
STATUS_JSON_PATH = ROOT / "docs" / "status.json"
STATUS_MD_PATH = ROOT / "STATUS.md"

WINDOW_HOURS = 24
TS_FORMAT = "%Y-%m-%d %H:%M UTC"
UA = "iishkoRouter-LiveStatus/4.1 (+https://github.com/7shdcd77cb-ship-it/awesome-free-ai-apis)"

FLAGSHIP_BYOK_IDS: tuple[str, ...] = (
    "openrouter",
    "groq",
    "cerebras-inference",
    "nvidia-nim-build-nvidia-com",
    "google-ai-studio-gemini-api",
    "z-ai-glm-api",
    "aihubmix",
    "silvr-ai",
    "cohere",
)
ASKS_FOR_KEY = re.compile(r"api[\s_-]?key|authoriz|authenticat|credential|token", re.I)


def compute_reliability_score(
    uptime_24h_pct: float,
    median_ttft_ms: int | None,
    avg_tps: float | None,
    currently_up: bool,
) -> int:
    """100% empirical reliability score (0-100) from measured uptime + TTFT + decode speed.

    - 70% weight: 24h empirical success rate (0..70)
    - 20% weight: TTFT responsiveness (<=400ms -> 20, >=6000ms -> 0)
    - 10% weight: decode speed tok/s (>=60 tok/s -> 10, 0 -> 0)
    - If currently down right now, capped at 45 so dead gateways never sit at the top.
    """
    if uptime_24h_pct <= 0:
        return 0
    uptime_pts = max(0.0, min(70.0, uptime_24h_pct * 0.70))
    if median_ttft_ms is not None and median_ttft_ms > 0:
        # Linear scale: 400ms -> 20 pts, 6000ms -> 0 pts
        ttft_pts = max(0.0, min(20.0, 20.0 * (6000.0 - float(median_ttft_ms)) / 5600.0))
    else:
        ttft_pts = 0.0
    if avg_tps is not None and avg_tps > 0:
        tps_pts = max(0.0, min(10.0, 10.0 * (float(avg_tps) / 60.0)))
    else:
        tps_pts = 5.0 if currently_up and median_ttft_ms else 0.0

    score = int(round(uptime_pts + ttft_pts + tps_pts))
    if not currently_up:
        score = min(score, 45)
    return max(0, min(100, score))


async def probe_keyless_chat(
    client: httpx.AsyncClient,
    provider: dict[str, Any],
    timeout_s: float = 18.0,
) -> dict[str, Any]:
    """Send a real streaming OpenAI /chat/completions probe and measure real TTFT & tok/s."""
    pid = provider["id"]
    name = provider.get("name") or pid
    base = (provider.get("api_base") or "").rstrip("/")
    model = provider.get("default_model") or (provider.get("models") or ["auto"])[0]
    url = base if base.endswith("/chat/completions") else f"{base}/chat/completions"
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": "Count from 1 to 5 separated by spaces."}],
        "max_tokens": 128,
        "temperature": 0.0,
        "stream": True,
    }
    headers = {
        "Content-Type": "application/json",
        "Accept": "text/event-stream, application/json",
        "User-Agent": UA,
    }

    t0 = time.perf_counter()
    first_tok_t: float | None = None
    chunks: list[str] = []
    reasoning_chunks: list[str] = []
    returned_model = ""
    completion_tokens = 0
    http_status = 0
    err = ""

    try:
        async with client.stream("POST", url, json=payload, headers=headers, timeout=timeout_s) as resp:
            http_status = resp.status_code
            ct = (resp.headers.get("content-type") or "").lower()
            if http_status != 200:
                body = (await resp.aread()).decode("utf-8", errors="ignore")[:180].strip()
                err = f"HTTP {http_status}" + (f": {body[:60]}" if body else "")
            elif "text/event-stream" in ct or "event-stream" in ct:
                async for line in resp.aiter_lines():
                    if not line:
                        continue
                    s = line.strip()
                    if not s.startswith("data:"):
                        continue
                    data_str = s[5:].strip()
                    if data_str == "[DONE]":
                        break
                    try:
                        ev = json.loads(data_str)
                    except Exception:
                        continue
                    if not returned_model and ev.get("model"):
                        returned_model = str(ev["model"])
                    usage = ev.get("usage")
                    if isinstance(usage, dict) and usage.get("completion_tokens"):
                        completion_tokens = int(usage["completion_tokens"])
                    choices = ev.get("choices") or []
                    if choices and isinstance(choices[0], dict):
                        delta = choices[0].get("delta") or {}
                        piece = delta.get("content") or ""
                        rpiece = delta.get("reasoning_content") or delta.get("reasoning") or ""
                        if piece or rpiece:
                            if first_tok_t is None:
                                first_tok_t = time.perf_counter()
                        if piece:
                            chunks.append(str(piece))
                        elif rpiece:
                            reasoning_chunks.append(str(rpiece))
            else:
                raw = await resp.aread()
                first_tok_t = time.perf_counter()
                txt = raw.decode("utf-8", errors="ignore").strip()
                if txt.startswith("data:"):
                    for line in txt.splitlines():
                        s = line.strip()
                        if not s.startswith("data:"):
                            continue
                        ds = s[5:].strip()
                        if ds == "[DONE]":
                            break
                        try:
                            ev = json.loads(ds)
                            if not returned_model and ev.get("model"):
                                returned_model = str(ev["model"])
                            choices = ev.get("choices") or []
                            if choices and isinstance(choices[0], dict):
                                delta = choices[0].get("delta") or choices[0].get("message") or {}
                                if delta.get("content"):
                                    chunks.append(str(delta["content"]))
                                elif delta.get("reasoning_content") or delta.get("reasoning"):
                                    reasoning_chunks.append(str(delta.get("reasoning_content") or delta.get("reasoning")))
                        except Exception:
                            continue
                else:
                    try:
                        data = json.loads(txt)
                        returned_model = str(data.get("model") or "")
                        usage = data.get("usage") or {}
                        if isinstance(usage, dict) and usage.get("completion_tokens"):
                            completion_tokens = int(usage["completion_tokens"])
                        choices = data.get("choices") or []
                        if choices and isinstance(choices[0], dict):
                            msg = choices[0].get("message") or {}
                            piece = msg.get("content") or ""
                            rpiece = msg.get("reasoning_content") or msg.get("reasoning") or ""
                            if piece:
                                chunks.append(str(piece))
                            elif rpiece:
                                reasoning_chunks.append(str(rpiece))
                    except Exception as exc:
                        err = f"Invalid JSON: {type(exc).__name__}"
    except httpx.TimeoutException:
        err = f"Timeout ({int(timeout_s)}s)"
    except Exception as exc:
        err = f"{type(exc).__name__}: {str(exc)[:60]}"

    t_end = time.perf_counter()
    total_ms = int((t_end - t0) * 1000)
    ttft_ms = int((first_tok_t - t0) * 1000) if first_tok_t is not None else total_ms
    reply_text = ("".join(chunks).strip() or "".join(reasoning_chunks).strip())
    ok = http_status == 200 and bool(reply_text)
    if http_status == 200 and not reply_text and not err:
        err = "Empty completion body"

    est_tokens = completion_tokens if completion_tokens > 0 else max(1, len(reply_text) // 4) if ok else 0
    decode_s = max(0.05, (t_end - (first_tok_t or t0)))
    # If non-streaming, decode_s falls back to total duration so tok/s is never inflated
    if first_tok_t is None or (t_end - first_tok_t) < 0.03:
        decode_s = max(0.05, t_end - t0)
    tps = round(est_tokens / decode_s, 1) if ok and est_tokens > 0 else 0.0

    return {
        "id": pid,
        "name": name,
        "kind": "keyless_chat",
        "api_base": base,
        "requested_model": model,
        "returned_model": returned_model or (model if ok else ""),
        "ok": ok,
        "status_label": "LIVE_200" if ok else (f"HTTP_{http_status}" if http_status else "ERROR"),
        "http_status": http_status,
        "ttft_ms": ttft_ms if ok else None,
        "total_ms": total_ms,
        "tokens_per_sec": tps if ok else None,
        "reply_preview": reply_text[:48] if ok else "",
        "error": "" if ok else err,
    }


async def probe_byok_endpoint(
    client: httpx.AsyncClient,
    provider: dict[str, Any],
    timeout_s: float = 10.0,
) -> dict[str, Any]:
    """Ask a BYOK provider for its models without a key. Some (Gemini) have no public /models, so a chat request
    without a key is the second try: an API that is alive answers that the key is missing.
    """
    pid = provider["id"]
    name = provider.get("name") or pid
    base = (provider.get("api_base") or "").rstrip("/")
    headers = {"Accept": "application/json", "User-Agent": UA}
    t0 = time.perf_counter()
    http_status = 0
    models_count: int | None = None
    err = ""
    status_label = "ERROR"
    ok = False

    try:
        resp = await client.get(f"{base}/models", headers=headers, timeout=timeout_s)
        if resp.status_code not in (200, 401):
            t0 = time.perf_counter()
            body = {"model": provider.get("default_model") or "auto", "messages": [{"role": "user", "content": "hi"}], "max_tokens": 1}
            resp = await client.post(f"{base}/chat/completions", json=body, headers=headers, timeout=timeout_s)
        http_status = resp.status_code
        if http_status == 200 and resp.request.method == "GET":
            ok = True
            status_label = "CATALOG_200"
            try:
                body = resp.json()
                if isinstance(body, dict) and isinstance(body.get("data"), list):
                    models_count = len(body["data"])
                elif isinstance(body, list):
                    models_count = len(body)
            except Exception:
                pass
        elif http_status == 401 or (http_status in (400, 403) and "json" in resp.headers.get("content-type", "") and ASKS_FOR_KEY.search(resp.text[:2000])):
            ok = True
            status_label = f"AUTH_ALIVE_{http_status}"
        else:
            err = f"HTTP {http_status}"
            status_label = f"HTTP_{http_status}"
    except httpx.TimeoutException:
        err = f"Timeout ({int(timeout_s)}s)"
    except Exception as exc:
        err = f"{type(exc).__name__}: {str(exc)[:60]}"

    latency_ms = int((time.perf_counter() - t0) * 1000)
    return {
        "id": pid,
        "name": name,
        "kind": "byok_endpoint",
        "api_base": base,
        "default_model": provider.get("default_model") or "",
        "ok": ok,
        "status_label": status_label,
        "http_status": http_status,
        "ttft_ms": latency_ms if ok else None,
        "total_ms": latency_ms,
        "models_count": models_count,
        "error": err,
    }


def merge_rolling_history(
    prev_doc: dict[str, Any] | None,
    current_rows: list[dict[str, Any]],
    checked_at: str,
) -> dict[str, Any]:
    """Add the current probes to the ones of the last 24 hours and compute the stats. GitHub often starts
    scheduled jobs late or skips them, so the window is measured in hours, not in probes.
    """
    since = datetime.strptime(checked_at, TS_FORMAT) - timedelta(hours=WINDOW_HOURS)
    prev_by_id: dict[str, dict[str, Any]] = {}
    if isinstance(prev_doc, dict):
        for section in ("keyless_gateways", "byok_endpoints"):
            for item in prev_doc.get(section) or []:
                if isinstance(item, dict) and item.get("id"):
                    prev_by_id[item["id"]] = item

    keyless_out: list[dict[str, Any]] = []
    byok_out: list[dict[str, Any]] = []

    for row in current_rows:
        pid = row["id"]
        old_hist = list((prev_by_id.get(pid) or {}).get("history") or [])
        sample = {
            "ts": checked_at,
            "ok": bool(row["ok"]),
            "http": int(row.get("http_status") or 0),
            "ttft_ms": row.get("ttft_ms"),
            "tps": row.get("tokens_per_sec"),
        }
        hist = [h for h in old_hist if datetime.strptime(h["ts"], TS_FORMAT) > since] + [sample]
        ok_samples = [h for h in hist if h.get("ok")]
        uptime_pct = round(100.0 * len(ok_samples) / max(1, len(hist)), 1)
        ttfts = [int(h["ttft_ms"]) for h in ok_samples if h.get("ttft_ms") is not None]
        tpss = [float(h["tps"]) for h in ok_samples if h.get("tps") is not None and float(h["tps"]) > 0]
        med_ttft = int(statistics.median(ttfts)) if ttfts else None
        avg_tps = round(sum(tpss) / len(tpss), 1) if tpss else None
        rel_score = compute_reliability_score(uptime_pct, med_ttft, avg_tps, bool(row["ok"]))

        merged = {
            **row,
            "samples_24h": len(hist),
            "uptime_24h_pct": uptime_pct,
            "median_ttft_ms": med_ttft,
            "avg_tokens_per_sec": avg_tps,
            "reliability_score": rel_score,
            "history": hist,
        }
        if row["kind"] == "keyless_chat":
            keyless_out.append(merged)
        else:
            byok_out.append(merged)

    keyless_out.sort(key=lambda x: (-int(x["ok"]), -x["reliability_score"], x.get("median_ttft_ms") or 999999))
    byok_out.sort(key=lambda x: (-int(x["ok"]), -x["reliability_score"], x.get("median_ttft_ms") or 999999))

    live_keyless_now = sum(1 for x in keyless_out if x["ok"])
    all_ok_ttfts = [x["ttft_ms"] for x in keyless_out if x["ok"] and x.get("ttft_ms") is not None]
    avg_uptime_keyless = round(
        sum(x["uptime_24h_pct"] for x in keyless_out) / max(1, len(keyless_out)), 1
    )

    return {
        "schema_version": "1.0",
        "updated_at": checked_at,
        "window_hours": WINDOW_HOURS,
        "summary": {
            "keyless_live_now": live_keyless_now,
            "keyless_total": len(keyless_out),
            "keyless_avg_uptime_24h_pct": avg_uptime_keyless,
            "keyless_median_ttft_ms": int(statistics.median(all_ok_ttfts)) if all_ok_ttfts else None,
            "byok_reachable_now": sum(1 for x in byok_out if x["ok"]),
            "byok_total": len(byok_out),
        },
        "keyless_gateways": keyless_out,
        "byok_endpoints": byok_out,
    }


def render_status_md(doc: dict[str, Any]) -> str:
    s = doc["summary"]
    ts = doc["updated_at"]
    ttft_str = f"{s['keyless_median_ttft_ms']} ms" if s.get("keyless_median_ttft_ms") is not None else "n/a"

    lines = [
        "# 📡 Public 24h Live Status — Real Inference, Uptime & TTFT",
        "",
        f"Updated automatically every hour by [`scripts/live_status.py`](scripts/live_status.py) ([`.github/workflows/live_status.yml`](.github/workflows/live_status.yml)). Last probe: **`{ts}`**.",
        "",
        f"> **Right now:** **`{s['keyless_live_now']} / {s['keyless_total']}` zero-key LLM chat gateways** answered a real streaming prompt (`200 OK` + non-empty completion) · **Median TTFT:** `{ttft_str}` · **24h rolling success:** `{s['keyless_avg_uptime_24h_pct']}%` · **Flagship BYOK APIs reachable:** `{s['byok_reachable_now']} / {s['byok_total']}`.",
        "",
        "## 1. Zero-Key LLM Chat Gateways (`auto/keyless` — Real Streaming Inference)",
        "",
        "Every check sends a real `POST /chat/completions` (`stream=true`) with zero API keys. Ranked strictly by empirical **Reliability Score (0–100)** (`70%` 24h uptime + `20%` TTFT + `10%` tok/s; currently-down gateways capped at `45`).",
        "",
        "| Status | Gateway | Model | Probes OK, last 24h | Median TTFT | Avg tok/s | Reliability | Last Result |",
        "|:---:|---|---|---:|---:|---:|:---:|---|",
    ]

    for g in doc["keyless_gateways"]:
        icon = "🟢" if g["ok"] else "🔴"
        ttft = f"{g['median_ttft_ms']} ms" if g.get("median_ttft_ms") is not None else "—"
        tps = f"{g['avg_tokens_per_sec']} tok/s" if g.get("avg_tokens_per_sec") else "—"
        detail = f"`200 OK` ({g['total_ms']}ms)" if g["ok"] else f"`{g['error'] or g['status_label']}`"
        hist_bar = "".join("🟩" if h.get("ok") else "🟥" for h in (g.get("history") or [])[-12:])
        lines.append(
            f"| {icon} | **`{g['name']}`** (`{g['id']}`) | `{g.get('returned_model') or g.get('requested_model')}` | "
            f"**{g['uptime_24h_pct']}%** of {g['samples_24h']} {hist_bar} | {ttft} | {tps} | **{g['reliability_score']}** | {detail} |"
        )

    lines.extend([
        "",
        "## 2. Flagship Free-Tier BYOK APIs (Probed Without a Key)",
        "",
        "These require your own free API key (no card). `CATALOG_200` means `/models` returns a public JSON catalog; `AUTH_ALIVE_…` means the API is up and asks for a key. Whether the free tier still works can only be seen with a key.",
        "",
        "| Status | Provider | Endpoint Check | Probes OK, last 24h | Latency | Live `/models` |",
        "|:---:|---|---|---:|---:|---:|",
    ])

    for b in doc["byok_endpoints"]:
        icon = "🟢" if b["ok"] else "🔴"
        lat = f"{b['median_ttft_ms']} ms" if b.get("median_ttft_ms") is not None else f"{b['total_ms']} ms"
        mc = f"`{b['models_count']}`" if b.get("models_count") is not None else "—"
        lines.append(
            f"| {icon} | **`{b['name']}`** | `{b['status_label']}` | **{b['uptime_24h_pct']}%** of {b['samples_24h']} | {lat} | {mc} |"
        )

    lines.extend([
        "",
        "---",
        "",
        "- Machine-readable JSON feed: [`docs/status.json`](docs/status.json) (loaded automatically by the [live website](https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/#status) and `iishkoRouter` empirical stability ranker).",
        "- Run manually anytime: `python3 scripts/live_status.py`.",
        "",
    ])
    return "\n".join(lines)


async def run_live_status(timeout_s: float = 18.0) -> dict[str, Any]:
    presets_doc = json.loads(PRESETS_PATH.read_text(encoding="utf-8"))
    providers = presets_doc.get("providers") or []
    by_id = {p["id"]: p for p in providers if isinstance(p, dict) and p.get("id")}

    keyless_targets = [p for p in providers if p.get("keyless") and p.get("api_base")]
    byok_targets = [by_id[pid] for pid in FLAGSHIP_BYOK_IDS if pid in by_id]
    if gone := [pid for pid in FLAGSHIP_BYOK_IDS if pid not in by_id]:
        print(f"[live_status] not in presets.json, skipped: {', '.join(gone)}", file=sys.stderr)

    async with httpx.AsyncClient(follow_redirects=True, verify=True) as client:
        kl_tasks = [probe_keyless_chat(client, p, timeout_s=timeout_s) for p in keyless_targets]
        byok_tasks = [probe_byok_endpoint(client, p, timeout_s=min(10.0, timeout_s)) for p in byok_targets]
        results = await asyncio.gather(*kl_tasks, *byok_tasks)

    prev_doc = None
    if STATUS_JSON_PATH.exists():
        try:
            prev_doc = json.loads(STATUS_JSON_PATH.read_text(encoding="utf-8"))
        except Exception:
            prev_doc = None

    checked_at = datetime.now(timezone.utc).strftime(TS_FORMAT)
    doc = merge_rolling_history(prev_doc, list(results), checked_at)
    STATUS_JSON_PATH.parent.mkdir(parents=True, exist_ok=True)
    STATUS_JSON_PATH.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    STATUS_MD_PATH.write_text(render_status_md(doc), encoding="utf-8")
    return doc


def main() -> int:
    ap = argparse.ArgumentParser(description="Probe real keyless chat & flagship BYOK endpoints and update 24h status.")
    ap.add_argument("--timeout", type=float, default=18.0, help="Per-gateway streaming probe timeout in seconds")
    args = ap.parse_args()
    doc = asyncio.run(run_live_status(timeout_s=args.timeout))
    s = doc["summary"]
    print(
        f"[live_status] {doc['updated_at']} | keyless live now: {s['keyless_live_now']}/{s['keyless_total']} "
        f"(median TTFT={s['keyless_median_ttft_ms']}ms) | BYOK reachable: {s['byok_reachable_now']}/{s['byok_total']}"
    )
    for g in doc["keyless_gateways"]:
        print(
            f"  {'OK ' if g['ok'] else 'ERR'} {g['id']:18s} | {g['status_label']:10s} | "
            f"ttft={str(g['ttft_ms']):>5s}ms | tps={str(g['tokens_per_sec']):>5s} | "
            f"24h={g['uptime_24h_pct']:5.1f}% | score={g['reliability_score']:3d} | {g['error'] or g['reply_preview']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
