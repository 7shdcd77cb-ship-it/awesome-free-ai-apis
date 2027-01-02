#!/usr/bin/env python3
"""Auto-sync freshly verified discoveries from an upstream abuz parser into this repository.

Takes a JSON array of candidate hits, deduplicates against data/catalog.json,
runs the live anti-BS truth_audit probe on every new candidate, appends only
verified live hits into the proper department/subcat, rebuilds Markdown/JSON/banners,
runs validate.py, and optionally commits & pushes to GitHub (`--push`).

Usage:
    python3 scripts/sync_from_parser.py --input /tmp/new_hits.json --push
"""
from __future__ import annotations

import argparse
import asyncio
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

import httpx

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import truth_audit  # noqa: E402

DATA_DIR = ROOT / "data"
STRIP_PARAMS = {"aff", "ref", "referral", "utm_source", "utm_medium", "utm_campaign", "via", "invite", "code", "r", "erid"}
FORBIDDEN_RE = re.compile(r"t\.me/c/\d+|\bqq\b|qq\s*群|linux\.do|wechat|微信|erid=", re.I)
ARTICLE_PATH_RE = re.compile(r"/(?:blog|articles?|posts?|news|ai-tools|guides?|tutorials?|wiki)/", re.I)
ARTICLE_HOST_BLOCK = {"llmperks.com", "artificialintelligencetoolslist.com", "medium.com", "dev.to", "habr.com", "reddit.com", "news.ycombinator.com"}


def clean_provider_name(raw_name: str, url: str, host: str) -> str:
    if host == "github.com":
        m = re.search(r"github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)", url, re.I)
        if m:
            repo = m.group(1).split("/", 1)[1].removesuffix(".git")
            return repo[:50]
    s = re.sub(r"[\U00010000-\U0010ffff]+", "", (raw_name or "")).strip()
    # If raw title looks like a TG post sentence or pricing line, derive clean brand from host
    if len(s) > 48 or any(tok in s for tok in ("¥", "0.06×", "как собрать", "бесплатный api", "для ии:", "1:1 ")):
        base = host.split(".")[0] if "." in host else host
        return base.replace("-", " ").title()[:40] or host
    return (s or host)[:55]


def clean_url(url: str) -> str:
    url = (url or "").strip()
    if not url.startswith(("http://", "https://")):
        return ""
    p = urlparse(url)
    q = [(k, v) for k, v in parse_qsl(p.query) if k.lower() not in STRIP_PARAMS]
    return urlunparse((p.scheme, p.netloc, p.path or "/", p.params, urlencode(q), ""))


def host_of(url: str) -> str:
    h = urlparse(url).netloc.lower().split(":")[0]
    return h[4:] if h.startswith("www.") else h


def apex_of(h: str) -> str:
    p = h.split(".")
    if len(p) >= 3 and p[-2] in ("co", "com", "org", "net", "gov", "edu", "ac"):
        return ".".join(p[-3:])
    return ".".join(p[-2:]) if len(p) >= 2 else h


def classify(item: dict[str, Any]) -> tuple[str, str]:
    blob = f"{item.get('title','')} {item.get('name','')} {item.get('free_offer','')} {item.get('summary','')} {item.get('url','')}".lower()

    def about(words: str) -> bool:  # whole words: "ide" must not match "video", nor "cli" match "client"
        return bool(re.search(rf"\b(?:{words})s?\b", blob))

    if "github.com/" in blob and about(r"open-source|oss|self-host(?:ed)?|proxy|router|scraper|mcp"):
        return "09-local-and-selfhosted-oss", "oss-gateways-and-tools"
    if about(r"scrap(?:e|er|ing)|crawl(?:er|ing)?|serp|web search|ocr|pdf|parser|proxy|proxies|whois"):
        return "02-parsing-scraping-search", "scrapers-and-headless"
    if about(r"sandbox(?:es)?|microvm|vm|vps|gpu|container|hosting"):
        return "05-compute-vps-sandboxes", "agent-sandboxes-microvms"
    if about(r"ide|cli|coding|coworker|agent|code review|copilot"):
        return "03-coding-agents-ide", "app-builders-and-review"
    if about(r"tts|stt|text to speech|voice|audio|image|flux|video|avatar|3d"):
        return "04-multimodal-media", "image-and-vision"
    if about(r"grant|startup|student|fellowship") or any(k in blob for k in ("$1,000", "$10,000", "$20,000")):
        return "06-cloud-credits-and-grants", "startup-oss-research-grants"
    if about(r"database|postgres|redis|vector (?:db|database|store|search)|email|auth|mcp|observability"):
        return "07-backend-data-infra", "monitoring-mcp-and-utils"
    return "01-llm-inference", "renewable-and-gateways"


async def probe_candidates(cands: list[dict[str, Any]]) -> list[dict[str, Any]]:
    sem = asyncio.Semaphore(20)
    headers = {"User-Agent": truth_audit.UA, "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8"}
    async with httpx.AsyncClient(timeout=10.0, headers=headers, verify=True) as client:
        res = await asyncio.gather(*(truth_audit.audit_one(client, sem, c, probe_api=True) for c in cands))
    out = []
    for c, r in zip(cands, res):
        if r["status"] in ("verified", "waf_alive"):
            c["http_status"] = r["http_code"] or 200
            if r.get("api_models_count") is not None:
                c["live_models_count"] = r["api_models_count"]
            out.append(c)
        else:
            print(f"  [sync] REJECTED by truth_audit: {c['name']} ({c['url']}) -> {r['status']} ({r['reason']})")
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="Auto-sync verified parser discoveries into awesome-free-ai-apis")
    ap.add_argument("--input", required=True, help="Path to JSON array of candidate hits")
    ap.add_argument("--push", action="store_true", help="Commit and push to origin main if new verified entries were added")
    ap.add_argument("--dry-run", action="store_true", help="Audit without modifying catalog.json")
    args = ap.parse_args()

    raw_hits = json.loads(Path(args.input).read_text(encoding="utf-8"))
    if isinstance(raw_hits, dict):
        raw_hits = raw_hits.get("items") or raw_hits.get("winners") or []
    if not raw_hits:
        print("[sync] 0 incoming items.")
        return 0

    cat_path = DATA_DIR / "catalog.json"
    catalog = json.loads(cat_path.read_text(encoding="utf-8"))
    providers: list[dict[str, Any]] = catalog["providers"]

    seen_apex = {apex_of(host_of(p["url"])) for p in providers if host_of(p["url"]) != "github.com"}
    seen_gh = set()
    for p in providers:
        if host_of(p["url"]) == "github.com":
            m = re.search(r"github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)", p["url"], re.I)
            if m:
                seen_gh.add(m.group(1).lower().removesuffix(".git"))
    used_ids = {p["id"] for p in providers}
    buried = {re.sub(r"\W", "", g["name"].lower()) for g in json.loads((DATA_DIR / "graveyard.json").read_text(encoding="utf-8"))["entries"]}

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    candidates: list[dict[str, Any]] = []
    for h in raw_hits:
        url = clean_url(h.get("url") or "")
        if not url:
            continue
        host = host_of(url)
        ap_dom = apex_of(host)
        if ap_dom in ARTICLE_HOST_BLOCK or (host != "github.com" and ARTICLE_PATH_RE.search(urlparse(url).path)):
            print(f"  [sync] SKIP article/directory URL: {url}")
            continue
        if host == "github.com":
            m = re.search(r"github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)", url, re.I)
            if not m:
                continue
            rslug = m.group(1).lower().removesuffix(".git")
            if rslug in seen_gh:
                continue
            seen_gh.add(rslug)
        else:
            if not ap_dom or ap_dom in seen_apex:
                continue
            seen_apex.add(ap_dom)

        name = clean_provider_name(str(h.get("name") or h.get("title") or host), url, host)
        offer = str(h.get("free_offer") or h.get("summary") or h.get("details") or f"Free AI / developer tier on {host}").strip()[:220]
        if FORBIDDEN_RE.search(f"{name} {offer} {url}"):
            continue
        if re.sub(r"\W", "", name.lower()) in buried:
            print(f"  [sync] SKIP, it is in the graveyard: {name}")
            continue
        dept, subcat = classify(h)
        base_id = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:60] or "provider"
        uid = base_id
        n = 2
        while uid in used_ids:
            uid = f"{base_id}-{n}"
            n += 1
        used_ids.add(uid)
        candidates.append({
            "id": uid,
            "name": name,
            "department": h.get("department") or dept,
            "subcat": h.get("subcat") or subcat,
            "tier": h.get("tier") or "renewable",
            "url": url,
            "api_base": str(h.get("api_base") or "").strip(),
            "anthropic_base": str(h.get("anthropic_base") or "").strip(),
            "free_offer": offer,
            "free_offer_ru": str(h.get("free_offer_ru") or "").strip()[:220],
            "limits": str(h.get("limits") or "See official dashboard").strip()[:180],
            "signup": h.get("signup") or "email",
            "card_required": bool(h.get("card_required", False)),
            "openai_compatible": bool(h.get("openai_compatible", False)) or ("/v1" in str(h.get("api_base") or "")),
            "anthropic_compatible": bool(h.get("anthropic_compatible", False)) or bool(h.get("anthropic_base")),
            "models_sample": h.get("models") or h.get("models_sample") or [],
            "caveat": str(h.get("caveat") or "Verify current free limits on provider site.").strip()[:180],
            "flagship": False,
            "priority": 88,
            "http_status": 200,
            "verified_at": today,
        })

    if not candidates:
        print("[sync] 0 brand-new unseen candidates after deduplication.")
        return 0

    verified = asyncio.run(probe_candidates(candidates))
    print(f"[sync] Passed live truth_audit: {len(verified)}/{len(candidates)} new entries.")
    if not verified or args.dry_run:
        return 0

    providers.extend(verified)
    catalog["providers"] = providers
    catalog["total"] = len(providers)
    catalog["verified_at"] = today
    cat_path.write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding="utf-8")

    # Rebuild, regenerate banners, validate
    for cmd in (
        [sys.executable, str(ROOT / "scripts/build.py")],
        [sys.executable, str(ROOT / "scripts/banner.py")],
        [sys.executable, str(ROOT / "scripts/validate.py")],
    ):
        subprocess.run(cmd, cwd=ROOT, check=True)

    if args.push:
        names = ", ".join(v["name"] for v in verified[:5])
        suffix = f" (+{len(verified) - 5} more)" if len(verified) > 5 else ""
        msg = f"chore(auto-sync): add {len(verified)} verified free APIs ({names}{suffix})"
        subprocess.run(["git", "add", "-A"], cwd=ROOT, check=True)
        subprocess.run(["git", "commit", "-m", msg], cwd=ROOT, check=True)
        res = subprocess.run(["git", "push", "origin", "main"], cwd=ROOT, capture_output=True, text=True)
        if res.returncode == 0:
            print(f"[sync] PUSHED {len(verified)} new entries to GitHub main!")
        else:
            print(f"[sync] Committed locally; git push deferred ({res.stderr.strip()[:160]})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
