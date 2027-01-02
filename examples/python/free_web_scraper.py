#!/usr/bin/env python3
"""Zero-cost multi-tier web parser & keyless public data demo (stdlib only).

Demonstrates:
  1. Direct HTTP fetch with clean text extraction + automatic fallback to Jina Reader (r.jina.ai)
  2. Keyless Hacker News Algolia search (10,000 req/hr, no key)
  3. Keyless Frankfurter ECB FX rates (commercial-friendly, no key)

Usage:
    python3 examples/python/free_web_scraper.py https://example.com
    python3 examples/python/free_web_scraper.py --hn "free ai api"
    python3 examples/python/free_web_scraper.py --fx USD EUR
"""
from __future__ import annotations

import json
import re
import sys
import urllib.parse
import urllib.request

UA = "AwesomeFreeAIAPIs-ParserDemo/1.0 (+https://github.com/7shdcd77cb-ship-it/awesome-free-ai-apis)"


def http_get(url: str, timeout: float = 12.0) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,application/json,*/*"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read(250_000).decode("utf-8", "ignore")


def scrape_markdown(target_url: str) -> str:
    """Try Jina Reader keyless markdown first, fall back to direct lightweight HTML strip."""
    try:
        md = http_get(f"https://r.jina.ai/{target_url}", timeout=12.0)
        if md and len(md.strip()) > 80 and "401" not in md[:40]:
            return md[:2000]
    except Exception:
        pass
    html = http_get(target_url, timeout=12.0)
    html = re.sub(r"<(script|style|noscript)[^>]*>.*?</\1>", " ", html, flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", " ", html)
    return " ".join(text.split())[:2000]


def search_hn(query: str, limit: int = 5) -> list[dict]:
    q = urllib.parse.urlencode({"query": query, "hitsPerPage": limit})
    data = json.loads(http_get(f"https://hn.algolia.com/api/v1/search?{q}"))
    return [{"title": h.get("title"), "url": h.get("url") or f"https://news.ycombinator.com/item?id={h.get('objectID')}", "points": h.get("points")} for h in data.get("hits", [])]


def fx_rate(base: str = "USD", target: str = "EUR") -> dict:
    q = urllib.parse.urlencode({"base": base.upper(), "symbols": target.upper()})
    return json.loads(http_get(f"https://api.frankfurter.dev/v1/latest?{q}"))


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args or args[0] == "--hn":
        q = " ".join(args[1:]) if len(args) > 1 else "open source llm"
        print(json.dumps(search_hn(q), indent=2, ensure_ascii=False))
    elif args[0] == "--fx":
        b = args[1] if len(args) > 1 else "USD"
        t = args[2] if len(args) > 2 else "EUR"
        print(json.dumps(fx_rate(b, t), indent=2))
    else:
        print(scrape_markdown(args[0]))
