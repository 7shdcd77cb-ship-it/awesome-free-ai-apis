# Local & Self-Hosted AI Engines, Gateways & Routers

When you want **zero rate limits, zero cloud logs, and $0/token forever**, run open-weight models locally or deploy your own self-hosted multi-provider router.

## 1. Run LLMs Locally (OpenAI-Compatible on `localhost`)

| Tool | Best For | Default Local API | Link |
|---|---|---|---|
| **Ollama** | Easiest 1-command CLI & model manager | `http://localhost:11434/v1` | [ollama.com](https://ollama.com/) |
| **LM Studio** | Desktop GUI + GGUF/MLX downloader + local server | `http://localhost:1234/v1` | [lmstudio.ai](https://lmstudio.ai/) |
| **llama.cpp** | Maximum CPU/GPU speed, `llama-server`, quantized GGUF | `http://localhost:8080/v1` | [github.com/ggml-org/llama.cpp](https://github.com/ggml-org/llama.cpp) |
| **vLLM** | Production high-throughput batched GPU serving | `http://localhost:8000/v1` | [github.com/vllm-project/vllm](https://github.com/vllm-project/vllm) |
| **SGLang** | Fast structured generation & RadixAttention serving | `http://localhost:30000/v1` | [github.com/sgl-project/sglang](https://github.com/sgl-project/sglang) |
| **Jan.ai** | Open-source offline ChatGPT desktop alternative | `http://localhost:1337/v1` | [jan.ai](https://jan.ai/) |
| **GPT4All** | Lightweight consumer-laptop local runner | `http://localhost:4891/v1` | [gpt4all.io](https://gpt4all.io/) |
| **KoboldCpp** | Single-binary GGUF runner with web UI & OpenAI API | `http://localhost:5001/v1` | [github.com/LostRuins/koboldcpp](https://github.com/LostRuins/koboldcpp) |
| **llamafile** | Distribute & execute model + engine as one portable file | `http://localhost:8080/v1` | [github.com/mozilla-ai/llamafile](https://github.com/mozilla-ai/llamafile) |
| **TabbyAPI** | High-speed ExLlamaV2/V3 GPU inference server | `http://localhost:5000/v1` | [github.com/theroyallab/tabbyAPI](https://github.com/theroyallab/tabbyAPI) |

### Quick Ollama Example

```bash
ollama pull qwen3:8b
curl http://localhost:11434/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{"model":"qwen3:8b","messages":[{"role":"user","content":"Hello local LLM!"}]}'
```

## 2. Self-Hosted Multi-Provider Gateways, Key Vaults & Monitors (50 Verified OSS Repos)

Want to pool 10+ free keys behind one unified OpenAI/Anthropic proxy with budgets, failover, and uptime monitoring? Browse all **50 curated open-source routers, gateways, key vaults, and status pages** in [`categories/14-oss-routers-and-local.md`](../categories/14-oss-routers-and-local.md) (including `LiteLLM`, `APIPark`, `Respan Gateway`, `GoModel`, `Mozilla Otari`, `OneCLI`, `OpenStatus`, `Kener`, `Tianji`, and more).
