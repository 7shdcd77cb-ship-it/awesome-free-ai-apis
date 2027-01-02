# 📡 Public 24h Live Status — Real Inference, Uptime & TTFT

Updated automatically every hour by [`scripts/live_status.py`](scripts/live_status.py) ([`.github/workflows/live_status.yml`](.github/workflows/live_status.yml)). Last probe: **`2027-01-02 15:20 UTC`**.

> **Right now:** **`6 / 6` zero-key LLM chat gateways** answered a real streaming prompt (`200 OK` + non-empty completion) · **Median TTFT:** `1575 ms` · **24h rolling success:** `100.0%` · **Flagship BYOK APIs reachable:** `9 / 9`.

## 1. Zero-Key LLM Chat Gateways (`auto/keyless` — Real Streaming Inference)

Every check sends a real `POST /chat/completions` (`stream=true`) with zero API keys. Ranked strictly by empirical **Reliability Score (0–100)** (`70%` 24h uptime + `20%` TTFT + `10%` tok/s; currently-down gateways capped at `45`).

| Status | Gateway | Model | Probes OK, last 24h | Median TTFT | Avg tok/s | Reliability | Last Result |
|:---:|---|---|---:|---:|---:|:---:|---|
| 🟢 | **`Kilo AI Gateway`** (`kilo-ai-gateway`) | `upstage/solar-mini-4-5-free` | **100.0%** of 2 🟩🟩 | 1199 ms | 245.9 tok/s | **97** | `200 OK` (1295ms) |
| 🟢 | **`FreeAPIAI`** (`freeapiai`) | `free-ai` | **100.0%** of 2 🟩🟩 | 649 ms | 19.9 tok/s | **92** | `200 OK` (986ms) |
| 🟢 | **`Vireonix`** (`vireonix`) | `auto` | **100.0%** of 2 🟩🟩 | 909 ms | 12.3 tok/s | **90** | `200 OK` (1169ms) |
| 🟢 | **`APIsFreeLLM`** (`apisfreellm`) | `free-ai` | **100.0%** of 2 🟩🟩 | 1378 ms | 21.6 tok/s | **90** | `200 OK` (1963ms) |
| 🟢 | **`FLM (flm.stonech.at)`** (`flm-stonechat`) | `auto` | **100.0%** of 2 🟩🟩 | 2230 ms | 33.5 tok/s | **89** | `200 OK` (3011ms) |
| 🟢 | **`Free.ai API`** (`free-ai-api`) | `Qwen/Qwen3-30B-A3B-Instruct` | **100.0%** of 2 🟩🟩 | 2686 ms | 13.3 tok/s | **84** | `200 OK` (5766ms) |

## 2. Flagship Free-Tier BYOK APIs (Probed Without a Key)

These require your own free API key (no card). `CATALOG_200` means `/models` returns a public JSON catalog; `AUTH_ALIVE_…` means the API is up and asks for a key. Whether the free tier still works can only be seen with a key.

| Status | Provider | Endpoint Check | Probes OK, last 24h | Latency | Live `/models` |
|:---:|---|---|---:|---:|---:|
| 🟢 | **`OpenRouter`** | `CATALOG_200` | **100.0%** of 2 | 101 ms | `491` |
| 🟢 | **`NVIDIA NIM (build.nvidia.com)`** | `CATALOG_200` | **100.0%** of 2 | 142 ms | `33` |
| 🟢 | **`Groq`** | `AUTH_ALIVE_401` | **100.0%** of 2 | 194 ms | — |
| 🟢 | **`AIHubMix`** | `CATALOG_200` | **100.0%** of 2 | 249 ms | `622` |
| 🟢 | **`Cohere`** | `AUTH_ALIVE_401` | **100.0%** of 2 | 262 ms | — |
| 🟢 | **`SilvR AI`** | `CATALOG_200` | **100.0%** of 2 | 268 ms | `709` |
| 🟢 | **`Z.AI (GLM API)`** | `AUTH_ALIVE_401` | **100.0%** of 2 | 435 ms | — |
| 🟢 | **`Google AI Studio (Gemini API)`** | `AUTH_ALIVE_400` | **50.0%** of 2 | 12 ms | — |
| 🟢 | **`Cerebras Inference`** | `AUTH_ALIVE_401` | **50.0%** of 2 | 31 ms | — |

---

- Machine-readable JSON feed: [`docs/status.json`](docs/status.json) (loaded automatically by the [live website](https://7shdcd77cb-ship-it.github.io/awesome-free-ai-apis/#status) and `iishkoRouter` empirical stability ranker).
- Run manually anytime: `python3 scripts/live_status.py`.
