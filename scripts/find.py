#!/usr/bin/env python3
"""Instant zero-dependency CLI search across all 3,992+ live-verified APIs in data/catalog.json.

Examples:
    python3 scripts/find.py flux
    python3 scripts/find.py --dept 02 --keyless
    python3 scripts/find.py --anthropic
    python3 scripts/find.py --dept 04 --limit 30
    python3 scripts/find.py viktor --json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CATALOG_PATH = ROOT / "data/catalog.json"


def main() -> int:
    ap = argparse.ArgumentParser(description="Search 3,992+ live-verified free AI, Photo & Dev APIs")
    ap.add_argument("query", nargs="*", help="Keyword(s) to match across name, offer, models, URL & caveats")
    ap.add_argument("--dept", "-d", help="Department prefix or slug (e.g. 01, 02, 04, parsing, llm)")
    ap.add_argument("--keyless", "-k", action="store_true", help="Only zero-signup keyless endpoints ($0)")
    ap.add_argument("--no-card", action="store_true", help="Only no-credit-card providers")
    ap.add_argument("--anthropic", "-a", action="store_true", help="Only native Anthropic / Claude Code APIs")
    ap.add_argument("--openai", "-o", action="store_true", help="Only OpenAI-compatible /v1 endpoints")
    ap.add_argument("--flagship", "-f", action="store_true", help="Only hand-audited flagship providers")
    ap.add_argument("--tier", "-t", choices=["keyless", "permanent", "renewable", "trial", "grant", "oss"])
    ap.add_argument("--limit", "-n", type=int, default=25, help="Max results to display (default 25)")
    ap.add_argument("--json", action="store_true", help="Output raw JSON for scripts/agents")
    args = ap.parse_args()

    cat = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    items = cat["providers"]

    terms = [q.lower() for q in args.query]
    out = []
    for p in items:
        if args.dept and args.dept.lower() not in p.get("department", "").lower():
            continue
        if args.keyless and p.get("signup") != "no_account":
            continue
        if args.no_card and p.get("card_required", False):
            continue
        if args.anthropic and not p.get("anthropic_compatible"):
            continue
        if args.openai and not p.get("openai_compatible"):
            continue
        if args.flagship and not p.get("flagship"):
            continue
        if args.tier and p.get("tier") != args.tier:
            continue
        if terms:
            hay = " ".join([
                p.get("name", ""),
                p.get("free_offer", ""),
                p.get("free_offer_ru", ""),
                p.get("limits", ""),
                p.get("url", ""),
                p.get("api_base", ""),
                p.get("department", ""),
                p.get("subcat", ""),
                " ".join(p.get("models_sample") or []),
            ]).lower()
            if not all(t in hay for t in terms):
                continue
        out.append(p)

    if args.json:
        print(json.dumps(out[: args.limit], ensure_ascii=False, indent=2))
        return 0

    print(f"Found {len(out):,} / {len(items):,} live-verified APIs (showing top {min(len(out), args.limit)}):\n")
    for idx, p in enumerate(out[: args.limit], 1):
        tags = []
        if p.get("signup") == "no_account":
            tags.append("KEYLESS")
        if not p.get("card_required", False):
            tags.append("NO-CARD")
        if p.get("anthropic_compatible"):
            tags.append("CLAUDE-CODE")
        if p.get("flagship"):
            tags.append("★")
        tag_s = f" [{' · '.join(tags)}]" if tags else ""
        print(f"{idx:2d}. {p['name']}{tag_s}")
        print(f"    Dept:  {p['department']} / {p['subcat']}")
        print(f"    Free:  {p['free_offer']}")
        print(f"    URL:   {p['url']}" + (f"  |  API: {p['api_base']}" if p.get("api_base") else ""))
        if p.get("anthropic_base"):
            print(f"    Anth:  {p['anthropic_base']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
