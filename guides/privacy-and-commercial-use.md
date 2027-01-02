# Privacy, Prompt Logging & Commercial Use

Free tiers are subsidized in one of four ways: **developer onboarding** (cloud vendors hoping you upgrade), **data/eval telemetry** (prompts logged to improve models), **ad/sponsor insertion**, or **community compute**. Know which bucket you are calling before sending real data.

## Golden Safety Rules

1. **Never send secrets, API keys, PII, or proprietary customer data to keyless or community routers** (`api.free.ai`, `FreeLLMs`, `WowRouter`, `UnoRouter`, `AetherAPI`, etc.). Treat public free gateways as untrusted shared infrastructure.
2. **Check prompt-logging switches:**
   - **Google AI Studio Free Tier:** prompts may be reviewed/used by Google to improve products. Paid billing tier disables training.
   - **OpenRouter:** configure Account → Privacy to restrict routing strictly to Zero Data Retention (ZDR) providers if you need privacy.
   - **Cohere Trial Key:** explicitly non-commercial only.
   - **SponsoredTokens:** appends a short sponsor line to responses (do not parse blindly into strict JSON schemas without stripping or using paid tier).
3. **Need GDPR / EU residency?** Prefer **OVHcloud AI Endpoints**, **Scaleway Generative APIs**, **Regolo.ai**, or **Langdock (EU)** and inspect their current DPA.
4. **Need zero external exposure?** Run locally via **Ollama**, **LM Studio**, or **llama.cpp** — see [`local/README.md`](../local/README.md).
