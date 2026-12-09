# SOURCES

For each mechanism in the Copperline world and its incidents: where the behaviour is documented, or where I saw it in my own runs. Sources are named by **alias**; the full references are at the end. All pages opened on 9 December 2026 unless marked otherwise.

## 1. Incident mechanisms

### Incident 1: Shallow reviews (`sebuakmel-shallow-reviews`), caused inside the plugin

**Mechanism:** the policy file renames the floor field (`floor` → `min_tier`). The plugin still reads the old name, finds nothing, and falls back to its default of 0, so tasks on floor paths (review, plan) are no longer held at tier 3. Nothing errors.

| Claim | Source | Documented or observed |
|---|---|---|
| A config reader that ignores unknown keys drops a renamed key silently, and the field it expected takes its default value | **Pydantic config**: `extra` "Defaults to 'ignore'"; extra data is ignored | Documented |
| The plugin must enforce a per-path floor that no engine can lower | **Routed Harness brief**, requirement 1 (policy floor) | Documented (challenge) |
| The simulated mechanism (renamed field read as default) | **Sim Hours kits**: `software/model-router@1.0.0`, fault `policy_field_renamed` | Simulator behaviour |
| In my own runs | Not yet observed: the plugin is not built. Its policy loader is designed against this (see PREDICTIONS.md) | — |

### Incident 2: Cache read as zero (`sebuakmel-cache-read-as-zero`), caused by the provider

**Mechanism:** the provider reports cached input under a different usage field than the cost meter reads. The meter reads its field, gets nothing, and prices every input token at the full rate. Spend climbs and the cached share falls to 0, though the provider's cache is still working.

| Claim | Source | Documented or observed |
|---|---|---|
| OpenAI Chat Completions reports cache reads as `usage.prompt_tokens_details.cached_tokens` | **Prompt caching prices B**; **OpenAI caching launch** | Documented |
| OpenAI's Responses API reports them as `usage.input_tokens_details.cached_tokens`: the same number under a different parent field | **OpenAI cache diagnostics** | Documented |
| Anthropic reports `cache_read_input_tokens` and `cache_creation_input_tokens`; reads cost 0.1× the input price, 5-minute writes 1.25× | **Prompt caching prices A** | Documented |
| OpenRouter reports `cached_tokens` and `cache_write_tokens`, and `cache_write_tokens` is only returned for models with explicit caching and write pricing | **OpenRouter usage accounting** | Documented |
| **My run, 9 Dec (O1):** 17 usage records in one Pi session. `cacheRead` appeared (2,112 tokens on `nvidia/nemotron-3.5-lightning:free`); `cacheWrite` never appeared; `cost` was 0 on every record; `nvidia/nemotron-3.5-super-vl:free` never reported a cache read | `interim/evidence/pi-session-2026-12-09-o1.jsonl` | **Observed** |
| The simulated mechanism | **Sim Hours kits**: `software/llm-provider@1.0.0`, fault `usage_fields_renamed`; `software/usage-meter@1.0.0` reads `cached_tokens` | Simulator behaviour |

**Where the world simplifies:** the kit models this as one provider switching its API from v1 to v2. In reality the field name differs by API surface (Chat Completions vs Responses) and by provider (OpenAI vs Anthropic vs OpenRouter). The effect on a meter written for one shape is the same: it reads nothing.

### Incident 3: to be written

## 2. Behaviours in the world description

| World claim | Source | Documented or observed |
|---|---|---|
| Cache lifetime: about 5 minutes by default (Anthropic, with a 1-hour option); OpenAI caches are cleared after 5–10 minutes of inactivity and always within an hour | **Prompt caching prices A**; **OpenAI caching launch** | Documented |
| Cache read and write prices | **Prompt caching prices A**; **Prompt caching prices B** | Documented |
| Free-tier requests fail with 429 from a shared upstream pool, and Pi retries them | My run, 9 Dec (O0, O0b): `google/gemma-4-31b-it:free` and a second Google free model returned 429 with `upstream_provider_shared_pool` around 10:40–10:55 UTC; Pi retried 3 times | **Observed** |
| A model switch inside a session loses the cache: the first call on the new model reads 0 from cache | My run, 9 Dec (O1): after `/model` switch at 10:56, the first lightning call read 0, and the next ones read 2,112 | **Observed** (one switch; the first call on any model also reads 0, so this alone does not prove the switch caused it) |
| Free-tier daily limit: 50 requests, failed attempts count | **Routed Harness brief** | Documented (challenge) |
| The routing dashboard's "last 5 minutes" counts read 0 even when tasks are routed below the floor; the `below_floor` metric is reliable | My `world_simulate` run, 9 Dec (smoke test): metric 374, dashboard window 0 | **Observed in the simulator** (kit quirk, not a real-world claim) |

## References

- **Pydantic config**: Pydantic, Configuration API (`ConfigDict.extra`). https://docs.pydantic.dev/latest/api/config/
- **Prompt caching prices A**: Anthropic, Prompt caching, developer documentation. https://docs.claude.com/en/docs/build-with-claude/prompt-caching
- **Prompt caching prices B**: OpenAI, Prompt caching, API documentation. https://developers.openai.com/api/docs/guides/prompt-caching
- **OpenAI caching launch**: OpenAI, "Prompt Caching in the API" (announcement; usage example and cache lifetime). https://openai.com/index/api-prompt-caching
- **OpenAI cache diagnostics**: OpenAI, Prompt cache diagnostics. https://developers.openai.com/api/docs/guides/prompt-caching/diagnostics
- **OpenRouter usage accounting**: OpenRouter, Usage Accounting. https://openrouter.ai/docs/cookbook/administration/usage-accounting
- **Routed Harness brief**: 10 Academy, TRP2 Week 1: The Routed Harness (challenge brief).
- **Sim Hours kits**: Sim Hours component registry, `software/model-router@1.0.0`, `software/llm-provider@1.0.0`, `software/usage-meter@1.0.0`, read with `component_interface` on 9 Dec 2026.
