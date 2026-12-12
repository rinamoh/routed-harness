# Design

## 1. Pieces and how a call flows
```mermaid
flowchart LR
  H[Harbor: task container] --> AD[harness/routed_pi.py<br/>subclass of Harbor's Pi adapter]
  AD -->|uploads router/, adds --extension| PI[Pi 1.8.0]
  PI -->|every call| IX[index.ts: pacing, call trace, 150-call ceiling]
  PI -->|D/E only, after each turn| RT[route.ts]
  RT --> EN[engines.ts: rules (D) or score (E)<br/>advice only]
  EN --> DC[decide.ts: floor → ceiling → cooldown → step-down must pay<br/>+ stay vs switch estimate]
  DC -->|switch| SM[pi.setModel → next call]
  IX --> TR[(agent/router/decisions.jsonl)]
  RT --> TR
  RT --> RC[(receipt.json)]
```
- **Adapter** (`harness/routed_pi.py`): Harbor's Pi adapter has no option for extra extensions, so a 40-line subclass uploads `router/` into the container, adds `--extension` flags, sets Pi's retry backoff (6 tries from 10 s; Pi's default 2/4/8 s is too short for free-tier limits) and retries the Pi install inside the container. It imports Harbor's class; no Pi or Harbor source is copied.
- **Part 1, every configuration** (`index.ts`): before each call, waits if the last 60 s would exceed the free-tier limit (Gemini counts cached tokens toward its 250K tokens/minute, found 11 Dec), logs request and reported usage, stops a task at 150 calls. Identical for A, B, D, E (unchanged since the commit "Adapter + extension v0.1.1").
- **Part 2, D and E** (`route.ts`, `engines.ts`, `decide.ts`, `policy.ts`): routing.

## 2. Engines and their shared interface
`suggest(features) → {tier, confidence, reason}`. Features come only from session signals: errors in the last 3 tool results, failing-test output, edits per file, turns without a successful edit, clean turns. **Engines never see the prompt text**, so an instruction in the task cannot steer them. Rules engine (D) and weighted score (E) are swappable by configuration; neither is an LLM.

## 3. Levels of routing and what context each gets
- **Between calls in one run** (built): the whole conversation stays; only the model that reads it changes. `pi.setModel()` at turn end takes effect on the **next call**: in `runs/D/2026-12-12__08-03-50` the decision after call 8 switched low→high and call 9 was served by Google (trace records `decided_tier` and `served_tier` for every call).
- **Sub-tasks with a fresh context** (not built; see KNOWN_GAPS).

## 4. Switch-cost model
For the next call and the next 5 calls, staying vs switching, input side only (output is the same either way):
`cost = fresh tokens × (cache-write price if the provider charges one, else input price) + cached tokens × cache-read price`.
A tier's cache is assumed warm if it served a call within its cache lifetime (5 min, an assumption: neither provider publishes one for implicit caching) and holds what it last saw. Every decision record carries both estimates; every served call records the previous estimate next to the cost computed from the provider's reported usage. The tutorial's worked example (60,000 cached tokens, stay 3,000 vs switch 15,000 units) is a unit check.
**When a switch pays:** stepping down only if the 5-call horizon is cheaper after switching; stepping up is allowed for quality even when the next call costs more (D smoke: stay $0.000143 vs switch $0.00143 for the next call; it switched because of the rule).

## 5. What each switch loses
1. **The old model's cache**: the new model reads the whole prefix at full input price.
2. **Gemini's reasoning state for earlier tool calls**: Gemini 3.x requires a "thought signature" on every function call in the history and returns HTTP 400 for calls it did not write (`runs/D/2026-12-12__08-03-50`, call 9). After an NVIDIA→Google switch the router marks Nemotron's calls with Google's documented last-resort value `skip_thought_signature_validator`, which Google says may degrade performance. Each use is logged (`thought_signature_bypass`) and counted in the receipt. The opposite direction (Google→NVIDIA) needs nothing.
3. Nothing else: the request prefix is never rewritten except for the signature field above.

## 6. Compaction
`session_compact` marks every tier's cache cold and is logged as `cache_reset`; the next switch is then priced with no cache on either side, so it costs nothing extra.

## 7. Failure handling (architecture page, tutors' guide)
- **429:** Pi retries with backoff (6 tries from 10 s, set by the adapter); pacing in `index.ts` prevents most Gemini 429s; NIM paced to 15 requests/minute. Every 429 stays visible in the session log and in `summarize_run.py`.
- **503 / network:** same retries. A run whose last call ended in an error and failed is counted as infrastructure, re-run once (F-D3), reported separately.
- **413:** none in any run. Provider errors over all runs: 565 × 429, 7 network, 6 × 503, 2 × 502, 1 × 400 (the thought signature), 6 other (`results/analysis.json`, `provider_errors_by_code`). Largest prompt 154,947 tokens, far below both 1M-token windows.
- **Install/build/setup:** Harbor retries crashed setups twice; setup and build time ×3; agent time unchanged.
- **Keys:** read from `~/.trp2-keys.env` outside the repo, passed by environment-variable name; `run_config.sh` searches `runs/` for every key after every job.
- **Reference vs actual spend:** every served call's input cost at published prices is in the trace; `receipt.json` gives actual $0 next to reference cost, the cost if pinned to the strong model, and the Opus 5 estimate.
- **Tested on real tasks:** Harbor SWE-rebench runs (`runs/`), not mock calls.
