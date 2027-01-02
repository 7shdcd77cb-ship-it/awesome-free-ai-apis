# 📡 Public 24h Live Status — Real Inference, Uptime & TTFT

Updated automatically every hour by [`scripts/live_status.py`](scripts/live_status.py) ([`.github/workflows/live_status.yml`](.github/workflows/live_status.yml)). Last probe: **`2027-01-02 07:48 UTC`**.

> **Right now:** **`6 / 6` zero-key LLM chat gateways** answered a real streaming prompt (`200 OK` + non-empty completion) · **Median TTFT:** `900 ms` · **24h rolling success:** `100.0%` · **Flagship BYOK APIs reachable:** `7 / 9`.

## 1. Zero-Key LLM Chat Gateways (`auto/keyless` — Real Streaming Inference)

Every check sends a real `POST /chat/completions` (`stream=true`) with zero API keys. Ranked strictly by empirical **Reliability Score (0–100)** (`70%` 24h uptime + `20%` TTFT + `10%` tok/s; currently-down gateways capped at `45`).

| Status | Gateway | Model | 24h Uptime | Median TTFT | Avg tok/s | Reliability | Last Result |
|:---:|---|---|---:|---:|---:|:---:|---|
| 🟢 | **`Kilo AI Gateway`** (`kilo-ai-gateway`) | `upstage/solar-mini-4-5-free` | **100.0%** (1h) 🟩 | 1113 ms | 457.2 tok/s | **97** | `200 OK` (1210ms) |
| 🟢 | **`FreeAPIAI`** (`freeapiai`) | `free-ai` | **100.0%** (1h) 🟩 | 516 ms | 30.0 tok/s | **95** | `200 OK` (583ms) |
| 🟢 | **`APIsFreeLLM`** (`apisfreellm`) | `free-ai` | **100.0%** (1h) 🟩 | 892 ms | 23.0 tok/s | **92** | `200 OK` (979ms) |
| 🟢 | **`Free.ai API`** (`free-ai-api`) | `Qwen/Qwen3-30B-A3B-Instruct` | **100.0%** (1h) 🟩 | 908 ms | 25.1 tok/s | **92** | `200 OK` (988ms) |
| 🟢 | **`Vireonix`** (`vireonix`) | `auto` | **100.0%** (1h) 🟩 | 855 ms | 14.9 tok/s | **91** | `200 OK` (989ms) |
| 🟢 | **`FLM (flm.stonech.at)`** (`flm-stonechat`) | `auto` | **100.0%** (1h) 🟩 | 1723 ms | 30.6 tok/s | **90** | `200 OK` (2050ms) |

## 2. Flagship Free-Tier BYOK APIs (`GET /models` Liveness)

These require your own free API key (no card). `CATALOG_200` means `/models` returns a public JSON catalog; `AUTH_ALIVE_401` means the API endpoint is up and explicitly asks for your free key (never misrepresented as HTTP 200).

| Status | Provider | Endpoint Check | 24h Reachability | Latency | Live `/models` |
|:---:|---|---|---:|---:|---:|
| 🟢 | **`OpenRouter`** | `CATALOG_200` | **100.0%** (1h) | 100 ms | `491` |
| 🟢 | **`NVIDIA NIM (build.nvidia.com)`** | `CATALOG_200` | **100.0%** (1h) | 150 ms | `33` |
| 🟢 | **`SilvR AI`** | `CATALOG_200` | **100.0%** (1h) | 176 ms | `709` |
| 🟢 | **`Groq`** | `AUTH_ALIVE_401` | **100.0%** (1h) | 238 ms | — |
| 🟢 | **`Cohere`** | `AUTH_ALIVE_401` | **100.0%** (1h) | 262 ms | — |
| 🟢 | **`AIHubMix`** | `CATALOG_200` | **100.0%** (1h) | 276 ms | `622` |
| 🟢 | **`Z.AI (GLM API)`** | `AUTH_ALIVE_401` | **100.0%** (1h) | 289 ms | — |
| 🔴 | **`Cerebras Inference`** | `WAF_OR_FORBIDDEN_403` | **0.0%** (1h) | 223 ms | — |
| 🔴 | **`Google AI Studio (Gemini API)`** | `HTTP_404` | **0.0%** (1h) | 108 ms | — |

---

- Machine-readable JSON feed: [`docs/status.json`](docs/status.json) (loaded automatically by the [live website](https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/#status) and `iishkoRouter` empirical stability ranker).
- Run manually anytime: `python3 scripts/live_status.py`.
