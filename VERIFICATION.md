# ✅ Live Truth, Keyless Honesty & Abuz-Score Report (v2.1)

Automated dual-layer audit executed by [`scripts/truth_audit.py`](scripts/truth_audit.py) on **`2027-01-01 12:29 UTC`**.

## Overall Audit Summary

| Metric | Value |
|---|---:|
| **Total Entries Audited** | **4,457** |
| **Verified Clean HTTP 2xx (`200`/`201`/`202`/`204`)** | **4,047** |
| **API Endpoint Alive, Auth/Method-Gated (`401`/`405`/`406`)** | **0** |
| **Behind Cloudflare / WAF 403 (Penalized in Score)** | **401** |
| **OpenAI `/v1/models` Live Catalogs Confirmed** | **105** |
| **Median Live Response Latency** | **2674 ms** |
| **Abuz Grades (S / A / B / C)** | **15 S · 284 A · 2870 B · 1005 C** |
| **Confirmed Dead / Sunset / Trap Pruned** | **6** |
| **Final Live Catalog Count** | **4,491** |

## Brutally Honest Keyless Breakdown (No Hype, Real Probes)

| Keyless Category | Exact Live Count | Meaning |
|---|---:|---|
| **Direct Hosted API -> `200 OK` (Zero Auth)** | **281** *(incl. **107** raw JSON)* | Responds `200 OK` immediately on `GET api_base` with zero headers/key |
| **Live Zero-Key LLM Chat Gateways in `iishkoRouter`** | **6** (`auto/keyless`) | Ready immediately inside `iishkoRouter v4.1` for OpenAI/Anthropic chat without a key |
| **Hosted REST Prefix (`400`/`404`/`405` on root, `200` docs)** | **293** | Valid REST base URL requiring an endpoint path, query param, or `POST` body |
| **Hosted Free Web Tools (no `api_base`, `200 OK`)** | **263** | Zero-signup browser/web tools returning clean `200 OK` |
| **Local / Self-Hosted OSS GitHub Repos** | **496** | Free open-source repos (`09-local-and-selfhosted-oss`), run locally with `$0` |
| **Flagged `403` / WAF Protected** | **52** | Explicitly penalized in `Abuz Score` and excluded from `TOP-FOR-ABUZ.md` |
| **Caught `401` (Actually Requires Free Key)** | **9** | Auto-flagged so fake keyless listings never sneak into the top |

See **[TOP-FOR-ABUZ.md](TOP-FOR-ABUZ.md)** for the cleanest S-tier & A-tier leaderboard.

## Live `/v1/models` Catalogs Confirmed

| Provider | Live Models | Latency | Abuz Score | URL |
|---|---:|---:|:---:|---|
| **Lucidity Composite** | `1542` | 2196 ms | **86 (A)** | https://composite.lucidity.sh/docs/features.html |
| **Opper AI** | `1215` | 2930 ms | **78 (A)** | https://opper.ai/ |
| **TrustedRouter (NY Token Exchange)** | `1108` | 2325 ms | **76 (A)** | https://trustedrouter.com/ |
| **Requesty** | `843` | 1221 ms | **87 (A)** | https://www.requesty.ai/ |
| **DropRouter** | `718` | 893 ms | **83 (A)** | https://droprouter.com/ |
| **SilvR AI** | `708` | 1790 ms | **91 (S)** | https://silvrai.net/free |
| **AIHubMix** | `622` | 563 ms | **94 (S)** | https://aihubmix.com/ |
| **Hanzo AI** | `617` | 3471 ms | **78 (A)** | https://hanzo.ai/ |
| **InferHub** | `593` | 2251 ms | **82 (A)** | https://inferhub.dev/ |
| **deRouter** | `572` | 1705 ms | **86 (A)** | https://derouter.app/ |
| **Vercel AI Gateway** | `571` | 1738 ms | **87 (A)** | https://vercel.com/ai-gateway |
| **OpenRouter** | `489` | 1431 ms | **91 (S)** | https://openrouter.ai/ |
| **Kilo AI Gateway** | `482` | 1884 ms | **91 (S)** | https://kilo.ai/ |
| **BlazeAPI** | `457` | 1537 ms | **82 (A)** | https://blazeapi.org/ |
| **Quotum** | `446` | 2164 ms | **82 (A)** | https://quotum.org/ |
| **LLMTR** | `439` | 3108 ms | **78 (A)** | https://llmtr.com/en/terms |
| **Waterfall** | `387` | 6386 ms | **73 (B)** | https://getwaterfall.org/pricing |
| **Hubris Free Models Gateway** | `374` | 1797 ms | **82 (A)** | https://hubris.pro/docs/concepts/free-models |
| **InferDex** | `316` | 2118 ms | **86 (A)** | https://inferdex.dev/docs |
| **GrexLabs** | `304` | 1925 ms | **87 (A)** | https://www.grexlabs.in/ |
| **OhMyGPT** | `279` | 5776 ms | **77 (A)** | https://www.ohmygpt.com/models |
| **Routeway** | `191` | 1234 ms | **87 (A)** | https://routeway.ai/ |
| **EURI by Euron** | `182` | 1047 ms | **89 (S)** | https://docs.euri.ai/ |
| **MegaNova AI** | `167` | 3251 ms | **83 (A)** | https://meganova.ai/ |
| **BazaarLink** | `150` | 533 ms | **90 (S)** | https://bazaarlink.ai/ |
| **Inpherio** | `149` | 2984 ms | **78 (A)** | https://inpherio.co.uk/ |
| **Kiosapi.id** | `129` | 3883 ms | **78 (A)** | https://kiosapi.id/pricing |
| **BlockRun** | `126` | 504 ms | **94 (S)** | https://blockrun.ai/free |
| **NavyAI** | `117` | 2725 ms | **78 (A)** | https://api.navy/ |
| **NovAI** | `114` | 7901 ms | **73 (B)** | https://aiapi-pro.com/free |
| **Runcrate (free inference)** | `113` | 3144 ms | **78 (A)** | https://www.runcrate.ai/inference/free |
| **ModelScope API-Inference (Alibaba)** | `112` | 2546 ms | **73 (B)** | https://www.modelscope.cn/ |
| **Meldport** | `110` | 1631 ms | **87 (A)** | https://meldport.com/free-models |
| **SmarToken** | `105` | 1635 ms | **76 (A)** | https://thesmartoken.com/campaign |
| **Qiniu Cloud AI Inference** | `100` | 4921 ms | **65 (B)** | https://www.qiniu.com/ai/models |
| **FlyRouter** | `93` | 4516 ms | **77 (A)** | https://flyrouter.ai/ |
| **Nodule AI Gateway (@lltokenizer_bot)** | `91` | 1420 ms | **74 (B)** | https://nodule-provider.store/ |
| **Standard Compute** | `83` | 2519 ms | **72 (B)** | https://standardcompute.com/ |
| **LLM7.io** | `75` | 2139 ms | **86 (A)** | https://llm7.io/ |
| **Sybil** | `74` | 2425 ms | **76 (A)** | https://sybil.com/ |
| **Openference** | `72` | 2472 ms | **76 (A)** | https://openference.com/ |
| **UTIM.DEV** | `69` | 1520 ms | **87 (A)** | https://utim.dev/ |
| **AssemblyAI LLM Gateway** | `67` | 2333 ms | **82 (A)** | https://www.assemblyai.com/docs/llm-gateway/overview |
| **PiRouter** | `63` | 5346 ms | **78 (A)** | https://pirouter.ai/ |
| **BeatAPI** | `62` | 3168 ms | **78 (A)** | https://beatapi.io/ |
| **OpenKodo** | `59` | 2109 ms | **76 (A)** | https://openkodo.ai/ |
| **SlashModel** | `49` | 3842 ms | **74 (B)** | https://slashmodel.com/ |
| **Impact Relay** | `48` | 544 ms | **81 (A)** | https://impact-relay.com/ |
| **Aqua API** | `45` | 998 ms | **88 (S)** | https://aquadevs.com/plan |
| **Plugsky** | `44` | 3107 ms | **76 (A)** | https://plugsky.com/ |
| **FreeModel.in** | `34` | 2238 ms | **89 (S)** | https://freemodel.in/pricing |
| **NVIDIA NIM (build.nvidia.com)** | `33` | 1466 ms | **75 (A)** | https://build.nvidia.com/ |
| **OVHcloud AI Endpoints** | `33` | 2958 ms | **81 (A)** | https://endpoints.ai.cloud.ovh.net/ |
| **deeprelay** | `31` | 2415 ms | **74 (B)** | https://deeprelay.ai/ |
| **Fikra API (Kenya)** | `26` | 1861 ms | **89 (S)** | https://fikraapi.co.ke/free-llm-api |
| **NRP-Nautilus Managed LLMs** | `26` | 2504 ms | **64 (B)** | https://nrp.ai/documentation/userdocs/ai/llm-managed/ |
| **AI Horde (OpenAI-compatible front)** | `24` | 3777 ms | **76 (A)** | https://aihorde.net/ |
| **Opus Proxy (AbhiBots)** | `24` | 3825 ms | **85 (A)** | https://opus.abhibots.com/ |
| **Twigpine OpenGateway** | `23` | 2579 ms | **80 (A)** | https://twigpine.com/opengateway/docs |
| **Norefuse** | `22` | 2740 ms | **70 (B)** | https://norefuse.org/ |
| **APIShare** | `21` | 1758 ms | **80 (A)** | https://apishare.cc/ |
| **SmartRouterAI** | `18` | 1580 ms | **78 (A)** | https://smartrouterai.com/ |
| **Regolo.ai** | `17` | 1125 ms | **82 (A)** | https://regolo.ai/ |
| **FreeAIapikey** | `14` | 1184 ms | **87 (A)** | https://freeaiapikey.com/ |
| **System Duo (vLLM Semantic Router)** | `14` | 1269 ms | **89 (S)** | https://app.vllm-sr.ai/ |
| **Free.ai API** | `14` | 2388 ms | **89 (S)** | https://free.ai/ |
| **FreeModel.dev** | `14` | 3712 ms | **77 (A)** | https://freemodel.dev/ |
| **Bee Heossi** | `13` | 2275 ms | **80 (A)** | https://bee.heossi.com/pricing |
| **Router9** | `13` | 5337 ms | **75 (A)** | https://router9.com/pricing |
| **Mancer** | `12` | 3578 ms | **76 (A)** | https://mancer.tech/ |
| **nokeep** | `11` | 2196 ms | **74 (B)** | https://nokeep.ai/ |
| **GPU Flow Token Factory** | `11` | 3301 ms | **58 (C)** | https://gpuflow.ai/en/pricing |
| **BF16** | `11` | 3513 ms | **70 (B)** | https://bf16.ai/ |
| **TokenForge** | `11` | 5943 ms | **76 (A)** | https://tokenforge.ai.studio/ |
| **Kitani** | `10` | 1902 ms | **80 (A)** | https://kitani.ai/ |
| **Munito AI** | `10` | 2898 ms | **70 (B)** | https://docs.munito.ai/pricing |
| **UncensoredLabs** | `10` | 3570 ms | **70 (B)** | https://uncensoredlabs.dev/ |
| **EKOAHAM Cloud** | `9` | 7448 ms | **79 (A)** | https://ekoaham.com/pricing |
| **Coarena** | `8` | 1831 ms | **84 (A)** | https://coarena.ai/docs |
| **Mixlayer** | `7` | 3300 ms | **76 (A)** | https://docs.mixlayer.com/credits-and-limits |

## Quarantined to Graveyard (6 Dead / Sunset / Trap Entries)

| Provider | Department | Reason | URL |
|---|---|---|---|
| AceCloud GPU & Cloud Trial | `06-cloud-credits-and-grants` | `ERR:ConnectError` | https://www.acecloud.ai/ |
| Forward Email | `07-backend-data-infra` | `TIMEOUT` | https://forwardemail.net/en |
| FreeDNS.my | `07-backend-data-infra` | `HTTP_523` | https://freedns.my/ |
| TimeAPI.io | `08-public-data-osint-finance` | `HTTP_502` | https://timeapi.io/ |
| T-Bank Dev Portal (T-Tech AI Ecosystem) | `05-compute-vps-sandboxes` | `TIMEOUT` | https://developer.tbank.ru/ |
| Unsplash API | `04-multimodal-media` | `HTTP_403_BLOCKED` | https://unsplash.com/developers |
