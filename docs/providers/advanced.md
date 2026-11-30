# Advanced providers

Advanced mode asks for structured domain/boundary/strategy advice only. It never
accepts rewritten source. Known IDs, enums, confidence, response size and strategy
compatibility are validated. Excerpts are bounded; document text is untrusted data.
No tools or URL fetching are requested. Invalid advice is discarded with diagnostics.

Groq, Gemini and OpenRouter use fixed HTTPS OpenAI-compatible endpoints; llama.cpp
uses the fixed loopback endpoint http://127.0.0.1:8080/v1/chat/completions. Start and
license-audit a suitable GGUF model separately; no model is implicitly fetched.
No Jev integration is claimed without an identified/audited project.

Hosted use requires all of `allow_remote`, `server_approved`, `free_tier_confirmed`.
These flags represent operator decisions, not a claim that billing was verified by
the SDK. Providers' free quotas change; inspect account terms and disable overages.
Keys come only from the provider's named environment variable. Request configuration
cannot change provider settings or model paths. Do not send confidential data without
authorization. The previously chat-shared test key is not stored or configured.

OpenRouter requires an explicit `:free` model, zero-price routing and disabled provider
fallbacks. No cross-provider fallback exists. Byte-based conservative token reservations
and daily per-account call/token ceilings bound requests. Reservations are not refunded
on failures. Retry-After opens the circuit; there is no immediate retry or paid escape.
An application must share one BudgetLedger across SDK pipelines serving the same
account. Separate processes/replicas require a shared external quota authority before
scale-out; the single-process API shares a ledger. One advice request per ambiguous
document is currently sufficient; a configured cap of two is a ceiling, not a promise
that two calls are made. No raw prompts or keys are logged or returned.

Actual tests use synthetic keys and mocked transport for all providers, including
429/503, malformed output, unknown IDs and advanced→semantic→rule fallback. No live
provider was called during Phase 5. Groq was separately tested earlier at user request.

Official protocol references:
- https://console.groq.com/docs/api-reference
- https://ai.google.dev/gemini-api/docs/openai
- https://openrouter.ai/docs/guides/routing/model-fallbacks
