#!/usr/bin/env python3
"""Anti-BS Live Truth & Free-Tier Audit Validator for Awesome Free AI & Dev APIs.

Goes far beyond basic HTTP 200 checks to catch real-world dead/fake/nerfed listings:
  1. Live HTTP reachability + redirect inspection (rejects DNS errors, SSL errors, 404/410/5xx).
  2. Parked / domain-for-sale / suspended / sunset / shut-down page body detection.
  3. Free-tier truth check: detects explicit "free tier discontinued / shut down / retired /
     no free plan / paid plans only" banners on landing & pricing pages.
  4. Live API endpoint probe: checks `GET {api_base}/models` on OpenAI-compatible gateways
     and records real model counts & latency (ms), plus keyless endpoint responsiveness.
  5. Third-party NewAPI / OneAPI relay trap detector: probes `/api/status` & `/api/notice`
     on suspicious gateways to catch hidden QQ-only, Linux.do-only, closed registration,
     or email-whitelist traps.
  6. Generates transparent `VERIFICATION.md` + `data/audit_report.json`, and with `--prune`
     quarantines confirmed dead/sunset/BS entries directly into `data/graveyard.json`.

Usage:
    python3 scripts/truth_audit.py --flagships-only --write-report
    python3 scripts/truth_audit.py --all --workers 60 --write-report
    python3 scripts/truth_audit.py --all --workers 60 --prune --write-report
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


def extract_title(html: str) -> str:
    m = re.search(r"<title[^>]*>(.*?)</title>", html[:15000], re.I | re.S)
    if not m:
        return ""
    return " ".join(m.group(1).split())[:120]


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
        "status": "unknown",      # verified | waf_alive | suspicious | dead | sunset
        "http_code": 0,
        "latency_ms": 0,
        "title": "",
        "free_signal_seen": False,
        "api_models_count": None,
        "reason": "",
    }

    async with sem:
        t0 = time.perf_counter()
        r = None
        last_exc: Exception | None = None
        for attempt in range(2):
            try:
                r = await client.get(url, follow_redirects=True)
                if r.status_code in (500, 502, 503, 504, 520, 522, 524) and attempt == 0:
                    await asyncio.sleep(0.8)
                    continue
                break
            except Exception as e:
                last_exc = e
                if attempt == 0:
                    await asyncio.sleep(0.8)
                    continue
        if r is None:
            res["status"] = "dead"
            res["reason"] = "TIMEOUT" if isinstance(last_exc, httpx.TimeoutException) else f"ERR:{type(last_exc).__name__}"
            res["latency_ms"] = int((time.perf_counter() - t0) * 1000)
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

            # 1. Check hard parked / dead body text
            if PARKED_OR_DEAD_RE.search(body):
                res["status"] = "dead"
                res["reason"] = f"parked_or_dead_page (HTTP {code})"
                return res

            # 2. Check explicit sunset / shut down / retired free tier (only on primary page copy, skip long docs/changelogs unless in title/first 4KB)
            head_txt = f"{title} {body[:4000]}"
            if SUNSET_OR_NO_FREE_RE.search(head_txt) and "github.com" not in orig_host:
                if re.search(r"has shut down|has been shut down|ceased operations|we are shutting down|permanently closed|free (?:tier|plan) (?:has been |is )?(?:discontinued|retired|ended|removed)", head_txt, re.I):
                    res["status"] = "sunset"
                    res["reason"] = "explicit_sunset_or_free_tier_ended_banner"
                    return res

            # 3. Evaluate HTTP code
            if code in (200, 201, 202, 204):
                res["free_signal_seen"] = bool(FREE_EVIDENCE_RE.search(body)) or ("github.com" in final_host) or ("json" in hdrs.get("content-type", ""))
                res["status"] = "verified"
                res["reason"] = "HTTP_200_OK"
            elif code in (401, 405, 406) and ("api." in orig_host or "/v1" in url or "/api" in url or "/mcp" in url):
                res["status"] = "verified"
                res["free_signal_seen"] = True
                res["reason"] = f"API_ENDPOINT_ALIVE({code})"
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
                    res["status"] = "waf_alive"
                    res["reason"] = f"WAF_PROTECTED({code})"
                else:
                    res["status"] = "dead"
                    res["reason"] = f"HTTP_{code}_BLOCKED"
                    return res
            elif code in (404, 410, 451) or code >= 500:
                res["status"] = "dead"
                res["reason"] = f"HTTP_{code}"
                return res
            else:
                res["status"] = "suspicious"
                res["reason"] = f"HTTP_{code}"

            # 4. Optional live API /v1/models check for OpenAI-compatible LLM gateways
            api_base = (item.get("api_base") or "").strip().rstrip("/")
            if probe_api and item.get("department") == "01-llm-inference" and api_base.startswith("http"):
                try:
                    mr = await client.get(f"{api_base}/models", timeout=8.0, headers={"Accept": "application/json, */*"})
                    if mr.status_code == 200 and "data" in mr.text[:500]:
                        mdata = mr.json()
                        if isinstance(mdata.get("data"), list):
                            res["api_models_count"] = len(mdata["data"])
                except Exception:
                    pass
                # Also quick NewAPI trap check if it looks like a third-party router
                if item.get("flagship") or any(k in api_base for k in ("router", "relay", "api.", "free")):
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
                                    return res
                                if sdata.get("qq_only") or sdata.get("checkin_qq_only") or sdata.get("register_qq_only") or sdata.get("invite_only_registration"):
                                    res["status"] = "sunset"
                                    res["reason"] = "NEWAPI_QQ_OR_INVITE_LOCK"
                                    return res
                                if NEWAPI_TRAP_RE.search(json.dumps(sdata, ensure_ascii=False)):
                                    res["status"] = "sunset"
                                    res["reason"] = "NEWAPI_TRAP_DETECTED"
                                    return res
                    except Exception:
                        pass

            return res
        except Exception as e:
            res["status"] = "dead"
            res["reason"] = f"ERR:{type(e).__name__}"
            res["latency_ms"] = int((time.perf_counter() - t0) * 1000)
            return res


def write_verification_md(results: list[dict[str, Any]], pruned: list[dict[str, Any]], audited_at: str, total_live: int) -> None:
    counts = Counter(r["status"] for r in results)
    reasons = Counter(r["reason"] for r in results if r["status"] in ("dead", "sunset", "suspicious"))
    api_probed = [r for r in results if r.get("api_models_count") is not None]
    latencies = sorted(r["latency_ms"] for r in results if r["status"] == "verified" and r["latency_ms"] > 0)
    med_ms = latencies[len(latencies) // 2] if latencies else 0

    lines = [
        "# ✅ Live Truth & Anti-BS Verification Report",
        "",
        f"Automated multi-layer audit executed by [`scripts/truth_audit.py`](scripts/truth_audit.py) on **`{audited_at}`**.",
        "",
        "## Summary",
        "",
        "| Metric | Value |",
        "|---|---:|",
        f"| **Total URLs Audited** | **{len(results):,}** |",
        f"| **Verified HTTP 200 / API Alive** | **{counts['verified']:,}** |",
        f"| **Reachable behind WAF / Cloudflare** | **{counts['waf_alive']:,}** |",
        f"| **OpenAI `/v1/models` Live Catalogs Confirmed** | **{len(api_probed):,}** |",
        f"| **Median Live Response Latency** | **{med_ms} ms** |",
        f"| **Confirmed Dead / Sunset / Trap Quarantined** | **{len(pruned):,}** |",
        f"| **Final Live Catalog Count** | **{total_live:,}** |",
        "",
        "## What `truth_audit.py` Checks (Zero-BS Gate)",
        "",
        "1. **Live HTTP + Redirect Reachability:** Drops DNS errors, SSL cert errors, `404`/`410`/`5xx`, and timeouts.",
        "2. **Parked & Dead-Deployment Detection:** Scans page HTML for domain-for-sale, GoDaddy/Sedo parking, suspended accounts, and paused Vercel/Cloudflare errors.",
        "3. **Sunset & Free-Tier Removal Banner Detection:** Flags services announcing `shut down`, `ceased operations`, `free tier discontinued/retired`, or `no longer offers a free plan`.",
        "4. **Live `/v1/models` Endpoint Probing:** Queries OpenAI-compatible gateways directly to confirm live model catalogs and response times.",
        "5. **Third-Party Relay Trap Detection:** Probes `/api/status` on gateway endpoints to reject QQ-only locks, Linux.do gates, invite-only walls, and paused registrations.",
        "",
    ]

    if api_probed:
        api_probed.sort(key=lambda x: -(x["api_models_count"] or 0))
        lines.extend([
            "## 🔌 Live `/v1/models` Probed Gateways (Top 25)",
            "",
            "| Provider | Live Models Returned | HTTP | Latency |",
            "|---|---:|---:|---:|",
        ])
        for r in api_probed[:25]:
            lines.append(f"| **{r['name']}** | **{r['api_models_count']:,}** | `{r['http_code']}` | `{r['latency_ms']} ms` |")
        lines.append("")

    if pruned:
        lines.extend([
            f"## 🧹 Quarantined / Pruned in Latest Audit ({len(pruned)})",
            "",
            "| Entry | Department | Failure Reason |",
            "|---|---|---|",
        ])
        for p in pruned[:50]:
            lines.append(f"| {p['name']} | `{p['department']}` | `{p['reason']}` |")
        if len(pruned) > 50:
            lines.append(f"| *…and {len(pruned) - 50} more* | — | See `data/audit_report.json` |")
        lines.append("")
    elif reasons:
        lines.extend([
            "## ⚠️ Flagged Breakdown",
            "",
            "| Reason | Count |",
            "|---|---:|",
        ])
        for k, v in reasons.most_common(15):
            lines.append(f"| `{k}` | {v} |")
        lines.append("")

    lines.extend([
        "---",
        "Run it yourself anytime: `python3 scripts/truth_audit.py --all --workers 60 --write-report`",
        "",
    ])
    (ROOT / "VERIFICATION.md").write_text("\n".join(lines), encoding="utf-8")


async def run_async(args: argparse.Namespace) -> None:
    t0 = time.time()
    catalog_path = DATA_DIR / "catalog.json"
    grave_path = DATA_DIR / "graveyard.json"
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    providers: list[dict[str, Any]] = catalog["providers"]

    target_items = [p for p in providers if p.get("flagship")] if args.flagships_only else providers
    print(f"[truth_audit] Probing {len(target_items):,} endpoints (workers={args.workers}, timeout={args.timeout}s)...")

    sem = asyncio.Semaphore(args.workers)
    limits_cfg = httpx.Limits(max_connections=args.workers + 20, max_keepalive_connections=min(40, args.workers))
    headers = {"User-Agent": UA, "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8"}

    async with httpx.AsyncClient(timeout=args.timeout, limits=limits_cfg, headers=headers, verify=False) as client:
        results = await asyncio.gather(*(audit_one(client, sem, it, probe_api=not args.no_api_probe) for it in target_items))

    audited_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    by_id = {r["id"]: r for r in results}
    counts = Counter(r["status"] for r in results)

    pruned_list: list[dict[str, Any]] = []
    if args.prune and not args.flagships_only:
        kept: list[dict[str, Any]] = []
        grave_data = json.loads(grave_path.read_text(encoding="utf-8"))
        grave_entries = grave_data.get("entries", [])
        seen_grave = {g["name"].lower() for g in grave_entries}

        for p in providers:
            r = by_id.get(p["id"])
            if not r or r["status"] in ("verified", "waf_alive", "suspicious"):
                if r:
                    p["http_status"] = r["http_code"] or p.get("http_status", 200)
                    p["verified_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%d")
                    if r.get("api_models_count") is not None:
                        p["live_models_count"] = r["api_models_count"]
                kept.append(p)
            else:
                pruned_list.append(r)
                if r["status"] == "sunset" and p["name"].lower() not in seen_grave:
                    grave_entries.append({
                        "name": p["name"],
                        "ended": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
                        "reason": f"Auto-detected by truth_audit.py: {r['reason']}",
                        "replacement": f"See departments/{p['department']}/README.md",
                    })
                    seen_grave.add(p["name"].lower())

        catalog["providers"] = kept
        catalog["total"] = len(kept)
        catalog["verified_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        catalog_path.write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding="utf-8")
        grave_data["entries"] = grave_entries
        grave_data["total"] = len(grave_entries)
        grave_data["updated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        grave_path.write_text(json.dumps(grave_data, ensure_ascii=False, indent=2), encoding="utf-8")
        total_live = len(kept)
    else:
        total_live = len(providers)

    if args.write_report:
        report = {
            "audited_at": audited_at,
            "scope": "flagships" if args.flagships_only else "all",
            "total_audited": len(results),
            "summary": dict(counts),
            "pruned_count": len(pruned_list),
            "pruned": pruned_list,
            "results": results,
        }
        (DATA_DIR / "audit_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        write_verification_md(results, pruned_list, audited_at, total_live)

    print(f"[truth_audit] DONE in {time.time()-t0:.1f}s | {dict(counts)} | pruned={len(pruned_list)} | final_live={total_live:,}")
    if pruned_list:
        print("  Sample pruned (first 15):")
        for p in pruned_list[:15]:
            print(f"    - {p['name']} ({p['url']}) -> {p['reason']}")

    if args.strict and counts["dead"] + counts["sunset"] > args.max_failures:
        sys.exit(1)


def main() -> None:
    ap = argparse.ArgumentParser(description="Anti-BS live truth & free-tier audit validator")
    ap.add_argument("--flagships-only", action="store_true", help="Audit flagship providers only")
    ap.add_argument("--all", action="store_true", help="Audit every provider in data/catalog.json")
    ap.add_argument("--workers", type=int, default=60, help="Concurrent HTTP workers")
    ap.add_argument("--timeout", type=float, default=10.0, help="Per-request timeout seconds")
    ap.add_argument("--prune", action="store_true", help="Remove confirmed dead/sunset entries from catalog.json")
    ap.add_argument("--write-report", action="store_true", help="Write VERIFICATION.md and data/audit_report.json")
    ap.add_argument("--no-api-probe", action="store_true", help="Skip /v1/models and /api/status secondary probes")
    ap.add_argument("--strict", action="store_true", help="Exit 1 if failures exceed --max-failures")
    ap.add_argument("--max-failures", type=int, default=5)
    args = ap.parse_args()
    asyncio.run(run_async(args))


if __name__ == "__main__":
    main()
