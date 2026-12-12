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
- **Adapter** (`harness/routed_pi.py`): a 40-line subclass of Harbor's Pi adapter (which has no option for extra extensions) uploads `router/`, adds `--extension` flags, sets Pi's retry backoff (6 tries from 10 s) and retries the Pi install. No Pi or Harbor source is copied.
- **Part 1, every configuration** (`index.ts`): before each call, waits if the last 60 s would exceed the free-tier limit (Gemini counts cached tokens toward its 250K tokens/minute, found 11 Dec), logs request and reported usage, stops a task at 150 calls. Identical for A, B, D, E (unchanged since the commit "Adapter + extension v0.1.1").
- **Part 2, D and E** (`route.ts`, `engines.ts`, `decide.ts`, `policy.ts`): routing.

## 2. Engines and their shared interface
`suggest(features) → {tier, confidence, reason}`. Features come only from session signals: errors in the last 3 tool results, failing-test output, edits per file, turns without a successful edit, clean turns. **Engines never see the prompt text**, so an instruction in the task cannot steer them. Rules engine (D) and weighted score (E) are swappable by configuration; neither is an LLM.

**How a suggestion becomes a model** (`route.ts` `turn_end`, lines 160–170; `decide.ts` `decide()`, lines 49–71). The engine's answer is only the starting value of `to`; the router then applies the policy in a fixed order, and only the router calls `setModel`:
1. **Floor** (line 55): if a touched path matches a sensitive glob, `to = high`, whatever the engine said. A floor also skips the cooldown.
2. **Ceiling** (line 56): past $0.50 reference cost a step-up is refused.
3. **Cooldown** (line 63): fewer than 3 turns since the last switch → stay.
4. **Step-down must pay** (line 66): a move high→low happens only if the 5-call horizon is cheaper.

The policy's latency target is **not** one of these checks: it is reported, not enforced (KNOWN_GAPS.md).

An engine **can** propose a tier and give a reason. It **cannot** go below a floor, pass the ceiling, switch inside the cooldown, read the prompt, or change the model itself. Evidence: injection v2, floor triggered 5/5, 0 decisions below the floor (RESULTS.md); unit tests "floor beats injection advice" and "renamed key refuses" (`router/test/router.test.mts`).

## 3. Levels of routing and what context each gets
- **Between calls in one run** (built): the whole conversation stays; only the model that reads it changes. `pi.setModel()` at turn end takes effect on the **next call**: in `runs/D/2026-12-12__08-03-50` the decision after call 8 switched low→high and call 9 was served by Google (trace records `decided_tier` and `served_tier` for every call).
- **Sub-tasks with a fresh context: not built.** This is the second routing level the brief asks for, and its absence limits this design (KNOWN_GAPS.md). Reason: a fresh context changes what the model sees as well as which model sees it, so D vs A would no longer isolate the model choice; it also adds a summary step that can drop a clue SWE tasks need later. Cost case for it: prompts reached 154,947 tokens with 0 compactions.

## 4. Switch-cost model
For the next call and the next 5 calls, staying vs switching, input side only (output is the same either way):
`cost = fresh tokens × (cache-write price if the provider charges one, else input price) + cached tokens × cache-read price`.
A tier's cache is assumed warm if it served a call within its cache lifetime (5 min, an assumption: neither provider publishes one for implicit caching) and holds what it last saw. Every decision record carries both estimates; every served call records the previous estimate next to the cost computed from the provider's reported usage. The tutorial's worked example (60,000 cached tokens, stay 3,000 vs switch 15,000 units) is a unit check.
**When a switch pays, at these prices** (worked from a held-out trace in RESULTS.md, "Switch economics, worked from a trace"):
- **Stepping up never pays on cost.** Gemini's full input price is 10× Nemotron's, and Gemini is cold after a switch. Held-out copier-org__copier-2646, turn 8: stay $0.000329 vs switch $0.003289 next call; $0.001845 vs $0.006605 over 5 calls. It switched because of the rule "8 turns without progress": +$0.00476 bought for quality.
- **Stepping down always pays.** Nemotron's full input price ($0.025/M) equals Gemini's cache-read price, so a switch down saves the 2,000 new tokens at Gemini's full price: $0.00045 per call, warm or cold. The "step-down must pay" check can therefore never block at these prices (KNOWN_GAPS.md).

## 5. What each switch loses
1. **The old model's cache**: the new model reads the whole prefix at full input price.
2. **Gemini's reasoning state for earlier tool calls**: Gemini 3.x requires a "thought signature" on every function call in the history and returns HTTP 400 for calls it did not write (`runs/D/2026-12-12__08-03-50`, call 9). After an NVIDIA→Google switch the router marks Nemotron's calls with Google's documented last-resort value `skip_thought_signature_validator`, which Google says may degrade performance. Each use is logged (`thought_signature_bypass`) and counted in the receipt. The opposite direction (Google→NVIDIA) needs nothing.
3. **This is a request rewrite outside sub-tasks**, the case the rubric scores lowest. What it changes: one field (`thoughtSignature`) on the first function call of each model turn that has none, in the outgoing request only. It does not change text, order or tool results, and it does not touch Pi's stored session. It writes the same bytes on every call, so Gemini's cache survives it: in D held-out, most Google calls after a rewrite read from cache; the misses are counted in RESULTS.md.

## 6. Compaction
Compaction rewrites the history, so it is treated as a cache reset. State the handler changes (`route.ts` lines 145–148): `last_call_ms` and `last_prompt` set to 0 for both tiers, so both count as cold and the next switch is priced with no cache on either side (switching costs nothing extra right after a compaction). Logged as `cache_reset`. State it does **not** change: `cache.prompt_tokens`, so the first projected prefix after a compaction still uses the pre-compaction size and is too high until the next call reports usage (KNOWN_GAPS.md). Compaction happened in 0 runs; the path is unit-tested only.

## 7. Failure handling (architecture page, tutors' guide)
- **429 / 503 / network:** Pi retries with backoff; `index.ts` paces Gemini, NIM paced to 15 requests/minute. A failed run whose last call ended in an error counts as infrastructure and is re-run once (F-D3).
- **413:** none. All runs: 565 × 429, 7 network, 6 × 503, 2 × 502, 1 × 400 (thought signature), 6 other (`results/analysis.json`). Largest prompt 154,947 tokens.
- **Install/build/setup:** Harbor retries crashed setups twice; setup and build time ×3; agent time unchanged.
- **Keys:** outside the repo; `run_config.sh` searches `runs/` for every key after every job.
- **Tested on real tasks:** Harbor SWE-rebench runs (`runs/`), not mock calls.
