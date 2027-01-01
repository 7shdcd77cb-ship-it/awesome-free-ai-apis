# FAQ

### Are all entries really verified?
Yes. Every URL in `data/catalog.json` was checked via live HTTP verification on the date shown in the top badge (`2027-01-01`). Dead domains, parked pages, 404s, pay-as-you-go-only bluffs, and inaccessible third-party relays are filtered out or moved to [`changelog/graveyard.md`](../changelog/graveyard.md).

### Why are some third-party Chinese NewAPI relays missing?
We strictly exclude relays that require QQ accounts, Linux.do trust levels, invite codes, or silent server-side email whitelists that reject Gmail and standard developer domains. Only globally accessible services belong in the live catalog.

### Why did a provider return HTTP 429 or 403?
- **HTTP 429:** You hit the free-tier RPM/TPM/RPD cap. Pair 3–5 providers using [`examples/python/failover_router.py`](../examples/python/failover_router.py).
- **HTTP 403 from a VPS/datacenter IP:** Some Cloudflare-fronted gateways block datacenter IP ranges on anonymous/keyless calls (e.g. GrexLabs keyless mode). Register a free API key on the site or call from a standard residential IP.

### How can AI agents query this repo programmatically?
Read [`llms.txt`](../llms.txt) for a compact overview, or parse [`data/catalog.json`](../data/catalog.json) / [`data/catalog.csv`](../data/catalog.csv) directly.

### Where can I get daily alerts for newly discovered free AI APIs?
Follow **[иишко (@AlStack)](https://t.me/AlStack)** on Telegram, join the **[Community Chat](https://t.me/+h3Su0z0zl-M3NWNi)**, or try **[@iishkoai](https://t.me/iishkoai)**.
