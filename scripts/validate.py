#!/usr/bin/env python3
"""Schema, link-integrity, URL-cleanliness, and zero-leak hygiene validator.

Usage:
    python3 scripts/validate.py
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from urllib.parse import parse_qsl, urlparse

ROOT = Path(__file__).resolve().parent.parent

FORBIDDEN_URL_PARAMS = {"aff", "ref", "referral", "utm_source", "utm_medium", "utm_campaign", "via", "invite"}
FORBIDDEN_TEXT_PATTERNS = [
    r"t\.me/c/\d+",
    r"gothbreach",
    r"\bkeen_[a-z0-9_]{10,}",
    r"213\.193\.245\.29",
    r"31\.77\.251\.132",
    r"TELEGRAM_BOT_TOKEN\s*=",
    r"mailcatch",
    r"iishko\.dpdns\.org",
]
ALLOWED_CATEGORIES = {
    "llm_apis", "coding_agents", "nocard_trials", "cloud_grants", "scrapers_search",
    "audio_speech", "image_gen", "video_gen", "sandboxes", "vps_hosting",
    "proxies", "dev_utils", "datasets_dirs", "oss_local",
}


def main() -> None:
    errors: list[str] = []

    catalog_path = ROOT / "data/catalog.json"
    if not catalog_path.exists():
        print("FAIL: data/catalog.json missing")
        sys.exit(1)

    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    providers = catalog.get("providers", [])
    if not providers:
        errors.append("catalog.json has 0 providers")

    seen_ids: set[str] = set()
    for idx, p in enumerate(providers):
        pid = p.get("id", "")
        if not pid or pid in seen_ids:
            errors.append(f"Duplicate or empty id at index {idx}: {pid!r}")
        seen_ids.add(pid)
        if p.get("category") not in ALLOWED_CATEGORIES:
            errors.append(f"Unknown category for {pid}: {p.get('category')}")
        url = p.get("url", "")
        if not url.startswith(("http://", "https://")):
            errors.append(f"Invalid URL for {pid}: {url!r}")
        else:
            params = {k.lower() for k, _ in parse_qsl(urlparse(url).query)}
            bad_p = params & FORBIDDEN_URL_PARAMS
            if bad_p:
                errors.append(f"Affiliate/tracking query param {bad_p} in {pid}: {url}")
        if not p.get("free_offer"):
            errors.append(f"Missing free_offer for {pid}")

    # Validate internal markdown links across all .md files
    md_files = list(ROOT.rglob("*.md"))
    link_re = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
    for md in md_files:
        text = md.read_text(encoding="utf-8")
        # Hygiene scan
        for pat in FORBIDDEN_TEXT_PATTERNS:
            if re.search(pat, text, re.I):
                errors.append(f"Forbidden pattern {pat!r} found in {md.relative_to(ROOT)}")
        # Strip fenced code blocks before checking links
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

    # Also hygiene-scan data/, scripts/, examples/, llms.txt
    for fpath in list((ROOT / "data").glob("*")) + list((ROOT / "scripts").glob("*.py")) + [ROOT / "llms.txt"]:
        if not fpath.exists() or fpath.name == "validate.py":
            continue
        txt = fpath.read_text(encoding="utf-8", errors="ignore")
        for pat in FORBIDDEN_TEXT_PATTERNS:
            if re.search(pat, txt, re.I):
                errors.append(f"Forbidden pattern {pat!r} found in {fpath.relative_to(ROOT)}")

    if errors:
        print(f"VALIDATION FAILED ({len(errors)} errors):")
        for e in errors[:40]:
            print("  -", e)
        sys.exit(1)

    print(f"VALIDATION PASSED: {len(providers):,} providers, {len(md_files)} markdown files, 0 broken links, 0 affiliate/hygiene leaks.")


if __name__ == "__main__":
    main()
