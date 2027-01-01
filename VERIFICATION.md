# ✅ Live Truth & Anti-BS Verification Report

Automated multi-layer audit executed by [`scripts/truth_audit.py`](scripts/truth_audit.py) on **`2027-01-01 11:10 UTC`**.

## Summary

| Metric | Value |
|---|---:|
| **Total URLs Audited** | **4,019** |
| **Verified HTTP 200 / API Alive** | **3,634** |
| **Reachable behind WAF / Cloudflare** | **355** |
| **OpenAI `/v1/models` Live Catalogs Confirmed** | **79** |
| **Median Live Response Latency** | **3703 ms** |
| **Confirmed Dead / Sunset / Trap Quarantined** | **27** |
| **Final Live Catalog Count** | **3,992** |

## What `truth_audit.py` Checks (Zero-BS Gate)

1. **Live HTTP + Redirect Reachability:** Drops DNS errors, SSL cert errors, `404`/`410`/`5xx`, and timeouts.
2. **Parked & Dead-Deployment Detection:** Scans page HTML for domain-for-sale, GoDaddy/Sedo parking, suspended accounts, and paused Vercel/Cloudflare errors.
3. **Sunset & Free-Tier Removal Banner Detection:** Flags services announcing `shut down`, `ceased operations`, `free tier discontinued/retired`, or `no longer offers a free plan`.
4. **Live `/v1/models` Endpoint Probing:** Queries OpenAI-compatible gateways directly to confirm live model catalogs and response times.
5. **Third-Party Relay Trap Detection:** Probes `/api/status` on gateway endpoints to reject QQ-only locks, Linux.do gates, invite-only walls, and paused registrations.

## 🔌 Live `/v1/models` Probed Gateways (Top 25)

| Provider | Live Models Returned | HTTP | Latency |
|---|---:|---:|---:|
| **Opper AI** | **1,215** | `200` | `3680 ms` |
| **TrustedRouter (NY Token Exchange)** | **1,108** | `200` | `3111 ms` |
| **Requesty** | **843** | `200` | `1940 ms` |
| **SilvR AI** | **708** | `200` | `2349 ms` |
| **AIHubMix** | **622** | `200` | `234 ms` |
| **Hanzo AI** | **617** | `200` | `4443 ms` |
| **InferHub** | **592** | `200` | `11675 ms` |
| **deRouter** | **572** | `403` | `2186 ms` |
| **Vercel AI Gateway** | **571** | `200` | `2557 ms` |
| **OpenRouter** | **489** | `200` | `2536 ms` |
| **Kilo AI Gateway** | **482** | `200` | `3019 ms` |
| **BlazeAPI** | **457** | `200` | `2020 ms` |
| **Quotum** | **446** | `200` | `3255 ms` |
| **LLMTR** | **439** | `200` | `3855 ms` |
| **Waterfall** | **387** | `200` | `7653 ms` |
| **Hubris Free Models Gateway** | **374** | `200` | `2686 ms` |
| **InferDex** | **316** | `200` | `3454 ms` |
| **GrexLabs** | **304** | `200` | `2473 ms` |
| **Routeway** | **191** | `403` | `2171 ms` |
| **MegaNova AI** | **167** | `200` | `4493 ms` |
| **Inpherio** | **163** | `200` | `4828 ms` |
| **BazaarLink** | **150** | `200` | `956 ms` |
| **NavyAI** | **117** | `403` | `3994 ms` |
| **NovAI** | **114** | `200` | `9385 ms` |
| **Runcrate (free inference)** | **113** | `403` | `3801 ms` |

## 🧹 Quarantined / Pruned in Latest Audit (27)

| Entry | Department | Failure Reason |
|---|---|---|
| Banque de France Webstat Open Data API | `08-public-data-osint-finance` | `ERR:ConnectError` |
| BfS ODL-Info German Federal Gamma Radiation API | `08-public-data-osint-finance` | `HTTP_403_BLOCKED` |
| bioRxiv & medRxiv Preprint API | `08-public-data-osint-finance` | `TIMEOUT` |
| Boundless API | `01-llm-inference` | `ERR:ConnectError` |
| Codeberg (Forgejo) Public Git Forge REST API | `08-public-data-osint-finance` | `HTTP_403_BLOCKED` |
| Crystallography Open Database (COD) REST API | `08-public-data-osint-finance` | `ERR:RemoteProtocolError` |
| Energy-Charts European Power & Spot Price API (Fraunhofer ISE) | `08-public-data-osint-finance` | `TIMEOUT` |
| FCC Area & Census Block Geographic API | `08-public-data-osint-finance` | `TIMEOUT` |
| FRED Economic Data API (St. Louis Fed) | `08-public-data-osint-finance` | `TIMEOUT` |
| FreeToGame Free-to-Play Games Catalog API | `08-public-data-osint-finance` | `TIMEOUT` |
| GamerPower Free Game Giveaways & Deals API | `08-public-data-osint-finance` | `TIMEOUT` |
| localhost.run | `02-parsing-scraping-search` | `ERR:ConnectError` |
| Microsoft Azure for Students | `06-cloud-credits-and-grants` | `TIMEOUT` |
| OpenGraph.io | `02-parsing-scraping-search` | `ERR:ConnectError` |
| Porkbun Domain Pricing, Availability & DNS API v3 | `02-parsing-scraping-search` | `parked_or_dead_page (HTTP 200)` |
| Space-Track.org Official US Space Force SATCAT & GP API | `08-public-data-osint-finance` | `parked_or_dead_page (HTTP 200)` |
| Unsplash API | `04-multimodal-media` | `HTTP_403_BLOCKED` |
| VideoSDK | `04-multimodal-media` | `ERR:ConnectError` |
| Wikidata SPARQL API | `02-parsing-scraping-search` | `HTTP_403_BLOCKED` |
| Wikimedia Commons API | `04-multimodal-media` | `HTTP_403_BLOCKED` |
| Wikimedia REST & Feed API | `02-parsing-scraping-search` | `HTTP_403_BLOCKED` |
| Wikimedia REST & Wikipedia API | `08-public-data-osint-finance` | `HTTP_403_BLOCKED` |
| Wikimedia REST API | `02-parsing-scraping-search` | `HTTP_403_BLOCKED` |
| Azure AI Document Intelligence (F0) | `02-parsing-scraping-search` | `TIMEOUT` |
| Azure AI Vision | `04-multimodal-media` | `TIMEOUT` |
| Microsoft Azure Free Services (Functions & Container Apps) | `05-compute-vps-sandboxes` | `TIMEOUT` |
| Ensembl Genomics REST API | `07-backend-data-infra` | `TIMEOUT` |

---
Run it yourself anytime: `python3 scripts/truth_audit.py --all --workers 60 --write-report`
