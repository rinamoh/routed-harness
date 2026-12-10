# SOURCES

For each mechanism in the Copperline world and its incidents: where the behaviour is documented, or where I saw it in my own runs. Sources are named by **alias**; the full references are at the end. Pages opened 9–10 December 2026. The same sources are inside the world itself (world 1.2.0, knowledge-base docs `kb-sources-usage`, `kb-sources-routing` and `kb-observed-runs`), so the grader and a responder can read them in Sim Hours.

## 1. Incident mechanisms

### Mechanism A: a renamed policy field read as a default
**Incidents:** 1, Shallow reviews (`sebuakmel-shallow-reviews`) and 3, The quiet cost win (`sebuakmel-quiet-cost-win`). **Caused inside the plugin** (its policy handling).
**What happens:** the published policy renames the floor field (`floor` → `min_tier`). The plugin still reads `floor`, finds nothing, and applies tier 0, so review and plan tasks stop being held at tier 3. Nothing errors.

| Claim | Source | Documented or observed |
|---|---|---|
| A config reader that ignores unknown keys drops a renamed key without an error, and the expected field keeps its default | **Pydantic config** (`extra` defaults to ignore) | Documented |
| A Pi extension acts on every provider call through the hooks `before_provider_headers`, `before_provider_request`, `after_provider_response`, `provider_stream_event` | **Pi extensions** | Documented |
| Floors for sensitive paths are set by the policy, and no engine may push a task below them | **Routed Harness brief**, requirement 1 | Documented (challenge) |
| The simulated mechanism | **Sim Hours kits**: `software/model-router@1.0.0`, fault `policy_field_renamed` | Simulator |
| In my own runs | Not observed: the plugin is not built yet. Its policy loader is designed against it (PREDICTIONS.md) | — |

### Mechanism B: usage reported under a different field than the reader expects
**Incident:** 2, The cache stopped counting (`sebuakmel-cache-read-as-zero`). **Caused by the provider.**
**What happens:** the provider's API moves from v1 to v2, and the cached-token count moves from `cached_tokens` to `cache_read_tokens`. The cost meter still reads `cached_tokens`, gets nothing, and bills every input token at full price; spend climbs while the provider's cache still works.

| Claim | Source | Documented or observed |
|---|---|---|
| OpenAI reports cache reads as `usage.prompt_tokens_details.cached_tokens` in Chat Completions and as `usage.input_tokens_details.cached_tokens` in the Responses API: the same count under a different field path | **Prompt caching prices B** | Documented |
| Anthropic reports `cache_read_input_tokens` and `cache_creation_input_tokens`: a third naming | **Prompt caching prices A** | Documented |
| OpenRouter reports `cached_tokens` and `cache_write_tokens`; the write count is returned only for models with explicit caching and a cache-write price | **OpenRouter usage accounting** | Documented |
| **My run, 9 Dec (O1):** 17 usage records in one Pi 1.8.0 session. Cache reads appeared (2,112 tokens on `nvidia/nemotron-3.5-lightning:free`); cache writes never appeared; cost was 0 on every record; `nvidia/nemotron-3.5-super-vl:free` never reported a cache read | `interim/evidence/pi-session-2026-12-09-o1.jsonl` | **Observed** |
| The simulated mechanism | **Sim Hours kits**: `software/llm-provider@1.0.0` fault `usage_fields_renamed`; `software/usage-meter@1.0.0` reads `cached_tokens` | Simulator |

**Where the world simplifies:** the kit models the rename as one provider switching API version. In reality the field path differs by API surface (Chat Completions vs Responses) and by provider (OpenAI vs Anthropic vs OpenRouter). The effect on a meter written for one shape is the same.

## 2. Behaviours in the world

| World claim | Source | Documented or observed |
|---|---|---|
| Pool: `nvidia/nemotron-3.5-lightning` $0.025 input / $0.12 output / $0.0125 cache read per 1M tokens | **OpenRouter lightning** | Documented |
| `nvidia/nemotron-3.5-super-vl` $0.10 / $0.40 / $0.08 | **OpenRouter super-vl** | Documented |
| `google/gemma-4-31b-it` $0.10 / $0.34 / $0.10 on the default host | **OpenRouter gemma** | Documented |
| None of the three lists a cache-write price or a cache lifetime | The three OpenRouter pages; **OpenRouter usage accounting** | Documented |
| Cache lifetime and prices for comparison: Anthropic 5 minutes by default (1 hour optional), writes 1.25× input; OpenAI caches cleared after 5–10 minutes idle, always within an hour | **Prompt caching prices A**; **OpenAI caching launch** | Documented |
| Free-tier requests fail with 429 from a shared upstream pool, and Pi retries them | **My run, 9 Dec (O0):** `google/gemma-4-31b-it:free` and a second Google free model returned 429 with `upstream_provider_shared_pool` around 10:40–10:55 local time; Pi retried 3 times | **Observed** |
| A model switch inside a session: the first call on the new model reads 0 from cache | **My run, 9 Dec (O1):** after `/model` at 10:56 the first lightning call read 0, later calls 2,112 | **Observed** (one switch; the first call on any model also reads 0, so this alone doesn't prove the switch caused it) |
| Pi's model catalogue lists different prices from OpenRouter for all three pool models (e.g. lightning $0.07 input / $0.04 cache read vs $0.025 / $0.0125) | **Pi catalogue**; **Pi changelog** (with an OpenRouter key, Pi lists that key's models and prices and saves them offline) | Documented; **which table my Pi used is not yet checked** |
| One SWE-rebench task end to end with Harbor's oracle agent | **My run, 9 Dec:** Harbor 0.28.0, `BerriAI__litellm-14715`, reward 1.0, 1 min 16 s; `runs/2026-12-09__19-34-23/` | **Observed** |
| The routing dashboard's "last 5 minutes" counters read 0 even when tasks run below the floor; the `below_floor` metric is reliable | My `world_simulate` run, 9 Dec (metric 374, window 0) | Observed in the simulator (a kit quirk, not a real-world claim) |
| Free tier: 50 requests a day, failed attempts count | **Routed Harness brief** | Documented (challenge) |

## 3. What the simulation scales or leaves out (stated in the world)
- Tier input prices 25 / 80 / 300 minor units per 1M tokens (a 12× spread; the real pool's is 4×), so tier changes show on dashboards.
- Cached input billed at 10% of input (Anthropic's read rate); the pool's hosts charge 50–100%.
- Cache lifetime is not simulated.

## References
- **Pydantic config**: Pydantic, Configuration (`ConfigDict.extra`). https://pydantic.dev/docs/validation/latest/api/pydantic/config/
- **Pi extensions**: Pi, Extensions. https://pi.dev/docs/latest/extensions
- **Pi changelog**: Pi, Changelog (1.2.0, per-key OpenRouter model lists). https://pi.dev/changelog
- **Pi catalogue**: Pi, Model catalogue, OpenRouter provider. https://pi.dev/models/openrouter/nvidia-nemotron-3-5-lightning ; https://pi.dev/models/openrouter/nvidia-nemotron-3-5-super-vl ; https://pi.dev/models/openrouter/google-gemma-4-31b-it
- **Prompt caching prices A**: Anthropic, Prompt caching. https://platform.claude.com/en/docs/build-with-claude/prompt-caching
- **Prompt caching prices B**: OpenAI, Prompt caching. https://developers.openai.com/api/docs/guides/prompt-caching
- **OpenAI caching launch**: OpenAI, "Prompt Caching in the API". https://openai.com/index/api-prompt-caching
- **OpenRouter usage accounting**: OpenRouter, Usage Accounting. https://openrouter.ai/docs/cookbook/administration/usage-accounting
- **OpenRouter lightning**: https://openrouter.ai/models/nvidia/nemotron-3.5-lightning-20260807
- **OpenRouter super-vl**: https://openrouter.ai/models/nvidia/nemotron-3.5-super-vl
- **OpenRouter gemma**: https://openrouter.ai/google/gemma-4-31b-it/api
- **Routed Harness brief**: 10 Academy, TRP2 Week 1: The Routed Harness.
- **Sim Hours kits**: Sim Hours component registry, `software/model-router@1.0.0`, `software/llm-provider@1.0.0`, `software/usage-meter@1.0.0`, `software/task-runner@1.0.0`, read with `component_interface` and `component_get`, 9 Dec 2026.
