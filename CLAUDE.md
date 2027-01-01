# CLAUDE.md — Agent Instructions for Awesome Free AI APIs

This repository is the machine-readable & human-readable index of live-verified free AI APIs, gateways, coding agents, sandboxes, scrapers, media APIs, free VPS/GPU tiers, and startup/OSS grants curated by **иишко (@AlStack)**.

## Key Files

- `data/catalog.json` — single source of truth for every verified provider, department, subcat, tier, base URL, limits, signup requirement, and caveat.
- `data/catalog.csv` — flat CSV export of the full catalog for spreadsheets and data pipelines.
- `data/by_department/*.json` — per-department JSON slices for focused agent retrieval.
- `data/graveyard.json` — confirmed ended, nerfed, or blocked free tiers with live replacements.
- `llms.txt` — compact LLM-friendly index of all 9 departments and top flagship providers.
- `scripts/build.py` — deterministically regenerates `README.md`, `README.ru.md`, `departments/<01..09>/*.md`, `providers/*.md`, `changelog/graveyard.md`, `data/by_department/*.json`, `data/catalog.csv`, and `llms.txt` from `data/*.json`.
- `scripts/validate.py` — verifies JSON schema, unique IDs, clean URLs (no affiliate params), valid internal Markdown links, and zero secret/private/third-party leaks.
- `scripts/verify_links.py` — live HTTP liveness checker (`--flagships-only` or full catalog).
- `scripts/banner.py` — regenerates `assets/banner-dark.png`, `assets/banner-light.png`, and `assets/social-preview.png` from live counts in `data/catalog.json`.

## Rules for Automated Edits

1. Never hand-edit generated Markdown files (`README.md`, `README.ru.md`, `departments/**/*.md`, `providers/*.md`, `changelog/graveyard.md`, `llms.txt`) without updating `data/catalog.json` or `scripts/build.py` and running `python3 scripts/build.py`.
2. Always run `python3 scripts/validate.py` before committing.
3. Never add affiliate query parameters (`?aff=`, `?ref=`, `?utm_*`) to URLs.
4. Keep `caveat` honest and specific (card required, phone verification, rate cap, expiry, logging, or region restrictions).
