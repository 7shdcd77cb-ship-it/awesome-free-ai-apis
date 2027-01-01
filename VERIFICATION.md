# ✅ Live Truth & Anti-BS Verification Report

Automated multi-layer audit executed by [`scripts/truth_audit.py`](scripts/truth_audit.py) on **`2027-01-01 10:24 UTC`**.

## Summary

| Metric | Value |
|---|---:|
| **Total URLs Audited** | **3,745** |
| **Verified HTTP 200 / API Alive** | **3,355** |
| **Reachable behind WAF / Cloudflare** | **381** |
| **OpenAI `/v1/models` Live Catalogs Confirmed** | **77** |
| **Median Live Response Latency** | **3628 ms** |
| **Confirmed Dead / Sunset / Trap Quarantined** | **0** |
| **Final Live Catalog Count** | **3,745** |

## What `truth_audit.py` Checks (Zero-BS Gate)

1. **Live HTTP + Redirect Reachability:** Drops DNS errors, SSL cert errors, `404`/`410`/`5xx`, and timeouts.
2. **Parked & Dead-Deployment Detection:** Scans page HTML for domain-for-sale, GoDaddy/Sedo parking, suspended accounts, and paused Vercel/Cloudflare errors.
3. **Sunset & Free-Tier Removal Banner Detection:** Flags services announcing `shut down`, `ceased operations`, `free tier discontinued/retired`, or `no longer offers a free plan`.
4. **Live `/v1/models` Endpoint Probing:** Queries OpenAI-compatible gateways directly to confirm live model catalogs and response times.
5. **Third-Party Relay Trap Detection:** Probes `/api/status` on gateway endpoints to reject QQ-only locks, Linux.do gates, invite-only walls, and paused registrations.

## 🔌 Live `/v1/models` Probed Gateways (Top 25)

| Provider | Live Models Returned | HTTP | Latency |
|---|---:|---:|---:|
| **Opper AI** | **1,215** | `200` | `3876 ms` |
| **TrustedRouter (NY Token Exchange)** | **1,108** | `200` | `3035 ms` |
| **Requesty** | **843** | `403` | `2759 ms` |
| **SilvR AI** | **708** | `200` | `3563 ms` |
| **AIHubMix** | **622** | `200` | `277 ms` |
| **Hanzo AI** | **617** | `200` | `4599 ms` |
| **InferHub** | **601** | `200` | `3930 ms` |
| **deRouter** | **572** | `403` | `2676 ms` |
| **OpenRouter** | **489** | `200` | `3018 ms` |
| **BlazeAPI** | **457** | `200` | `2641 ms` |
| **Quotum** | **446** | `200` | `3021 ms` |
| **LLMTR** | **439** | `200` | `4103 ms` |
| **Waterfall** | **387** | `200` | `7760 ms` |
| **Hubris Free Models Gateway** | **374** | `200` | `3181 ms` |
| **InferDex** | **316** | `200` | `3912 ms` |
| **GrexLabs** | **304** | `200` | `2218 ms` |
| **Routeway** | **191** | `403` | `3401 ms` |
| **MegaNova AI** | **167** | `200` | `4976 ms` |
| **Inpherio** | **163** | `200` | `4717 ms` |
| **BazaarLink** | **150** | `200` | `975 ms` |
| **NavyAI** | **117** | `403` | `3104 ms` |
| **NovAI** | **114** | `200` | `8771 ms` |
| **Meldport** | **113** | `200` | `2891 ms` |
| **Runcrate (free inference)** | **113** | `403` | `4292 ms` |
| **ModelScope API-Inference (Alibaba)** | **112** | `200` | `5202 ms` |

## ⚠️ Flagged Breakdown

| Reason | Count |
|---|---:|
| `TIMEOUT` | 5 |
| `HTTP_400` | 2 |
| `HTTP_406` | 1 |
| `ERR:ConnectError` | 1 |

---
Run it yourself anytime: `python3 scripts/truth_audit.py --all --workers 60 --write-report`
