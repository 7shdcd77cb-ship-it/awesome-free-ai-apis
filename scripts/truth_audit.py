#!/usr/bin/env python3
"""Anti-BS Live Truth & Abuz-Score Validator v2.0 for Awesome Free AI & Dev APIs.

Dual-layer live audit that goes far beyond naive homepage HTTP 200 pings:
  1. Probing BOTH landing/docs `url` AND actual `api_base` / `/v1/models` endpoints.
  2. Brutally honest classification — NEVER hides Cloudflare/WAF 403 or fake-keyless 401:
       - `verified_api` : direct HTTP 200 API/JSON or live `/v1/models` catalog confirmed
       - `verified`     : clean HTTP 200 site / OSS repo / REST prefix alive
       - `waf_403`      : explicitly flagged as behind Cloudflare/WAF 403/429 (penalized in score!)
       - `auth_401`     : caught returning 401 on a supposedly keyless API (auto-fixed or flagged!)
       - `dead` / `sunset` : DNS/SSL/404/5xx/parked/sunset/QQ-trap -> quarantined to graveyard.json
  3. Computes deterministic `abuz_score` (0..100) + `grade` (S/A/B/C/D) for EVERY provider
     based on real liveness, non-403 status, no-card, keyless/models verification, generous
     free credits/limits, latency (ms), and caveat penalty.
  4. Writes transparent `VERIFICATION.md`, `TOP-FOR-ABUZ.md` ("Top for Abuz 2.0"),
     `data/audit_report.json`, and stamps live `abuz_score` / `abuz_grade` / `api_probe_status`
     back into `data/catalog.json` when `--stamp-scores` or `--prune` is passed.

Usage:
    python3 scripts/truth_audit.py --all --workers 65 --prune --stamp-scores --write-report
    python3 scripts/truth_audit.py --single "https://api.grexlabs.in/v1"
"""
from __future__ import annotations

import argparse
import asyncio
import json
import re
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import httpx

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
PRESETS_PATH = ROOT / "iishkorouter" / "presets.json"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"

PARKED_OR_DEAD_RE = re.compile(
    r"domain is for sale|buy this domain|sedoparking|hugedomains|dan\.com|afternic|"
    r"godaddy parked|this domain has expired|account suspended|website suspended|"
    r"parked free, courtesy of|domain may be for sale|this site can.?t be reached|"
    r"brought to you by porkbun|a brand new domain!|namecheap parking|is parked free|"
    r"error 522|error 521|error 523|error 525|error 526|nxdomain|"
    r"deployment_not_found|this vercel deployment|project has been paused",
    re.I,
)

SUNSET_OR_NO_FREE_RE = re.compile(
    r"has shut down|has been shut down|ceased operations|we are shutting down|"
    r"sunsetting|has been discontinued|service has ended|permanently closed|"
    r"free (?:tier|plan) (?:has been |is )?(?:discontinued|retired|ended|removed|no longer available)|"
    r"no longer offers? a free (?:tier|plan)|no longer accepting new signups|"
    r"we no longer offer a free|free accounts? (?:are|is) no longer",
    re.I,
)

FREE_EVIDENCE_RE = re.compile(
    r"free|open[\s-]*source|\$0|0/mo|credit|trial|hobby|starter|community|developer|"
    r"grant|student|sandbox|public api|keyless|unlimited|always free|playground|beta|docs|api",
    re.I,
)

NEWAPI_TRAP_RE = re.compile(
    r"暂停新用户注册|暂停注册|关闭注册|停止注册|非公益|非免费|禁止白嫖|"
    r"绑定\s*qq|qq\s*群签到|仅限\s*qq|只支持\s*qq|邀请码注册|仅限邀请|linux\.do",
    re.I,
)

WAF_SERVERS = ("cloudflare", "akamai", "fastly", "vercel", "ddos-guard", "imperva", "datadome", "awselb", "cloudfront")
USD_RE = re.compile(r"(?:\$|€)\s*(\d[\d,]*(?:\.\d+)?)\s*([KM](?![a-z]))?", re.I)  # "$5k", but not "$13 monthly"


def extract_title(html: str) -> str:
    m = re.search(r"<title[^>]*>(.*?)</title>", html[:15000], re.I | re.S)
    if not m:
        return ""
    return " ".join(m.group(1).split())[:120]


def _extract_max_usd(blob: str) -> float:
    best = 0.0
    for m in USD_RE.finditer(blob or ""):
        try:
            v = float(m.group(1).replace(",", ""))
            if m.group(2):
                v *= 1000 if m.group(2).upper() == "K" else 1_000_000
            if v >= 1.0 and v > best:
                best = v
        except ValueError:
            pass
    return best


_NEGATED_UNLIMITED_RE = re.compile(
    r"(?:не\s+является\s+безлимит|не\s+безлимит|нет\s+безлимит|без\s+безлимит|безлимит[а-яё]*\s+(?:нет|отсутств|не\s+предусмотр)|"
    r"\bno\s+unlimited\b|\bnot\s+unlimited\b|\bnon[\s-]*unlimited\b|\bwithout\s+unlimited\b|"
    r"limited\s*\(not\s+unlimited\))",
    re.I,
)
_POSITIVE_UNLIMITED_RE = re.compile(r"\bunlimited\b|безлимит|\balways\s+free\b", re.I)


# What costs the reader time or money, unless the caveat says it is NOT needed
_HURDLE_RE = re.compile(r"phone|waitlist|approval|expires in 7|card required|credit card", re.I)
_NO_HURDLE_RE = re.compile(rf"\b(?:no|not|without|never|нет|не|без)\b[^.;,]{{0,40}}?(?:{_HURDLE_RE.pattern})(?:\s+required)?", re.I)


def strikes_to_bury(reason: str) -> int:
    """How many failed audits in a row bury an entry. An error page is an answer of the service itself. Silence is
    weaker evidence: many sites drop connections from GitHub's addresses and work fine for people."""
    return 5 if reason == "TIMEOUT" or reason.startswith("ERR:") else 2


def _has_hurdle(caveat: str) -> bool:
    return bool(_HURDLE_RE.search(_NO_HURDLE_RE.sub(" ", caveat)))


def _has_positive_unlimited(blob: str) -> bool:
    """Return True only when 'unlimited'/'безлимит'/'always free' appears WITHOUT negation."""
    if not blob:
        return False
    cleaned = _NEGATED_UNLIMITED_RE.sub(" ", blob)
    return bool(_POSITIVE_UNLIMITED_RE.search(cleaned))


def compute_abuz_score(item: dict[str, Any], audit: dict[str, Any]) -> tuple[int, str]:
    """Compute a brutally honest 0-100 Abuz Score + Grade (S/A/B/C/D)."""
    status = audit.get("status", "unknown")
    api_status = audit.get("api_probe_status", "")
    code = int(audit.get("http_code") or 0)
    lat = int(audit.get("latency_ms") or 0)
    mc = audit.get("api_models_count")
    if isinstance(mc, str):
        mc = int(mc) if mc.isdigit() else None

    if status in ("dead", "sunset"):
        return 0, "D"

    score = 0
    # 1. Reachability & Honest API Proof (up to 38 pts)
    if api_status == "api_200_json" or (mc and mc > 0):
        score += 38
    elif api_status in ("api_200", "api_405_post_alive", "api_400_needs_param"):
        score += 34
    elif status == "verified" and code in (200, 201, 202, 204):
        score += 30
    elif status == "api_gated" and code in (401, 405, 406):
        score += 22  # Alive API endpoint, but gated by auth/method (NOT clean HTTP 200)
    elif status == "waf_403":
        score += 12  # Heavy penalty: behind WAF/403
    else:
        score += 16

    # 2. Frictionless access: no card + easy signup (up to 22 pts)
    if not item.get("card_required", False):
        score += 12
    signup = item.get("signup", "")
    if signup == "no_account":
        if api_status == "api_401_needs_key":
            score -= 15  # Caught lying about keyless!
        elif api_status == "api_403_blocked":
            score -= 8
        else:
            score += 10
    elif signup in ("email", "oauth", "github"):
        score += 6
    elif signup == "phone":
        score += 2

    # 3. Free Value / Generosity (up to 22 pts)
    blob = f"{item.get('free_offer', '')} {item.get('limits', '')}".lower()
    usd = _extract_max_usd(blob)
    tier = item.get("tier", "")
    if _has_positive_unlimited(blob):
        score += 18
    elif tier in ("keyless", "permanent", "renewable"):
        score += 14
    elif tier == "grant" and usd >= 500:
        score += 18
    elif usd >= 100:
        score += 18
    elif usd >= 20:
        score += 14
    elif usd >= 5:
        score += 10
    else:
        score += 8

    if item.get("anthropic_compatible"):
        score += 4
    if item.get("openai_compatible"):
        score += 3
    if mc and mc >= 50:
        score += 5
    elif mc and mc >= 5:
        score += 3

    # 4. Speed & Reliability (up to 10 pts)
    if 0 < lat <= 500:
        score += 10
    elif 500 < lat <= 1200:
        score += 7
    elif 1200 < lat <= 2500:
        score += 4
    elif lat > 4000:
        score -= 5

    # 5. Editorial flagship verification & caveat penalty
    if item.get("flagship"):
        score += 5
    if _has_hurdle(item.get("caveat") or ""):
        score -= 6

    score = max(1, min(100, int(score)))
    if score >= 88:
        grade = "S"
    elif score >= 75:
        grade = "A"
    elif score >= 60:
        grade = "B"
    elif score >= 45:
        grade = "C"
    else:
        grade = "D"
    return score, grade


async def chat_works_without_key(client: httpx.AsyncClient, item: dict[str, Any], api_base: str) -> bool:
    """Some keyless gateways keep only their /models behind a key."""
    model = (item.get("models") or item.get("models_sample") or ["auto"])[0]
    r = await client.post(f"{api_base}/chat/completions", json={"model": model, "messages": [{"role": "user", "content": "hi"}], "max_tokens": 1}, timeout=15.0)
    return r.status_code == 200 and '"choices"' in r.text


async def audit_one(
    client: httpx.AsyncClient,
    sem: asyncio.Semaphore,
    item: dict[str, Any],
    probe_api: bool = True,
) -> dict[str, Any]:
    url = item["url"]
    res: dict[str, Any] = {
        "id": item["id"],
        "name": item["name"],
        "department": item.get("department", ""),
        "url": url,
        "signup": item.get("signup", ""),
        "status": "unknown",          # verified | waf_403 | suspicious | dead | sunset
        "http_code": 0,
        "latency_ms": 0,
        "title": "",
        "free_signal_seen": False,
        "api_models_count": None,
        "api_probe_code": None,
        "api_probe_status": "",       # api_200_json | api_200 | api_403_blocked | api_401_needs_key | api_405_post_alive | api_400_needs_param | api_404_needs_path | api_dead
        "reason": "",
        "abuz_score": 0,
        "abuz_grade": "D",
    }

    async with sem:
        t0 = time.perf_counter()
        r = None
        last_exc: Exception | None = None
        for attempt in range(2):
            try:
                r = await client.get(url, follow_redirects=True)
                if r.status_code in (500, 502, 503, 504, 520, 522, 524) and attempt == 0:
                    await asyncio.sleep(0.7)
                    continue
                break
            except Exception as e:
                last_exc = e
                if attempt == 0:
                    await asyncio.sleep(0.7)
                    continue
        if r is None:
            res["status"] = "dead"
            res["reason"] = "TIMEOUT" if isinstance(last_exc, httpx.TimeoutException) else f"ERR:{type(last_exc).__name__}"
            res["latency_ms"] = int((time.perf_counter() - t0) * 1000)
            res["abuz_score"], res["abuz_grade"] = compute_abuz_score(item, res)
            return res

        try:
            code = r.status_code
            res["http_code"] = code
            res["latency_ms"] = int((time.perf_counter() - t0) * 1000)
            hdrs = {k.lower(): v.lower() for k, v in r.headers.items()}
            body = r.text[:40000] if r.content else ""
            title = extract_title(body)
            res["title"] = title
            final_host = urlparse(str(r.url)).netloc.lower()
            orig_host = urlparse(url).netloc.lower()

            if PARKED_OR_DEAD_RE.search(body):
                res["status"] = "dead"
                res["reason"] = f"parked_or_dead_page (HTTP {code})"
                res["abuz_score"], res["abuz_grade"] = compute_abuz_score(item, res)
                return res

            head_txt = f"{title} {body[:4000]}"
            if SUNSET_OR_NO_FREE_RE.search(head_txt) and "github.com" not in orig_host:
                if re.search(
                    r"has shut down|has been shut down|ceased operations|we are shutting down|permanently closed|"
                    r"free (?:tier|plan) (?:has been |is )?(?:discontinued|retired|ended|removed)",
                    head_txt,
                    re.I,
                ):
                    res["status"] = "sunset"
                    res["reason"] = "explicit_sunset_or_free_tier_ended_banner"
                    res["abuz_score"], res["abuz_grade"] = compute_abuz_score(item, res)
                    return res

            if code in (200, 201, 202, 204):
                res["free_signal_seen"] = (
                    bool(FREE_EVIDENCE_RE.search(body))
                    or ("github.com" in final_host)
                    or ("json" in hdrs.get("content-type", ""))
                )
                res["status"] = "verified"
                res["reason"] = "HTTP_200_OK"
            elif code in (401, 405, 406) and ("api." in orig_host or "/v1" in url or "/api" in url or "/mcp" in url):
                res["status"] = "api_gated"
                res["free_signal_seen"] = True
                res["reason"] = f"API_GATED_HTTP_{code}"
            elif code in (403, 429):
                server = hdrs.get("server", "")
                is_waf = (
                    "cf-ray" in hdrs
                    or any(w in server for w in WAF_SERVERS)
                    or "just a moment" in body.lower()
                    or "attention required" in body.lower()
                    or (title and "403 forbidden" not in title.lower() and "access denied" not in title.lower())
                )
                if is_waf:
                    res["status"] = "waf_403"
                    res["reason"] = f"WAF_PROTECTED({code})"
                else:  # the server is alive and refuses the robot, so this says nothing about the service
                    res["status"] = "waf_403"
                    res["reason"] = f"HTTP_{code}_BLOCKED"
            elif code == 451:
                res["status"] = "waf_403"
                res["reason"] = "BLOCKED_IN_ROBOT_REGION(451)"
            elif code in (404, 410) or code >= 500:
                res["status"] = "dead"
                res["reason"] = f"HTTP_{code}"
                res["abuz_score"], res["abuz_grade"] = compute_abuz_score(item, res)
                return res
            else:
                res["status"] = "suspicious"
                res["reason"] = f"HTTP_{code}"

            # Deep Layer 2: Probe real api_base for LLM gateways & keyless hosted APIs
            api_base = (item.get("api_base") or "").strip().rstrip("/")
            if probe_api and api_base.startswith("http") and "{" not in api_base:
                is_llm = item.get("department") == "01-llm-inference"
                is_keyless = item.get("signup") == "no_account" and item.get("department") != "09-local-and-selfhosted-oss"
                if is_llm or is_keyless:
                    probe_url = f"{api_base}/models" if (is_llm and not api_base.endswith("/models")) else api_base
                    try:
                        mr = await client.get(probe_url, timeout=7.0, headers={"Accept": "application/json, text/plain, */*"})
                        res["api_probe_code"] = mr.status_code
                        mct = mr.headers.get("content-type", "").lower()
                        mtxt = mr.text[:2000] if mr.content else ""
                        is_json = "json" in mct or mtxt.lstrip().startswith(("{", "["))
                        if mr.status_code == 200:
                            res["api_probe_status"] = "api_200_json" if is_json else "api_200"
                            if is_llm and is_json and '"data"' in mtxt:
                                try:
                                    mdata = mr.json()
                                    if isinstance(mdata.get("data"), list):
                                        res["api_models_count"] = len(mdata["data"])
                                except Exception:
                                    pass
                        elif mr.status_code == 403:
                            res["api_probe_status"] = "api_403_blocked"
                        elif mr.status_code == 401:
                            works = is_llm and is_keyless and await chat_works_without_key(client, item, api_base)
                            res["api_probe_status"] = "api_200_json" if works else "api_401_needs_key"
                        elif mr.status_code == 405:
                            res["api_probe_status"] = "api_405_post_alive"
                        elif mr.status_code == 400:
                            res["api_probe_status"] = "api_400_needs_param"
                        elif mr.status_code == 404:
                            res["api_probe_status"] = "api_404_needs_path"
                        else:
                            res["api_probe_status"] = f"api_http_{mr.status_code}"
                    except Exception:
                        res["api_probe_status"] = "api_timeout"

                # NewAPI / OneAPI trap detector on LLM relays
                if is_llm and (item.get("flagship") or any(k in api_base for k in ("router", "relay", "api.", "free"))):
                    root_api = f"{urlparse(api_base).scheme}://{urlparse(api_base).netloc}"
                    try:
                        sr = await client.get(f"{root_api}/api/status", timeout=4.0)
                        if sr.status_code == 200 and sr.text.strip().startswith("{"):
                            st = sr.json()
                            if isinstance(st, dict) and isinstance(st.get("data"), dict):
                                sdata = st["data"]
                                if sdata.get("register_enabled") is False:
                                    res["status"] = "sunset"
                                    res["reason"] = "NEWAPI_REGISTRATION_CLOSED"
                                    res["abuz_score"], res["abuz_grade"] = compute_abuz_score(item, res)
                                    return res
                                if sdata.get("qq_only") or sdata.get("checkin_qq_only") or sdata.get("register_qq_only") or sdata.get("invite_only_registration"):
                                    res["status"] = "sunset"
                                    res["reason"] = "NEWAPI_QQ_OR_INVITE_LOCK"
                                    res["abuz_score"], res["abuz_grade"] = compute_abuz_score(item, res)
                                    return res
                                if NEWAPI_TRAP_RE.search(json.dumps(sdata, ensure_ascii=False)):
                                    res["status"] = "sunset"
                                    res["reason"] = "NEWAPI_TRAP_DETECTED"
                                    res["abuz_score"], res["abuz_grade"] = compute_abuz_score(item, res)
                                    return res
                    except Exception:
                        pass

            res["abuz_score"], res["abuz_grade"] = compute_abuz_score(item, res)
            return res
        except Exception as e:
            res["status"] = "dead"
            res["reason"] = f"ERR:{type(e).__name__}"
            res["latency_ms"] = int((time.perf_counter() - t0) * 1000)
            res["abuz_score"], res["abuz_grade"] = compute_abuz_score(item, res)
            return res


def write_top_for_abuz_md(providers: list[dict[str, Any]], audited_at: str) -> None:
    """Generate TOP-FOR-ABUZ.md ('Топ для абуза 2.0') ranked strictly by real Abuz Score (0-100)."""
    s_tier = [p for p in providers if (p.get("abuz_score") or 0) >= 88]
    a_tier = [p for p in providers if 75 <= (p.get("abuz_score") or 0) < 88]

    def _tbl(items: list[dict[str, Any]], limit: int = 20) -> list[str]:
        rows = [
            "| Score | Provider | Free Offer & Limits | Access | API / Speed |",
            "|:---:|---|---|---|---|",
        ]
        for p in items[:limit]:
            sc = p.get("abuz_score", 0)
            gr = p.get("abuz_grade", "B")
            offer = (p.get("free_offer") or "").replace("|", "/").replace("\n", " ")[:120]
            lim = (p.get("limits") or "").replace("|", "/").replace("\n", " ")[:75]
            offer_col = f"{offer}" + (f" · _{lim}_" if lim else "")
            acc = "Keyless $0" if p.get("signup") == "no_account" else ("No card" if not p.get("card_required") else "Card req")
            if p.get("anthropic_compatible"):
                acc += " · Claude Code"
            api_info = []
            if p.get("api_models_count"):
                api_info.append(f"{p['api_models_count']} live models")
            elif p.get("api_probe_status") == "api_200_json":
                api_info.append("200 JSON live")
            elif p.get("api_probe_status") == "api_200":
                api_info.append("200 OK live")
            if p.get("latency_ms"):
                api_info.append(f"{p['latency_ms']}ms")
            rows.append(f"| **{sc} ({gr})** | **[{p['name']}]({p['url']})** | {offer_col} | {acc} | {' · '.join(api_info) or 'HTTP 200'} |")
        return rows

    shown = [p for p in providers if p.get("audit_status") not in ("waf_403", "unreachable") and p.get("api_probe_status") != "api_403_blocked"]
    by_dept = lambda d: sorted(
        [p for p in shown if p.get("department") == d],
        key=lambda x: (-(x.get("abuz_score") or 0), -(x.get("api_models_count") or 0), x.get("latency_ms") or 99999, x["name"].lower()),
    )
    true_keyless = sorted(
        [p for p in shown if p.get("signup") == "no_account" and p.get("department") != "09-local-and-selfhosted-oss" and p.get("api_probe_status") in ("api_200_json", "api_200")],
        key=lambda x: (-(x.get("abuz_score") or 0), 0 if x.get("api_probe_status") == "api_200_json" else 1, x.get("latency_ms") or 99999),
    )

    lines = [
        "# 🏆 Top for Abuz 2.0 — Live Scored Leaderboard (0–100)",
        "",
        f"Auto-ranked by [`scripts/truth_audit.py`](scripts/truth_audit.py) on **`{audited_at}`**. Left out: {len(providers) - len(shown):,} services that answered the robot with 403 or not at all.",
        "",
        f"> **Live Grades across {len(providers):,} audited services:** **{len(s_tier):,} Tier-S (88–100)** · **{len(a_tier):,} Tier-A (75–87)** · **{len(true_keyless):,} keyless APIs whose base URL answers `200`** (an answer, not proof that every method works).",
        ">",
        "> Want all of these behind one local endpoint? Launch **`iishkoRouter`** (`python3 iishkorouter/server.py`) or use our Telegram helper bot **[@Iishkorouterbot](https://t.me/Iishkorouterbot)**.",
        "",
        "---",
        "",
        "## 🧠 Top LLM Gateways & Free Model Credits (01)",
        "",
        *_tbl(by_dept("01-llm-inference"), 25),
        "",
        "## 🔓 Top Keyless APIs: Answer `200` Without a Key",
        "",
        *_tbl(true_keyless, 25),
        "",
        "## 🎨 Top Free Photo, Video, Voice, Music & 3D Gen (04)",
        "",
        *_tbl(by_dept("04-multimodal-media"), 20),
        "",
        "## 🔎 Top Parsing, Scraping, SERP, OCR & Proxies (02)",
        "",
        *_tbl(by_dept("02-parsing-scraping-search"), 20),
        "",
        "## 🧑‍💻 Top Autonomous AI Coworkers & Coding Agents (03)",
        "",
        *_tbl(by_dept("03-coding-agents-ide"), 15),
        "",
        "## 🖥️ Top Sandboxes, Linux VPS & Free GPUs (05)",
        "",
        *_tbl(by_dept("05-compute-vps-sandboxes"), 15),
        "",
        "## 🏛️ Top Cloud Credits & Startup/OSS Grants (06)",
        "",
        *_tbl(by_dept("06-cloud-credits-and-grants"), 15),
        "",
        "---",
        "",
        "Curated & live-scored daily by **[иишко (@AlStack)](https://t.me/AlStack)** · Helper Bot: **[@Iishkorouterbot](https://t.me/Iishkorouterbot)** · Unified API: **[@iishkoai](https://t.me/iishkoai)**",
        "",
    ]
    (ROOT / "TOP-FOR-ABUZ.md").write_text("\n".join(lines), encoding="utf-8")


def write_verification_md(results: list[dict[str, Any]], pruned: list[dict[str, Any]], audited_at: str, total_live: int) -> None:
    counts = Counter(r["status"] for r in results)
    clean_2xx = sum(1 for r in results if r["status"] == "verified" and int(r.get("http_code") or 0) in (200, 201, 202, 204))
    api_gated_cnt = sum(1 for r in results if r["status"] == "api_gated" or (r["status"] == "verified" and int(r.get("http_code") or 0) in (401, 405, 406)))
    grades = Counter(r["abuz_grade"] for r in results if r["status"] not in ("dead", "sunset"))
    api_probed = [r for r in results if r.get("api_models_count") is not None]
    latencies = sorted(r["latency_ms"] for r in results if r["status"] == "verified" and r["latency_ms"] > 0)
    med_ms = latencies[len(latencies) // 2] if latencies else 0

    # Honest Keyless Breakdown
    kl_all = [r for r in results if r.get("signup") == "no_account"]
    kl_oss = [r for r in kl_all if r.get("department") == "09-local-and-selfhosted-oss"]
    kl_hosted = [r for r in kl_all if r.get("department") != "09-local-and-selfhosted-oss"]
    kl_api_200_json = sum(1 for r in kl_hosted if r.get("api_probe_status") == "api_200_json")
    kl_api_200 = sum(1 for r in kl_hosted if r.get("api_probe_status") in ("api_200_json", "api_200"))
    kl_api_alive_param = sum(1 for r in kl_hosted if r.get("api_probe_status") in ("api_405_post_alive", "api_400_needs_param", "api_404_needs_path"))
    kl_api_403 = sum(1 for r in kl_hosted if r.get("api_probe_status") == "api_403_blocked" or r.get("status") == "waf_403")
    kl_api_401 = sum(1 for r in kl_hosted if r.get("api_probe_status") == "api_401_needs_key")

    presets = json.loads(PRESETS_PATH.read_text(encoding="utf-8"))["providers"]
    lines = [
        "# ✅ Live Truth, Keyless Honesty & Abuz-Score Report (v2.1)",
        "",
        f"Automated dual-layer audit executed by [`scripts/truth_audit.py`](scripts/truth_audit.py) on **`{audited_at}`**.",
        "",
        "## Overall Audit Summary",
        "",
        "| Metric | Value |",
        "|---|---:|",
        f"| **Total Entries Audited** | **{len(results):,}** |",
        f"| **Verified Clean HTTP 2xx (`200`/`201`/`202`/`204`)** | **{clean_2xx:,}** |",
        f"| **API Endpoint Alive, Auth/Method-Gated (`401`/`405`/`406`)** | **{api_gated_cnt:,}** |",
        f"| **Behind Cloudflare / WAF 403 (Penalized in Score)** | **{counts['waf_403']:,}** |",
        f"| **OpenAI `/v1/models` Live Catalogs Confirmed** | **{len(api_probed):,}** |",
        f"| **Median Live Response Latency** | **{med_ms} ms** |",
        f"| **Abuz Grades (S / A / B / C)** | **{grades['S']} S · {grades['A']} A · {grades['B']} B · {grades['C']} C** |",
        f"| **Confirmed Dead / Sunset / Trap Pruned** | **{len(pruned):,}** |",
        f"| **Final Live Catalog Count** | **{total_live:,}** |",
        "",
        "## Brutally Honest Keyless Breakdown (No Hype, Real Probes)",
        "",
        "| Keyless Category | Exact Live Count | Meaning |",
        "|---|---:|---|",
        f"| **Direct Hosted API -> `200 OK` (Zero Auth)** | **{kl_api_200:,}** *(incl. **{kl_api_200_json:,}** raw JSON)* | Responds `200 OK` immediately on `GET api_base` with zero headers/key |",
        f"| **Live Zero-Key LLM Chat Gateways in `iishkoRouter`** | **{sum(bool(p.get('keyless')) for p in presets)}** (`auto/keyless`) | Used by `iishkoRouter` when you have no key yet. Hourly results: [STATUS.md](STATUS.md) |",
        f"| **Hosted REST Prefix (`400`/`404`/`405` on root, `200` docs)** | **{kl_api_alive_param:,}** | The base URL alone answers an error. The API may still work with the right path, but that was not checked |",
        f"| **Hosted Free Web Tools (no `api_base`, `200 OK`)** | **{sum(1 for r in kl_hosted if not r.get('api_probe_status') and r.get('status') == 'verified'):,}** | Zero-signup browser/web tools returning clean `200 OK` |",
        f"| **Local / Self-Hosted OSS GitHub Repos** | **{len(kl_oss):,}** | Free open-source repos (`09-local-and-selfhosted-oss`), run locally with `$0` |",
        f"| **Flagged `403` / WAF Protected** | **{kl_api_403:,}** | Explicitly penalized in `Abuz Score` and excluded from `TOP-FOR-ABUZ.md` |",
        f"| **Caught `401` (Actually Requires Free Key)** | **{kl_api_401:,}** | Auto-flagged so fake keyless listings never sneak into the top |",
        "",
        "See **[TOP-FOR-ABUZ.md](TOP-FOR-ABUZ.md)** for the cleanest S-tier & A-tier leaderboard.",
        "",
    ]

    if api_probed:
        lines.extend([
            "## Live `/v1/models` Catalogs Confirmed",
            "",
            "| Provider | Live Models | Latency | Abuz Score | URL |",
            "|---|---:|---:|:---:|---|",
        ])
        for r in sorted(api_probed, key=lambda x: (-x["api_models_count"], x["latency_ms"]))[:80]:
            lines.append(f"| **{r['name']}** | `{r['api_models_count']}` | {r['latency_ms']} ms | **{r['abuz_score']} ({r['abuz_grade']})** | {r['url']} |")
        lines.append("")

    if pruned:
        lines.extend([
            f"## Quarantined to Graveyard ({len(pruned)} Dead / Sunset / Trap Entries)",
            "",
            "| Provider | Department | Reason | URL |",
            "|---|---|---|---|",
        ])
        for r in pruned[:100]:
            lines.append(f"| {r['name']} | `{r['department']}` | `{r['reason']}` | {r['url']} |")
        lines.append("")

    (ROOT / "VERIFICATION.md").write_text("\n".join(lines), encoding="utf-8")


async def probe_single(url: str) -> dict[str, Any]:
    """Quick standalone live audit for a single URL (used by @Iishkorouterbot /check and CLI)."""
    u = url.strip()
    if not u.startswith(("http://", "https://")):
        u = "https://" + u
    api_base = u if any(k in u.lower() for k in ("/v1", "/api", "api.")) else ""
    fake_item = {
        "id": "single-check",
        "name": urlparse(u).netloc,
        "department": "01-llm-inference" if ("/v1" in u.lower() or "api." in u.lower()) else "02-parsing-scraping-search",
        "url": u,
        "api_base": api_base,
        "signup": "no_account",
        "card_required": False,
        "openai_compatible": "/v1" in u.lower(),
        "anthropic_compatible": False,
        "free_offer": "",
        "limits": "",
        "tier": "free",
    }
    sem = asyncio.Semaphore(2)
    async with httpx.AsyncClient(
        timeout=httpx.Timeout(10.0, connect=6.0),
        headers={"User-Agent": UA, "Accept": "application/json, text/html, */*"},
        verify=True,
    ) as client:
        return await audit_one(client, sem, fake_item, probe_api=True)


async def run_audit(args: argparse.Namespace) -> int:
    if args.single:
        res = await probe_single(args.single)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0

    catalog = json.loads((DATA_DIR / "catalog.json").read_text(encoding="utf-8"))
    providers: list[dict[str, Any]] = catalog["providers"]

    if args.flagships_only:
        targets = [p for p in providers if p.get("flagship")]
    elif args.dept:
        targets = [p for p in providers if args.dept in p.get("department", "")]
    elif args.keyless_only:
        targets = [p for p in providers if p.get("signup") == "no_account"]
    else:
        targets = list(providers)

    if args.limit:
        targets = targets[: args.limit]

    print(f"[truth_audit v2] Deep-auditing {len(targets):,} entries (workers={args.workers}, timeout={args.timeout}s)...", flush=True)
    sem = asyncio.Semaphore(args.workers)
    limits = httpx.Limits(max_connections=args.workers + 20, max_keepalive_connections=args.workers)
    async with httpx.AsyncClient(
        timeout=httpx.Timeout(args.timeout, connect=min(6.0, args.timeout)),
        limits=limits,
        headers={"User-Agent": UA, "Accept": "text/html,application/xhtml+xml,application/json,*/*;q=0.8"},
        verify=True,
    ) as client:
        results = await asyncio.gather(*(audit_one(client, sem, item, probe_api=not args.no_api_probe) for item in targets))

    audited_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    counts = Counter(r["status"] for r in results)
    grades = Counter(r["abuz_grade"] for r in results if r["status"] not in ("dead", "sunset"))
    print(
        f"[truth_audit v2] Done: verified={counts['verified']} waf_403={counts['waf_403']} "
        f"suspicious={counts['suspicious']} dead={counts['dead']} sunset={counts['sunset']} | "
        f"Grades: S={grades['S']} A={grades['A']} B={grades['B']} C={grades['C']} D={grades['D']}",
        flush=True,
    )

    res_map = {r["id"]: r for r in results}
    pruned: list[dict[str, Any]] = []
    if args.prune:
        # A failed entry only disappears from the tops. It goes to the graveyard when its own page says it is over,
        # or after several failed audits in a row: see strikes_to_bury().
        bad_ids = set()
        for p in providers:
            r = res_map.get(p["id"])
            if not r:
                continue
            p["failed_audits"] = p.get("failed_audits", 0) + 1 if r["status"] == "dead" else 0
            if r["status"] == "sunset" or (r["status"] == "dead" and p["failed_audits"] >= strikes_to_bury(r["reason"])):
                bad_ids.add(p["id"])
            if not p["failed_audits"]:
                del p["failed_audits"]
        if bad_ids:
            pruned = [r for r in results if r["id"] in bad_ids]
            catalog["providers"] = [p for p in providers if p["id"] not in bad_ids]
            grave_path = DATA_DIR / "graveyard.json"
            grave = json.loads(grave_path.read_text(encoding="utf-8")) if grave_path.exists() else {"updated_at": audited_at[:10], "total": 0, "entries": []}
            existing_g = {e.get("name", "").lower() for e in grave.get("entries", [])}
            for r in pruned:
                if r["name"].lower() not in existing_g:
                    grave["entries"].append({
                        "name": r["name"],
                        "ended": audited_at[:10],
                        "reason": f"Auto-pruned by truth_audit v2 ({r['department']}): {r['reason']}",
                        "replacement": "See TOP-FOR-ABUZ.md & live departments/",
                        "ids": [r["id"]],
                    })
                    existing_g.add(r["name"].lower())
            grave["updated_at"] = audited_at[:10]
            grave["total"] = len(grave["entries"])
            grave_path.write_text(json.dumps(grave, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"[truth_audit v2] Pruned {len(pruned)} dead/sunset entries -> data/graveyard.json. Live: {len(catalog['providers']):,}", flush=True)

    if args.stamp_scores or args.prune:
        fixed_401 = 0
        for p in catalog["providers"]:
            r = res_map.get(p["id"])
            if not r:
                continue
            # Honestly downgrade fake keyless entries that returned 401 on root API
            if p.get("signup") == "no_account" and r.get("api_probe_status") == "api_401_needs_key" and p["department"] != "09-local-and-selfhosted-oss":
                p["signup"] = "email"
                if p.get("tier") == "keyless":
                    p["tier"] = "permanent"
                p["caveat"] = f"Listed as keyless, but the API answered 401 without a key on {audited_at[:10]}. {p.get('caveat') or ''}".strip()
                fixed_401 += 1
            p["abuz_score"] = r["abuz_score"]
            p["abuz_grade"] = r["abuz_grade"]
            p["audit_status"] = "unreachable" if r["status"] == "dead" else r["status"]
            p["api_probe_status"] = r["api_probe_status"]
            p["latency_ms"] = r["latency_ms"]
            if r.get("api_models_count") is not None:
                p["api_models_count"] = r["api_models_count"]
        catalog["verified_at"] = audited_at[:10]
        catalog["total"] = len(catalog["providers"])
        (DATA_DIR / "catalog.json").write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[truth_audit v2] Stamped Abuz Scores onto {len(catalog['providers']):,} providers (reclassified {fixed_401} 401-gated LLM entries).", flush=True)

    if args.write_report:
        report_payload = {
            "audited_at": audited_at,
            "scope": "flagships" if args.flagships_only else (args.dept or ("keyless" if args.keyless_only else "all")),
            "total_audited": len(results),
            "summary": dict(counts),
            "grades": dict(grades),
            "pruned_count": len(pruned),
            "pruned": pruned,
            "results": results,
        }
        (DATA_DIR / "audit_report.json").write_text(json.dumps(report_payload, ensure_ascii=False, indent=2), encoding="utf-8")
        write_verification_md(results, pruned, audited_at, len(catalog["providers"]))
        write_top_for_abuz_md(catalog["providers"], audited_at)
        print("[truth_audit v2] Wrote data/audit_report.json, VERIFICATION.md & TOP-FOR-ABUZ.md", flush=True)

    return 0


def main() -> None:
    ap = argparse.ArgumentParser(description="Anti-BS Live Truth & Abuz-Score Validator v2.0")
    ap.add_argument("--all", action="store_true", help="Audit every provider in catalog.json")
    ap.add_argument("--flagships-only", action="store_true", help="Audit flagship providers only")
    ap.add_argument("--keyless-only", action="store_true", help="Audit keyless providers only")
    ap.add_argument("--dept", help="Audit a specific department slug")
    ap.add_argument("--single", help="Audit a single URL immediately and print JSON")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--workers", type=int, default=65)
    ap.add_argument("--timeout", type=float, default=9.0)
    ap.add_argument("--no-api-probe", action="store_true")
    ap.add_argument("--prune", action="store_true", help="Move entries that failed several audits in a row to graveyard.json")
    ap.add_argument("--stamp-scores", action="store_true", help="Stamp abuz_score, abuz_grade, api_probe_status & latency_ms into catalog.json")
    ap.add_argument("--write-report", action="store_true", help="Write data/audit_report.json, VERIFICATION.md & TOP-FOR-ABUZ.md")
    args = ap.parse_args()
    if not (args.all or args.flagships_only or args.dept or args.keyless_only or args.single):
        args.flagships_only = True
    raise SystemExit(asyncio.run(run_audit(args)))


if __name__ == "__main__":
    main()
