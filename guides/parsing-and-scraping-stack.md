# Free Web Parsing, Scraping, Search & Data Extraction Stack ($0)

A practical playbook for building web scrapers, AI search pipelines, RAG document parsers, social monitors, and OSINT enrichment workflows at **$0/month**.

## The 5-Layer $0 Parsing Architecture

| Layer | What You Need | Best Verified Free Stack |
|---|---|---|
| **1. Keyless Web-to-Markdown & Search** | Turn URLs into clean LLM text or search the live web with zero signup | `r.jina.ai/<url>` (Jina Reader), `api.context.dev/v1/search`, `hn.algolia.com`, `api.fxtwitter.com`, `public.api.bsky.app` |
| **2. High-Volume AI Search & SERP** | Real-time web search JSON & grounding for agents | **Keenable** (100K searches/mo), **Serper.dev** (2,500 Google SERPs), **Tavily** (1,000/mo), **Exa** ($10/mo), **Linkup** ($20/mo), **Parallel** ($5/mo) |
| **3. Anti-Bot Scraping & Headless Browsers** | JS-rendered SPAs, Cloudflare bypass, screenshots & crawling | **ScrapingAnt** (10K credits/mo), **Apify** ($5/mo), **ZenRows**, **Scrape.do** (1K/mo), **Firecrawl**, **Browserless / Browserbase / Steel** |
| **4. PDF, Tables & Complex OCR** | Extract clean Markdown/JSON from scanned PDFs, invoices & charts | **Unstructured** ($150 no card), **Reducto** ($150 no card), **LlamaParse**, **OCR.space**, or local **Docling / Marker / MinerU / MarkItDown** |
| **5. Social, News, Jobs, Geo & Proxies** | Monitor Reddit, X, Bluesky, remote jobs, DNS/WHOIS & rotate IPs | **Monid** (200–300/day free social), **Weir** (2K/mo X API), **GDELT**, **Webshare** (10 free proxies), **Oxylabs** (5 free DC proxies), **crt.sh**, **Open-Meteo**, **DefiLlama** |

## Smart Routing Rules (Never Waste Free Credits)

1. **Always try direct HTTP + clean extraction first** (`httpx` + `trafilatura` / `beautifulsoup4` / `curl_cffi` or self-hosted **Crawl4AI** / **Scrapling** / **Camoufox**).
2. **Use keyless public APIs before spending paid/credit tiers:**
   - Single X/Twitter post? Call `https://api.fxtwitter.com/{user}/status/{id}` instead of burning X API credits.
   - Hacker News search? Call `https://hn.algolia.com/api/v1/search?query=...` (10,000 req/hr keyless).
   - Historical webpage snapshot? Call Wayback CDX API (`web.archive.org/cdx/search/cdx`).
   - Exchange rates / weather / crypto / geocoding? Call **Frankfurter**, **Open-Meteo**, **DefiLlama**, **DEX Screener**, or **Nominatim** (always set a descriptive `User-Agent`).
3. **Escalate to cloud anti-bot scrapers ONLY on HTTP 403 / JS-wall failures:** route `403` / empty DOM pages automatically to ScrapingAnt / Firecrawl / ZenRows / Apify.
4. **Run self-hosted OSS parsers on free VPS/local:** browse [`departments/09-local-and-selfhosted-oss/oss-gateways-and-tools.md`](../departments/09-local-and-selfhosted-oss/oss-gateways-and-tools.md) for **Crawl4AI**, **Scrapling**, **Camoufox**, **Patchright**, **Docling**, **Marker**, **RSSHub**, and **SearXNG**.

## Runnable Starter Script

See [`examples/python/free_web_scraper.py`](../examples/python/free_web_scraper.py) for a drop-in multi-tier `$0` scraper & keyless data fetcher (direct fetch -> Jina Reader fallback -> keyless HN Algolia + FxTwitter + DefiLlama examples).
