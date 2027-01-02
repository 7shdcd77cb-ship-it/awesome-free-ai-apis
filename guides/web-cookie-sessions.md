# Web-Cookie & Browser-Session Connections in iishkoRouter (`44 Platforms`)

iishkoRouter includes **44 built-in Web-Cookie and browser-session providers** (`iishkorouter/cookie_adapters.py`). Every single platform is backed by a **concrete wire-protocol adapter** — never a fake `Cookie:` header glued onto `/chat/completions`.

Every adapter translates the target site's real browser RPC / SSE / NDJSON / GraphQL / form-encoded protocol into standard **OpenAI `/v1/chat/completions`** (both non-stream and SSE streaming), which automatically flows through iishkoRouter's **Anthropic `/v1/messages`**, **Codex `/v1/responses`**, and **Gemini `/v1beta`** bridges.

---

## Quick Start (3 Ways to Connect)

### 1. Studio Dashboard (1-Click Connect Hub)
Open **`http://127.0.0.1:20128/`** → **+ Подключить** → **Web-Cookie (44)**:
- Pick a platform from the searchable dropdown — or just paste a **DevTools `Copy as cURL`**, **EditThisCookie JSON**, or **Netscape `cookies.txt`** export and the platform is detected automatically.
- Click **Проверить сессию** to verify the live session handshake before saving.
- Click **Сохранить Cookie** to store it encrypted at rest in SQLite (`iishko_state.db`).

### 2. Terminal CLI (`iishkorouter cookies`)
```bash
iishkorouter cookies list
iishkorouter cookies add claude-web 'sessionKey=sk-ant-sid01-...'
iishkorouter cookies add auto @cookies.json          # EditThisCookie JSON / Netscape cookies.txt / cURL
iishkorouter cookies add newapi-cookie-bridge 'session=...' --base https://panel.example.com
iishkorouter cookies test claude-web
```

### 3. Smart Paste & Environment Variables
Smart Paste (`POST /api/providers/quick-add`) and `/api/connect/curl` automatically recognize:
1. **Chrome / Firefox DevTools `Copy as cURL`** (automatically routes browser `Cookie:` cURLs to the matching Web-Cookie adapter instead of creating a broken generic OpenAI gateway).
2. **EditThisCookie / Cookie-Editor JSON** (`[{"domain": ".claude.ai", "name": "sessionKey", "value": "..."}]`).
3. **Netscape `cookies.txt`** (`.gemini.google.com\tTRUE\t/\t...`).
4. **`URL | session=...`** (for self-hosted `openwebui-cookie` and `newapi-cookie-bridge` panels).
5. **`provider: cookie`** (`claude-web: sessionKey=sk-ant-sid01-...`).
6. **Direct token prefixes** (`sk-ant-sid01-...` → `claude-web`, `ghu_...` → `github-copilot-session`).

You can also export intact cookies via environment variables (never split on `;` or spaces):
```bash
export CLAUDE_WEB_COOKIE='sessionKey=sk-ant-sid01-...'
export CHATGPT_WEB_COOKIE='__Secure-next-auth.session-token=...'
export GEMINI_WEB_COOKIE='__Secure-1PSID=...; __Secure-1PSIDTS=...'
export GITHUB_COPILOT_TOKEN='ghu_...'
```
Local GitHub Copilot IDE sessions (`~/.config/github-copilot/hosts.json` / `apps.json`) are also discovered automatically by **Импорт с ПК** (`auto_import_local`).

---

## Optional: Chrome TLS Impersonation (`curl_cffi`)

Cloudflare-fronted web chats (`claude-web`, `chatgpt-web`, `grok-web`, `perplexity-web`, `poe-web`, `you-web`, `blackbox-web`, `arena-web`, `phind-web`, `genspark-web`) often return `403` to standard Python `httpx` TLS fingerprints.

Install the optional `curl_cffi` package so those adapters automatically impersonate Chrome 131 TLS:

```bash
pip install curl_cffi
```

The router reports `has_curl_cffi` in `/api/cookies/providers` and in the Connect Hub UI, and shows an actionable hint whenever a site returns a Cloudflare challenge page.

---

## Routing & Tool-Calling Safety

- **Built-in combo:** `auto/cookies` chains all configured Web-Cookie platforms with automatic failover and circuit breakers.
- **Uncensored combo:** `venice-web` and `chub-venus-web` are wired into `auto/uncensored` (active only after you add their session cookie).
- **Tool-calling guard (`smart_exclude_cookies_on_tools: true`):** Most web chats do not support native OpenAI/Anthropic `tool_calls`. When a request contains `tools`, `smart-routing` automatically skips `supports_tools: false` web chats and routes tool calls to API providers or native tool-capable session bridges (**`github-copilot-session`** and **`newapi-cookie-bridge`**).
- **SSRF guard:** Custom panel URLs (`openwebui-cookie`, `newapi-cookie-bridge`) are strictly validated via `validate_external_url` to block loopback, private RFC1918, and cloud metadata IPs unless explicitly opted in.

---

## All 44 Supported Platforms & Real Wire Protocols

### Frontier Web Chats & Coding Sessions
| Provider ID | Adapter | Real Wire Protocol | Required Cookie / Token | Tools | CF-TLS |
|---|---|---|---|---|---|
| `claude-web` | `claude_web` | `GET /api/organizations` → `POST /chat_conversations` → `POST /completion` SSE | `sessionKey` | No | Yes |
| `chatgpt-web` | `chatgpt_web` | `GET /api/auth/session` JWT → `POST /backend-api/conversation` SSE | `__Secure-next-auth.session-token` | No | Yes |
| `gemini-web` | `gemini_web` | `GET /app` (`SNlM0e`+`cfb2h`) → `BardFrontendService/StreamGenerate` (`)]}'` `wrb.fr`) | `__Secure-1PSID`, `__Secure-1PSIDTS` | No | No |
| `aistudio-web` | `aistudio_web` | Real SHA-1 `SAPISIDHASH` → `MakerSuiteService/GenerateContent` | `SAPISID` / `__Secure-3PAPISID` | No | No |
| `grok-web` | `grok_web` | `POST /rest/app-chat/conversations/new` NDJSON | `sso`, `sso-rw` | No | Yes |
| `grok-x-web` | `x_grok_web` | X.com `auth_token` + `x-csrf-token: ct0` → `grok.x.com/2/grok/add_response.json` | `auth_token`, `ct0` | No | No |
| `github-copilot-session` | `copilot_session` | `ghu_` → `GET api.github.com/copilot_internal/v2/token` → `api.githubcopilot.com/chat/completions` | `ghu_...` (or `~/.config/github-copilot/hosts.json`) | **Yes** | No |
| `copilot-web` | `ms_copilot_web` | Microsoft Copilot `_U` cookie → `/c/api/conversations` | `_U` | No | No |
| `meta-ai-web` | `meta_ai_web` | `abra_sess` → Meta AI GraphQL | `abra_sess` | No | No |
| `mistral-web` | `mistral_web` | `POST chat.mistral.ai/api/chat` (AI SDK `0:` stream) | `ory_session_*` | No | No |
| `cohere-coral-web` | `cohere_web` | `POST coral.cohere.com/api/chat-stream` | `access_token` | No | No |
| `reka-web` | `reka_web` | `POST chat.reka.ai/api/chat` | `appSession` | No | No |

### Chinese Flagship Portals
| Provider ID | Adapter | Real Wire Protocol | Required Cookie / Token |
|---|---|---|---|
| `qwen-web` | `qwen_web` | `chat.qwen.ai/api/chat/completions` (`chat_type: t2t`, Cookie + Bearer) | `token` |
| `zai-glm-web` | `zai_web` | `chat.z.ai/api/chat/completions` (Cookie + Bearer) | `token` |
| `deepseek-web` | `deepseek_web` | `POST /api/v0/chat_session/create` → `POST /api/v0/chat/completion` SSE | `userToken` |
| `kimi-web` | `kimi_web` | `POST /api/chat` → `POST /api/chat/{id}/completion/stream` (`event: cmpl`) | `kimi-auth` |
| `minimax-web` | `minimax_web` | `POST chat.minimaxi.com/v1/api/chat/msg/send` | `token` |
| `stepfun-web` | `stepfun_web` | `yuewen.cn/api/chat/completions` (`Oasis-Token`) | `Oasis-Token` |
| `doubao-web` | `doubao_web` | `www.doubao.com/samantha/chat/completion` | `sessionid` |
| `yuanbao-web` | `yuanbao_web` | `yuanbao.tencent.com/api/chat/completion` | `hy_token`, `hy_user` |
| `ernie-web` | `ernie_web` | `yiyan.baidu.com/eb/chat/conversation/v2` SSE | `BDUSS` |
| `coze-web` | `coze_web` | `www.coze.com/api/conversation/chat` | `sessionid` |

### Multi-Model Hubs, Search Chats & Uncensored Sessions
| Provider ID | Adapter | Real Wire Protocol | Required Cookie / Token |
|---|---|---|---|
| `arena-web` | `arena_web` | LMArena `/nextjs-api/stream/create-evaluation` (`a0:` / `ag:` stream) | `arena-auth-prod-v1` |
| `perplexity-web` | `perplexity_web` | `POST /rest/sse/perplexity_ask` SSE | `__Secure-next-auth.session-token` |
| `poe-web` | `poe_web` | `GET /api/settings` (`formkey`) → `POST /api/gql_POST` | `p-b` (+ `p-lat`) |
| `huggingface-chat-web` | `hf_chat_web` | `POST /chat/conversation` → NDJSON stream | `hf-chat` |
| `duck-ai` | `duck_ai` | `GET /duckchat/v1/status` (`x-vqd-4`) → `POST /duckchat/v1/chat` SSE | optional (`vqd=auto` / `dcm`) |
| `you-web` | `you_web` | `GET you.com/api/streamingSearch` (`youChatToken` SSE) | `stytch_session`, `stytch_session_jwt` |
| `venice-web` | `venice_web` | `POST outerface.venice.ai/api/inference/chat` NDJSON (**Uncensored**) | `__Secure-authjs.session-token` |
| `chub-venus-web` | `chub_web` | `inference.chub.ai/v1/chat/completions` (**Uncensored**) | `SAMWISE` |
| `puter-web` | `puter_web` | `POST api.puter.com/drivers/call` (`puter-chat-completion`) | `puter_auth_token` |
| `blackbox-web` | `blackbox_web` | `POST www.blackbox.ai/api/chat` | `sessionId` |
| `phind-web` | `phind_web` | `POST https.extension.phind.com/agent/` | `__Secure-next-auth.session-token` |
| `abacus-web` | `abacus_web` | `POST apps.abacus.ai/api/v0/sendChatMessage` | `_s_p` |
| `genspark-web` | `genspark_web` | `POST www.genspark.ai/api/spark/chat` | `session_id` |
| `felo-web` | `felo_web` | `POST api.felo.ai/search/threads` SSE | `felo_token` |
| `chat-t3-web` | `t3_chat_web` | `POST t3.chat/api/chat` (AI SDK stream) | `wos-session` |
| `flowith-web` | `flowith_web` | `edge.flowith.net/api/chat/completions` | `sb-access-token` |
| `monica-web` | `monica_web` | `POST api.monica.im/api/custom_bot/chat` SSE | `session_id` |
| `sider-web` | `sider_web` | `POST api2.sider.ai/api/v2/completion/text` SSE | `token` |
| `merlin-web` | `merlin_web` | `api.getmerlin.in/v1/chat/completions` | `token` |
| `kagi-assistant-web` | `kagi_web` | `POST kagi.com/assistant/prompt` | `kagi_session` |

### Self-Hosted & Panel Bridges (Custom Base URL + SSRF Guard)
| Provider ID | Adapter | Real Wire Protocol | Tools |
|---|---|---|---|
| `openwebui-cookie` | `openwebui_cookie` | Any OpenWebUI / LibreChat server via `token` cookie + `Authorization: Bearer` | No |
| `newapi-cookie-bridge` | `newapi_cookie` | Any NewAPI / OneAPI panel `session` cookie → auto-fetches or creates `sk-` token via `/api/token/` → real `/v1/chat/completions` | **Yes** |
