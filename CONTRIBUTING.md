# Contributing to Awesome Free AI APIs

Thanks for helping keep the largest live-verified directory of free AI APIs, developer credits, sandboxes, and cloud tiers accurate!

## Inclusion Criteria

Before opening a Pull Request or Issue, verify your provider passes **all** checks:

1. **Genuine free tier or developer credits:** Permanent free tier, renewing daily/weekly/monthly allowance, keyless `$0` endpoint, substantial no-card trial credit, or open-source/startup/student grant. No pay-as-you-go-only or enterprise-sales-only listings.
2. **Actually accessible globally:** No silent server-side email whitelists blocking Gmail/standard emails, no closed invite-only walls, and no inaccessible regional-only chat bots required to register.
3. **Clean URL:** Direct official homepage, pricing, or docs URL — **no `?aff=`, `?ref=`, or affiliate tracking parameters**.
4. **Honest caveats:** Explicitly note if a credit card, phone verification, rate cap, watermark, prompt logging, or expiry window applies.
5. **Live HTTP check:** The URL must return an active, non-parked response today.

## How to Add or Update a Provider

1. Edit [`data/catalog.json`](data/catalog.json) (or [`data/graveyard.json`](data/graveyard.json) if a free tier ended).
2. Rebuild all Markdown docs, category tables, `README.md`, `README.ru.md`, and `llms.txt`:
   ```bash
   python3 scripts/build.py
   ```
3. Run the automated validator:
   ```bash
   python3 scripts/validate.py
   ```
4. Optionally test live reachability for your changed entry:
   ```bash
   python3 scripts/verify_links.py --flagships-only
   ```
5. Open a Pull Request describing what you verified and the date checked.

## Reporting Dead or Changed Free Tiers

If a provider removed its free tier, started requiring a credit card, or went offline, open an issue with the **Report dead / changed free tier** template and link to the updated pricing/changelog page so we can update the catalog or move it to [`changelog/graveyard.md`](changelog/graveyard.md).
