# ✅ Live Truth, Keyless Honesty & Abuz-Score Report (v2.1)

Automated dual-layer audit executed by [`scripts/truth_audit.py`](scripts/truth_audit.py) on **`2027-01-02 11:06 UTC`**.

## Overall Audit Summary

| Metric | Value |
|---|---:|
| **Total Entries Audited** | **4,491** |
| **Verified Clean HTTP 2xx (`200`/`201`/`202`/`204`)** | **4,400** |
| **API Endpoint Alive, Auth/Method-Gated (`401`/`405`/`406`)** | **0** |
| **Behind Cloudflare / WAF 403 (Penalized in Score)** | **55** |
| **OpenAI `/v1/models` Live Catalogs Confirmed** | **107** |
| **Median Live Response Latency** | **772 ms** |
| **Abuz Grades (S / A / B / C)** | **36 S · 883 A · 3322 B · 204 C** |
| **Confirmed Dead / Sunset / Trap Pruned** | **33** |
| **Final Live Catalog Count** | **4,458** |

## Brutally Honest Keyless Breakdown (No Hype, Real Probes)

| Keyless Category | Exact Live Count | Meaning |
|---|---:|---|
| **Direct Hosted API -> `200 OK` (Zero Auth)** | **276** *(incl. **105** raw JSON)* | Responds `200 OK` immediately on `GET api_base` with zero headers/key |
| **Live Zero-Key LLM Chat Gateways in `iishkoRouter`** | **6** (`auto/keyless`) | Ready immediately inside `iishkoRouter v4.1` for OpenAI/Anthropic chat without a key |
| **Hosted REST Prefix (`400`/`404`/`405` on root, `200` docs)** | **286** | Valid REST base URL requiring an endpoint path, query param, or `POST` body |
| **Hosted Free Web Tools (no `api_base`, `200 OK`)** | **280** | Zero-signup browser/web tools returning clean `200 OK` |
| **Local / Self-Hosted OSS GitHub Repos** | **496** | Free open-source repos (`09-local-and-selfhosted-oss`), run locally with `$0` |
| **Flagged `403` / WAF Protected** | **27** | Explicitly penalized in `Abuz Score` and excluded from `TOP-FOR-ABUZ.md` |
| **Caught `401` (Actually Requires Free Key)** | **0** | Auto-flagged so fake keyless listings never sneak into the top |

See **[TOP-FOR-ABUZ.md](TOP-FOR-ABUZ.md)** for the cleanest S-tier & A-tier leaderboard.

## Live `/v1/models` Catalogs Confirmed

| Provider | Live Models | Latency | Abuz Score | URL |
|---|---:|---:|:---:|---|
| **Lucidity Composite** | `1547` | 622 ms | **89 (S)** | https://composite.lucidity.sh/docs/features.html |
| **Opper AI** | `1213` | 3144 ms | **78 (A)** | https://opper.ai/ |
| **TrustedRouter (NY Token Exchange)** | `1110` | 544 ms | **79 (A)** | https://trustedrouter.com/ |
| **Requesty** | `843` | 337 ms | **93 (S)** | https://www.requesty.ai/ |
| **DropRouter** | `716` | 695 ms | **83 (A)** | https://droprouter.com/ |
| **SilvR AI** | `709` | 584 ms | **94 (S)** | https://silvrai.net/free |
| **AIHubMix** | `622` | 244 ms | **97 (S)** | https://aihubmix.com/ |
| **Hanzo AI** | `619` | 816 ms | **85 (A)** | https://hanzo.ai/ |
| **NanoGPT** | `604` | 662 ms | **85 (A)** | https://nano-gpt.com |
| **InferHub** | `594` | 5771 ms | **73 (B)** | https://inferhub.dev/ |
| **deRouter** | `573` | 462 ms | **92 (S)** | https://derouter.app/ |
| **Vercel AI Gateway** | `572` | 348 ms | **93 (S)** | https://vercel.com/ai-gateway |
| **OpenRouter** | `491` | 316 ms | **97 (S)** | https://openrouter.ai/ |
| **Kilo AI Gateway** | `485` | 774 ms | **94 (S)** | https://kilo.ai/ |
| **BlazeAPI** | `457` | 985 ms | **85 (A)** | https://blazeapi.org/ |
| **Quotum** | `446` | 637 ms | **85 (A)** | https://quotum.org/ |
| **LLMTR** | `438` | 1249 ms | **82 (A)** | https://llmtr.com/en/terms |
| **Waterfall** | `389` | 966 ms | **85 (A)** | https://getwaterfall.org/pricing |
| **Vaaya** | `343` | 583 ms | **85 (A)** | https://vaaya.ai/ |
| **GrexLabs** | `304` | 491 ms | **93 (S)** | https://www.grexlabs.in/ |
| **OhMyGPT** | `279` | 1428 ms | **86 (A)** | https://www.ohmygpt.com/models |
| **InferDex** | `276` | 791 ms | **89 (S)** | https://inferdex.dev/docs |
| **Routeway** | `189` | 284 ms | **93 (S)** | https://routeway.ai/ |
| **EURI by Euron** | `182` | 845 ms | **89 (S)** | https://docs.euri.ai/ |
| **MegaNova AI** | `167` | 918 ms | **90 (S)** | https://meganova.ai/ |
| **BazaarLink** | `150` | 1092 ms | **90 (S)** | https://bazaarlink.ai/ |
| **Inpherio** | `150` | 1332 ms | **82 (A)** | https://inpherio.co.uk/ |
| **Kiosapi.id** | `130` | 1145 ms | **85 (A)** | https://kiosapi.id/pricing |
| **BlockRun** | `126` | 232 ms | **97 (S)** | https://blockrun.ai/free |
| **NavyAI** | `117` | 515 ms | **85 (A)** | https://api.navy/ |
| **Meldport** | `114` | 1251 ms | **87 (A)** | https://meldport.com/free-models |
| **NovAI** | `114` | 1921 ms | **82 (A)** | https://aiapi-pro.com/free |
| **Runcrate (free inference)** | `113` | 868 ms | **85 (A)** | https://www.runcrate.ai/inference/free |
| **ModelScope API-Inference (Alibaba)** | `112` | 1326 ms | **77 (A)** | https://www.modelscope.cn/ |
| **SmarToken** | `105` | 585 ms | **79 (A)** | https://thesmartoken.com/campaign |
| **FlyRouter** | `94` | 1557 ms | **86 (A)** | https://flyrouter.ai/ |
| **Nodule AI Gateway (@lltokenizer_bot)** | `91` | 2122 ms | **74 (B)** | https://nodule-provider.store/ |
| **Standard Compute** | `83` | 850 ms | **79 (A)** | https://standardcompute.com/ |
| **LLM7.io** | `75` | 326 ms | **92 (S)** | https://llm7.io/ |
| **Sybil** | `74` | 735 ms | **79 (A)** | https://sybil.com/ |
| **Openference** | `72` | 385 ms | **82 (A)** | https://openference.com/ |
| **AssemblyAI LLM Gateway** | `67` | 1247 ms | **82 (A)** | https://www.assemblyai.com/docs/llm-gateway/overview |
| **UTIM.DEV** | `66` | 493 ms | **93 (S)** | https://utim.dev/ |
| **SayGM AI** | `65` | 1164 ms | **85 (A)** | https://saygm.com |
| **PiRouter** | `63` | 4617 ms | **78 (A)** | https://pirouter.ai/ |
| **BeatAPI** | `62` | 583 ms | **85 (A)** | https://beatapi.io/ |
| **OpenKodo** | `59` | 675 ms | **79 (A)** | https://openkodo.ai/ |
| **Featherless AI** | `50` | 610 ms | **85 (A)** | https://featherless.ai |
| **SlashModel** | `49` | 1179 ms | **81 (A)** | https://slashmodel.com/ |
| **Impact Relay** | `48` | 925 ms | **81 (A)** | https://impact-relay.com/ |
| **Aqua API** | `45` | 803 ms | **88 (S)** | https://aquadevs.com/plan |
| **Plugsky** | `44` | 1427 ms | **80 (A)** | https://plugsky.com/ |
| **Chutes AI** | `42` | 819 ms | **88 (S)** | https://chutes.ai |
| **FreeModel.in** | `35` | 1281 ms | **89 (S)** | https://freemodel.in/pricing |
| **NVIDIA NIM (build.nvidia.com)** | `33` | 445 ms | **81 (A)** | https://build.nvidia.com/ |
| **OVHcloud AI Endpoints** | `33` | 1361 ms | **85 (A)** | https://endpoints.ai.cloud.ovh.net/ |
| **NRP-Nautilus Managed LLMs** | `26` | 395 ms | **74 (B)** | https://nrp.ai/documentation/userdocs/ai/llm-managed/ |
| **Fikra API (Kenya)** | `26` | 1000 ms | **92 (S)** | https://fikraapi.co.ke/free-llm-api |
| **AI Horde (OpenAI-compatible front)** | `24` | 1016 ms | **83 (A)** | https://aihorde.net/ |
| **Opus Proxy (AbhiBots)** | `24` | 1998 ms | **89 (S)** | https://opus.abhibots.com/ |
| **Twigpine OpenGateway** | `23` | 608 ms | **87 (A)** | https://twigpine.com/opengateway/docs |
| **Norefuse** | `22` | 1151 ms | **77 (A)** | https://norefuse.org/ |
| **APIShare** | `21` | 1749 ms | **80 (A)** | https://apishare.cc/ |
| **deeprelay** | `20` | 329 ms | **80 (A)** | https://deeprelay.ai/ |
| **SmartRouterAI** | `18` | 1389 ms | **78 (A)** | https://smartrouterai.com/ |
| **Regolo.ai** | `17` | 1135 ms | **82 (A)** | https://regolo.ai/ |
| **System Duo (vLLM Semantic Router)** | `14` | 507 ms | **92 (S)** | https://app.vllm-sr.ai/ |
| **FreeModel.dev** | `14` | 1029 ms | **84 (A)** | https://freemodel.dev/ |
| **Free.ai API** | `14` | 1113 ms | **92 (S)** | https://free.ai/ |
| **FreeAIapikey** | `14` | 1953 ms | **84 (A)** | https://freeaiapikey.com/ |
| **Bee Heossi** | `13` | 602 ms | **83 (A)** | https://bee.heossi.com/pricing |
| **Router9** | `13` | 1327 ms | **84 (A)** | https://router9.com/pricing |
| **Mancer** | `12` | 773 ms | **83 (A)** | https://mancer.tech/ |
| **nokeep** | `11` | 475 ms | **80 (A)** | https://nokeep.ai/ |
| **BF16** | `11` | 663 ms | **77 (A)** | https://bf16.ai/ |
| **GPU Flow Token Factory** | `11` | 1359 ms | **62 (B)** | https://gpuflow.ai/en/pricing |
| **TokenForge** | `11` | 2082 ms | **85 (A)** | https://tokenforge.ai.studio/ |
| **Kitani** | `10` | 629 ms | **83 (A)** | https://kitani.ai/ |
| **UncensoredLabs** | `10` | 951 ms | **77 (A)** | https://uncensoredlabs.dev/ |
| **Munito AI** | `10` | 1290 ms | **74 (B)** | https://docs.munito.ai/pricing |

## Quarantined to Graveyard (33 Dead / Sunset / Trap Entries)

| Provider | Department | Reason | URL |
|---|---|---|---|
| AssayLayer AI Detector & Provenance API | `01-llm-inference` | `ERR:ConnectError` | https://assaylayer.com/pricing |
| Atelier AI | `04-multimodal-media` | `HTTP_403_BLOCKED` | https://atelieraistudios.com/ |
| Cleveland Museum of Art Open Access API | `08-public-data-osint-finance` | `TIMEOUT` | https://openaccess-api.clevelandart.org/ |
| Extracta.ai Document Extraction API | `02-parsing-scraping-search` | `HTTP_403_BLOCKED` | https://www.extracta.ai/ |
| Friendly Captcha | `07-backend-data-infra` | `ERR:RemoteProtocolError` | https://friendlycaptcha.com/ |
| Hubris Free Models Gateway | `01-llm-inference` | `TIMEOUT` | https://hubris.pro/docs/concepts/free-models |
| ip-api.com | `02-parsing-scraping-search` | `TIMEOUT` | https://ip-api.com/docs |
| Jdenticon | `04-multimodal-media` | `HTTP_403_BLOCKED` | https://jdenticon.com/ |
| nafnaf.ai | `05-compute-vps-sandboxes` | `ERR:ConnectError` | https://nafnaf.ai/ |
| NSF ACCESS (ACCESS-CI) | `05-compute-vps-sandboxes` | `HTTP_403_BLOCKED` | https://access-ci.org/ |
| Open Tree of Life API v3 | `08-public-data-osint-finance` | `TIMEOUT` | https://tree.opentreeoflife.org/about/open-tree-of-life |
| OpenMoji Open-Source Emoji Catalog API | `02-parsing-scraping-search` | `HTTP_403_BLOCKED` | https://openmoji.org/ |
| OQMD (Open Quantum Materials Database) REST API | `08-public-data-osint-finance` | `TIMEOUT` | https://oqmd.org/ |
| Prototype Fund Germany | `06-cloud-credits-and-grants` | `HTTP_403_BLOCKED` | https://www.prototypefund.de/en/ |
| SearchIQ | `07-backend-data-infra` | `HTTP_403_BLOCKED` | https://searchiq.com/pricing/ |
| Speechma | `04-multimodal-media` | `HTTP_429_BLOCKED` | https://speechma.com/ |
| Airtop | `02-parsing-scraping-search` | `HTTP_404` | https://www.airtop.ai/pricing |
| Catbox.moe File Host API | `05-compute-vps-sandboxes` | `TIMEOUT` | https://catbox.moe/ |
| ChadGPT / Chad API | `01-llm-inference` | `TIMEOUT` | https://chadgpt.ru/ |
| GenAPI | `04-multimodal-media` | `TIMEOUT` | https://gen-api.ru/ |
| GoGPT | `01-llm-inference` | `TIMEOUT` | https://gogpt.ru/ |
| Immers.Cloud | `05-compute-vps-sandboxes` | `TIMEOUT` | https://en.immers.cloud/ |
| Kakao Developers (Kanana / Vision / Local) | `01-llm-inference` | `TIMEOUT` | https://developers.kakao.com/ |
| paste.rs | `05-compute-vps-sandboxes` | `TIMEOUT` | https://paste.rs/ |
| PGS AI (Phoenix Grove) | `01-llm-inference` | `HTTP_451` | https://api.pgsgrove.com/plan |
| Polza AI | `01-llm-inference` | `TIMEOUT` | https://polza.ai/ |
| Selectel AI / Token Factory | `01-llm-inference` | `TIMEOUT` | https://selectel.ru/services/ai-ml/ |
| Språkbanken Text (Sparv v3 API) | `01-llm-inference` | `ERR:ConnectError` | https://ws.spraakbanken.gu.se/docs/sparv |
| Stockmark (Stockmark-2 100B) | `01-llm-inference` | `TIMEOUT` | https://stockmark.co.jp/ |
| VK Cloud AI Space & Cloud Voice | `04-multimodal-media` | `TIMEOUT` | https://cloud.vk.ru/cloud-voice/ |
| India API (api.dharun.dev) | `07-backend-data-infra` | `HTTP_502` | https://api.dharun.dev/ |
| Vectorpea | `04-multimodal-media` | `HTTP_521` | https://www.vectorpea.com/ |
| Litterbox (1 GB Temporary File Upload API) | `07-backend-data-infra` | `TIMEOUT` | https://litterbox.catbox.moe/ |
