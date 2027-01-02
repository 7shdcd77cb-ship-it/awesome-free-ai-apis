#!/usr/bin/env python3
"""Schema, link-integrity, URL-cleanliness, and zero-leak hygiene validator.

Usage:
    python3 scripts/validate.py
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import parse_qsl, urlparse

ROOT = Path(__file__).resolve().parent.parent

FORBIDDEN_URL_PARAMS = {"aff", "ref", "referral", "utm_source", "utm_medium", "utm_campaign", "via", "invite"}
LEAK_PATTERNS = [
    r"t\.me/c/\d+",
    r"\bkeen_[a-z0-9_]{10,}",
    r"TELEGRAM_BOT_TOKEN\s*=",
    r"\b\d{8,10}:AA[A-Za-z0-9_-]{33}\b",  # a Telegram bot token
]
# Private names and addresses must not be listed here, because this file is public. Put them, one regex per line,
# into the PRIVATE_PATTERNS secret of the repository or into this git-ignored file.
PRIVATE_PATTERNS_FILE = ROOT / "scripts" / "private_patterns.txt"
RAW_ENUM = re.compile(r"^[a-z]+(?:_[a-z]+)+$")
# An entry that says about itself that the free tier is over
OBITUARY = re.compile(r"permanently retired|completely dead|do not recommend", re.I)
TIER_OVER = re.compile(r"free (?:tier|plan) (?:is |was )?(?:discontinued|dead|closed|ended)", re.I)  # in a caveat it may be about an older tier
ALLOWED_DEPARTMENTS = {
    "01-llm-inference",
    "02-parsing-scraping-search",
    "03-coding-agents-ide",
    "04-multimodal-media",
    "05-compute-vps-sandboxes",
    "06-cloud-credits-and-grants",
    "07-backend-data-infra",
    "08-public-data-osint-finance",
    "09-local-and-selfhosted-oss",
}


def main() -> None:
    errors: list[str] = []
    private = os.environ.get("PRIVATE_PATTERNS") or (PRIVATE_PATTERNS_FILE.read_text(encoding="utf-8") if PRIVATE_PATTERNS_FILE.exists() else "")
    patterns = {pat: f"pattern {pat!r}" for pat in LEAK_PATTERNS}
    for n, line in enumerate(private.splitlines(), 1):
        if line.strip():
            patterns[line.strip()] = f"private pattern #{n}"  # the text itself must not get into the CI log

    catalog_path = ROOT / "data/catalog.json"
    if not catalog_path.exists():
        print("FAIL: data/catalog.json missing")
        sys.exit(1)

    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    providers = catalog.get("providers", [])
    if not providers:
        errors.append("catalog.json has 0 providers")
    if catalog.get("total") != len(providers):
        errors.append(f"catalog.json says total={catalog.get('total')}, but lists {len(providers)} providers")

    grave = json.loads((ROOT / "data/graveyard.json").read_text(encoding="utf-8"))["entries"]
    buried = {i: g["name"] for g in grave for i in g.get("ids", [])}
    buried_names = {re.sub(r"\W", "", g["name"].lower()): g["name"] for g in grave}
    seen_urls: dict[tuple[str, str], str] = {}

    seen_ids: set[str] = set()
    for idx, p in enumerate(providers):
        pid = p.get("id", "")
        if not pid or pid in seen_ids:
            errors.append(f"Duplicate or empty id at index {idx}: {pid!r}")
        seen_ids.add(pid)
        if p.get("department") not in ALLOWED_DEPARTMENTS:
            errors.append(f"Unknown department for {pid}: {p.get('department')}")
        if not p.get("subcat"):
            errors.append(f"Missing subcat for {pid}")
        url = p.get("url", "")
        if not url.startswith(("http://", "https://")):
            errors.append(f"Invalid URL for {pid}: {url!r}")
        else:
            params = {k.lower() for k, _ in parse_qsl(urlparse(url).query)}
            bad_p = params & FORBIDDEN_URL_PARAMS
            if bad_p:
                errors.append(f"Affiliate/tracking query param {bad_p} in {pid}: {url}")
        grave_name = buried.get(pid) or buried_names.get(re.sub(r"\W", "", p.get("name", "").lower()))
        if grave_name:
            errors.append(f"{pid} is both in the catalog and in the graveyard ({grave_name}): remove one of them")
        if OBITUARY.search(f"{p.get('free_offer')} {p.get('caveat')}") or TIER_OVER.search(p.get("free_offer") or ""):
            errors.append(f"{pid} says itself that it is over: move it to data/graveyard.json")
        place = (url.lower().rstrip("/"), p.get("subcat", ""))
        if place in seen_urls:
            errors.append(f"{pid} repeats {seen_urls[place]}: same URL in the same section")
        seen_urls[place] = pid
        if not p.get("free_offer"):
            errors.append(f"Missing free_offer for {pid}")
        if RAW_ENUM.match(p.get("limits") or ""):
            errors.append(f"Internal code instead of text in limits of {pid}: {p['limits']}")

    md_files = list(ROOT.rglob("*.md"))
    link_re = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
    for md in md_files:
        text = md.read_text(encoding="utf-8")
        for pat, label in patterns.items():
            if re.search(pat, text, re.I):
                errors.append(f"Forbidden {label} found in {md.relative_to(ROOT)}")
        stripped = re.sub(r"```.*?```", "", text, flags=re.S)
        for m in link_re.finditer(stripped):
            target = m.group(1).strip().split()[0]
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            target_path = target.split("#")[0]
            if not target_path:
                continue
            resolved = (md.parent / target_path).resolve()
            if not resolved.exists():
                errors.append(f"Broken relative link in {md.relative_to(ROOT)}: {target}")

    for fpath in (
        list((ROOT / "data").rglob("*.json"))
        + list((ROOT / "scripts").glob("*.py"))
        + list((ROOT / "iishkorouter").glob("*.py"))
        + list((ROOT / "iishkorouter").glob("*.html"))
        + list((ROOT / "mcp_server").glob("*.py"))
        + list((ROOT / "docs").glob("*.html"))
        + [ROOT / "llms.txt", ROOT / ".mcp.json"]
    ):
        if not fpath.exists() or fpath.name == "validate.py":
            continue
        txt = fpath.read_text(encoding="utf-8", errors="ignore")
        for pat, label in patterns.items():
            if re.search(pat, txt, re.I):
                errors.append(f"Forbidden {label} found in {fpath.relative_to(ROOT)}")

    if errors:
        print(f"VALIDATION FAILED ({len(errors)} errors):")
        for e in errors[:40]:
            print("  -", e)
        sys.exit(1)

    print(f"VALIDATION PASSED: {len(providers):,} providers, {len(md_files)} markdown files, 0 broken links, 0 affiliate links, 0 leaks by {len(patterns)} patterns.")
    if not private:
        print("NOTE: PRIVATE_PATTERNS is not set, so private names were not looked for.")


if __name__ == "__main__":
    main()
