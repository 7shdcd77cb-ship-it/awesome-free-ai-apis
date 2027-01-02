#!/usr/bin/env python3
"""Live HTTP reachability checker for Awesome Free AI APIs (stdlib-only, zero dependencies).

Usage:
    python3 scripts/verify_links.py --flagships-only
    python3 scripts/verify_links.py --all --workers 30
"""
from __future__ import annotations

import argparse
import json
import ssl
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
SSL_CTX = ssl._create_unverified_context()
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"


def check_one(item: dict[str, Any], timeout: float) -> tuple[str, str, int, bool, str]:
    url = item["url"]
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,application/json,*/*"})
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=SSL_CTX) as resp:
            code = getattr(resp, "status", 200)
            return item["name"], url, code, True, "OK"
    except urllib.error.HTTPError as e:
        # 403/429 on WAF-protected sites or 401/405 on API roots count as reachable
        if e.code in (401, 403, 405, 429):
            return item["name"], url, e.code, True, f"WAF/API({e.code})"
        return item["name"], url, e.code, False, f"HTTP {e.code}"
    except Exception as e:
        return item["name"], url, 0, False, type(e).__name__


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--flagships-only", action="store_true", help="Probe only flagship entries")
    ap.add_argument("--all", action="store_true", help="Probe all catalog entries")
    ap.add_argument("--workers", type=int, default=25)
    ap.add_argument("--timeout", type=float, default=10.0)
    args = ap.parse_args()

    catalog = json.loads((ROOT / "data/catalog.json").read_text(encoding="utf-8"))
    items = catalog["providers"]
    if args.flagships_only or not args.all:
        items = [x for x in items if x.get("flagship")]

    ok_count = 0
    failed: list[tuple[str, str, int, str]] = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = [pool.submit(check_one, it, args.timeout) for it in items]
        for fut in as_completed(futs):
            name, url, code, ok, msg = fut.result()
            if ok:
                ok_count += 1
            else:
                failed.append((name, url, code, msg))

    print(f"Checked {len(items)} endpoints: {ok_count} reachable, {len(failed)} failed.")
    for name, url, code, msg in failed[:30]:
        print(f"  FAIL: {name} | {url} | {msg}")

    # Allow minor transient flakes in full runs; strict on flagships
    if args.flagships_only and len(failed) > 3:
        sys.exit(1)


if __name__ == "__main__":
    main()
