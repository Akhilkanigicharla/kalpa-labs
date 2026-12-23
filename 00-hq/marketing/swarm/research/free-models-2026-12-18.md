# Free models for the Kalpa Labs marketing swarm (checked 18 Dec 2026)

Scope: only recurring, no-card free tiers. Read-only research; no keys used.
"x2" = confirmed by two independent sources. "unverified" = one source only or sources disagree.

## 1. What each provider really gives for free today

| Provider | Free allowance (provider's own page unless noted) | Data use on free tier | Status |
|---|---|---|---|
| OpenRouter `:free` | 20 RPM; 50 RPD if < 10 credits ever bought, 1,000 RPD after buying 10 credits once (OpenRouter limits doc; OmniRoute FREE_TIERS doc agrees) | Depends on host: NVIDIA host **retains prompts and trains on them**; Google AI Studio host no training, 55-day retention; Decart host no retention, no training (OpenRouter provider list) | x2 |
| Gemini API free tier | Google no longer publishes free RPM/RPD (only in logged-in AI Studio). Third-party: gemini-3.8-flash 5 RPM / **20 RPD**; gemini-3.5-flash-lite 15 RPM / 500 RPD; Gemma 4 31B 30 RPM / 14,400 RPD. RPD resets midnight Pacific | Pricing page: free tier "Used to improve our products: **Yes**" | 3.8-flash 20 RPD x2 (forum + Activepieces/freeinference); others unverified |
| Groq free plan | Groq docs (copy of 17 Dec): gpt-oss-120b / gpt-oss-20b / qwen3.8-27b = 10 RPM, 100 RPD, 8K TPM, 200K TPD. DevelopersDigest (6 Nov): 30 RPM, 1K RPD, same TPM/TPD | not stated | ids x2; RPM/RPD **unverified** (sources disagree, page labels table "Developer plan") — read `x-ratelimit-*` headers |
| Cloudflare Workers AI | 10,000 Neurons/day on Workers Free, resets 00:00 UTC (pricing page; OmniRoute agrees) | not stated | x2 |
| Hugging Face Inference Providers | **None** for free accounts ("Free Users: None", HF pricing doc, 16 Dec); $0.10/month was removed ~15 Oct 2026 (UsagePricing log + HF forum thread) | — | x2 — drop HF from the free chain |
| Pollinations | New base `gen.pollinations.ai`; most endpoints now need a free key from enter.pollinations.ai; refilling "Pollen" balance, size not published | not stated | **unverified** (OmniRoute still says keyless; official APIDOCS + Apiframe say key needed) |

Cloudflare cost per typical call (2K tokens in, 1K out, from the Neuron prices): gpt-oss-120b ~132 Neurons (~75 calls/day), glm-4.7-flash ~47 (~210/day), gemma-4-26b-a4b ~46 (~215/day), qwen3-30b-a3b-fp8 ~40 (~250/day). Images and text share the same 10,000.

## 2. Current repo chain — does it still exist and is it still free?

| Model id (provider) | Exists | Free | Context | Notes |
|---|---|---|---|---|
| nvidia/nemotron-3-ultra-550b-a55b:free (OR) | yes x2 | yes | 1,000,000 | tools yes, no structured_outputs param; uptime 92.6% last day; NVIDIA host trains on prompts |
| google/gemma-4-31b-it:free (OR) | yes x2 | yes | 262,144 | tools + response_format; Google AI Studio host, no training |
| google/gemma-4-26b-a4b-it:free (OR) | yes x2 | yes | 262,144 | tools + response_format |
| nvidia/nemotron-3.5-super-vl:free (OR) | yes x2 | yes | 1,000,000 | tools + structured_outputs; text/image/video in; uptime 98.8%; NVIDIA trains on prompts |
| gemini-3.8-flash (Gemini) | yes x2 | yes | 1M (AA) | only ~20 RPD free |
| gemini-3.5-flash-lite (Gemini) | yes x2 | yes | 1M unverified | ~500 RPD free (unverified) |
| openai/gpt-oss-120b (Groq) | yes x2 | yes | 131K unverified | limits disputed, see above |
| openai/gpt-oss-20b (Groq) | yes x2 | yes | 131K unverified | |
| qwen/qwen3.8-27b (Groq) | yes x2 | yes | unverified | |
| @cf/openai/gpt-oss-120b (Cloudflare) | yes x2 | yes (Neurons) | not shown | 31,818 in / 68,182 out Neurons per M tokens |
| @cf/zai-org/glm-4.7-flash (Cloudflare) | yes x2 | yes (Neurons) | 131,072 | 5,500 in / 36,400 out per M |

All 11 still exist. Worth adding: **z-ai/glm-5.3:free** (OR, 1,048,576 ctx, tools + structured_outputs, Decart host keeps nothing; but endpoint status -2 / 86.7% uptime and AA marks GLM-5.3 deprecated for 5.4), **nvidia/nemotron-3.5-lightning:free** (OR, 1M, fast 3B-active), **@cf/ai4bharat/indictrans2-en-indic-1B** (Cloudflare, English to Indian-language translator).
Not free today: no Qwen, DeepSeek, Kimi or MiniMax `:free` on OpenRouter (16 free text models listed, 18 Dec); Cloudflare's DeepSeek V4, Kimi K2.6/K2.7, GLM-5.x need paid billing; no Gemini image model is on the free tier.

## 3. Quality evidence used

- Artificial Analysis Intelligence Index: Gemini 3.8 Flash (high) 59 (Sep 2026); Nemotron 3 Ultra 47.7, Gemma 4 31B 39.2, gpt-oss-120b 33.3 (Jun 2026 article); Gemma 4 26B A4B 31, GLM-4.7-Flash 30, gpt-oss-20b ~24 (Apr 2026). GLM-5.3: 60 in Aug (OfficeChai) but 32 on AA's current page — index version changed, so only compare within one source.
- Nemotron 3 Ultra: 71% AA-Omniscience non-hallucination (low tendency to make things up). GLM-5.3: 61% non-hallucination.
- LMArena "Writing, Literature & Language" (15 Dec 2026): Gemini 3.8 Flash (high) rank 13, score 1,493; none of the free open models appear in the visible list.
- Telugu/Hindi: L3Cube-IndicQuest v2 — Gemma 4 31B Hindi 66.9%, Telugu 61.4% vs Sarvam 30B 38.6% / 37.6%. TeluguEval (LoResLM, Mar 2026): Gemini 2.0 and Sarvam-m kept their quality in Telugu; English-centric small models dropped 30–40 points. No 2026 Telugu score found for Gemini 3.8 Flash, Nemotron, GLM or gpt-oss (unverified for those).

## 4. Picks per job

### Job 1 — English marketing copy
| Rank | Provider | Model id | Free limit | Context | Why |
|---|---|---|---|---|---|
| Top | Gemini | gemini-3.8-flash | ~5 RPM / 20 RPD | 1M | AA 59; Arena writing rank 13 — use only for final drafts |
| Fallback 1 | OpenRouter | google/gemma-4-31b-it:free | 20 RPM / 50–1,000 RPD | 262K | AA 39; no training on Google host |
| Fallback 2 | OpenRouter | z-ai/glm-5.3:free | 20 RPM / 50–1,000 RPD | 1M | strong agentic model, no retention; flaky uptime |

### Job 2 — Telugu + Hindi (native script, Tenglish/Hinglish)
| Rank | Provider | Model id | Free limit | Context | Why |
|---|---|---|---|---|---|
| Top | Gemini | gemini-3.8-flash | 20 RPD | 1M | Google family keeps Telugu quality (TeluguEval); best general model free |
| Fallback 1 | OpenRouter | google/gemma-4-31b-it:free | 20 RPM / 50–1,000 RPD | 262K | best measured open model on Telugu/Hindi (IndicQuest v2) |
| Fallback 2 | Gemini | gemini-3.5-flash-lite | ~15 RPM / 500 RPD (unverified) | 1M unverified | volume drafts; Telugu score unverified |
| Helper | Cloudflare | @cf/ai4bharat/indictrans2-en-indic-1B | ~31 Neurons per 1K tokens | — | English to native Telugu/Hindi script only; not for Tenglish/Hinglish |
Rule: a native speaker check (or a second-model back-translation) before anything Telugu goes public.

### Job 3 — Research / summarising long pages
| Rank | Provider | Model id | Free limit | Context | Why |
|---|---|---|---|---|---|
| Top | OpenRouter | nvidia/nemotron-3-ultra-550b-a55b:free | 20 RPM / 50–1,000 RPD | 1M | AA 47.7, 71% non-hallucination; fine for public pages (NVIDIA trains on prompts) |
| Fallback 1 | Gemini | gemini-3.5-flash-lite | ~500 RPD (unverified) | 1M unverified | cheap bulk summaries |
| Fallback 2 | OpenRouter | nvidia/nemotron-3.5-super-vl:free | 20 RPM / 50–1,000 RPD | 1M | also reads screenshots/PDF images |

### Job 4 — Judge / critic (must differ from the Google writer family)
| Rank | Provider | Model id | Free limit | Context | Why |
|---|---|---|---|---|---|
| Top | OpenRouter | nvidia/nemotron-3-ultra-550b-a55b:free | 20 RPM / 50–1,000 RPD | 1M | NVIDIA family, strongest free non-Google model with a published AA score |
| Fallback 1 | OpenRouter | z-ai/glm-5.3:free | same | 1M | Zhipu family |
| Fallback 2 | Groq | openai/gpt-oss-120b | 10–30 RPM / 100–1K RPD (unverified) | 131K unverified | OpenAI family, fast; AA 33.3 |

### Job 5 — Legal-style claim review (careful, long context)
| Rank | Provider | Model id | Free limit | Context | Why |
|---|---|---|---|---|---|
| Top | OpenRouter | nvidia/nemotron-3-ultra-550b-a55b:free | 20 RPM / 50–1,000 RPD | 1M | lowest hallucination of the free set (71%); only for text that will be public anyway |
| Fallback 1 | OpenRouter | z-ai/glm-5.3:free | same | 1M | use for anything not yet public: Decart host keeps no prompts |
| Fallback 2 | OpenRouter | google/gemma-4-31b-it:free | same | 262K | no training on Google host |
Never send unannounced plans, customer data or contracts to NVIDIA free endpoints or the Gemini free tier (both may use prompts). Output is a draft for the legal agent, not a legal opinion.

### Job 6 — Free image generation for social posts
| Rank | Provider | Model id | Free limit | Notes |
|---|---|---|---|---|
| Top | Cloudflare | @cf/black-forest-labs/flux-1-schnell | 4.80 Neurons per 512px tile + 9.60 per step: 1024x1024 at 4 steps ≈ 58 Neurons, ≈ 170 images/day if no text uses the budget (estimate) | x2 listed and priced |
| Fallback 1 | Cloudflare | @cf/black-forest-labs/flux-2-klein-4b | 26.05 Neurons per output tile: 1024x1024 ≈ 104 Neurons, ≈ 95/day (estimate) | newer, better text rendering (unverified) |
| Fallback 2 | Pollinations | flux via gen.pollinations.ai | free key + refilling Pollen, amount not published | **unverified**; no uptime guarantee |
Not free: Gemini/Nano Banana image models ("Not available" on free tier, pricing page + DevelopersDigest); Hugging Face (no free credits). SDXL is no longer on Cloudflare's price list.

### Job 7 — Planning with structured JSON / tool calls
| Rank | Provider | Model id | Free limit | Context | Why |
|---|---|---|---|---|---|
| Top | OpenRouter | nvidia/nemotron-3.5-super-vl:free | 20 RPM / 50–1,000 RPD | 1M | lists both tools and structured_outputs; 98.8% uptime |
| Fallback 1 | OpenRouter | z-ai/glm-5.3:free | same | 1M | tools + structured_outputs |
| Fallback 2 | Cloudflare | @cf/zai-org/glm-4.7-flash | ~210 calls/day | 131K | AA 30; cheap in Neurons; JSON support unverified |

## 5. Practical notes
- OpenRouter: one-time purchase of 10 credits lifts every `:free` model from 50 to 1,000 requests/day (a payment, so his call). Without it the whole OpenRouter chain shares 50 requests/day.
- Gemini 3.8 Flash's 20 RPD is the scarcest resource: reserve it for final English/Telugu copy; do drafts on Gemma.
- Always read rate-limit headers and fall through the chain on 429; RPD resets: Gemini midnight Pacific, Cloudflare 00:00 UTC.
- Recheck `:free` list weekly: free variants appear and vanish (GLM-5.3 already flagged deprecated).

## 6. Machine-readable chains
```
english_copy:   [(gemini, gemini-3.8-flash), (openrouter, google/gemma-4-31b-it:free), (openrouter, z-ai/glm-5.3:free), (cloudflare, @cf/google/gemma-4-26b-a4b-it)]
indic_copy:     [(gemini, gemini-3.8-flash), (openrouter, google/gemma-4-31b-it:free), (gemini, gemini-3.5-flash-lite), (cloudflare, @cf/ai4bharat/indictrans2-en-indic-1B)]
research:       [(openrouter, nvidia/nemotron-3-ultra-550b-a55b:free), (gemini, gemini-3.5-flash-lite), (openrouter, nvidia/nemotron-3.5-super-vl:free), (groq, openai/gpt-oss-120b)]
judge:          [(openrouter, nvidia/nemotron-3-ultra-550b-a55b:free), (openrouter, z-ai/glm-5.3:free), (groq, openai/gpt-oss-120b), (cloudflare, @cf/openai/gpt-oss-120b)]
legal_review:   [(openrouter, nvidia/nemotron-3-ultra-550b-a55b:free), (openrouter, z-ai/glm-5.3:free), (openrouter, google/gemma-4-31b-it:free), (groq, openai/gpt-oss-120b)]
image:          [(cloudflare, @cf/black-forest-labs/flux-1-schnell), (cloudflare, @cf/black-forest-labs/flux-2-klein-4b), (pollinations, flux)]
planner_json:   [(openrouter, nvidia/nemotron-3.5-super-vl:free), (openrouter, z-ai/glm-5.3:free), (cloudflare, @cf/zai-org/glm-4.7-flash), (groq, qwen/qwen3.8-27b)]
```

Sources: openrouter.ai/api/v1/models (via OpenRouter catalogue reader) and openrouter.ai/models?max_price=0; openrouter.ai/docs/api/reference/limits; aistudio.google.com/docs/pricing; ai.google.dev/gemini-api/docs/rate-limits; discuss.ai.google.dev (Gemini 3.8 Flash 20 RPD thread); activepieces.com Gemini limits (11 Dec 2026); console.groq.com/docs/rate-limits; developersdigest.tech/rate-limits/groq; developers.cloudflare.com/workers-ai/platform/pricing and /models; huggingface.co/docs/inference-providers/pricing; github.com/pollinations/pollinations APIDOCS; apiframe.ai free image API 2026; OmniRoute FREE_TIERS.md; artificialanalysis.ai (Nemotron 3 Ultra, sub-32B, Gemini 3.8 Flash, GLM-5.3); officechai.com GLM-5.3; arena.ai writing leaderboard (15 Dec 2026); arxiv 2608.15535 (IndicQuest v2); aclanthology 2026.loreslm-1.20 (TeluguEval).
