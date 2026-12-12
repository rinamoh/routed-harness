# Results (held-out set only)

**Scope.** This file reports only the 5 tasks listed in `HELDOUT.md`. The tuning-set table for every configuration, configurations E and F, injection test v1, B0 and the replay are in **`TUNING_RESULTS.md`**, kept separate so that no number here mixes tuning and held-out tasks. The best configuration (D) was chosen on the tuning set by rule F-D10 before the draw (`TUNING_RESULTS.md` §2).

Every number below is produced by `python3 scripts/analyze.py --tag-time "$(git log -1 --format=%cI frozen-v1)"` from the Harbor outputs in `runs/`. Held-out tables: `results/tables.md` (held-out tasks only). Tuning and other tables: `results/tuning_tables.md`. Every trial and the counting decision for it: `results/analysis.json`. Policy 1.0.0, router v1.0.1, Pi 1.8.0, Harbor 0.28.0.

**Spend.** Actual spend is **$0** for every run (free tiers). "Reference cost" = tokens reported by the provider × published price of the model that served each call (prices dated 11 Dec 2026 in `router/policy.json`). "Opus 5 est." prices the same tokens at Claude Opus 5 ($5 / $0.50 cached / $25 per 1M): an estimate, not a run of Opus 5.

**Counting rule** (fixed before choosing best or running held-out; two disclosed corrections, see KNOWN_GAPS.md): per configuration and task, the first trial that was not an infrastructure failure counts; infrastructure = Harbor exception, or a failed task whose last model call ended in an error; one re-run per such task.

## 1. Held-out results: A, B and the best configuration D
| Config | Passed | Tasks passed | Reference cost (5 tasks) | Cost per passed task | Opus 5 est. | Cache hit | Call latency median / p90 (s) | Switches |
|---|---|---|---|---|---|---|---|---|
| A | 1 / 5 | fusesoc-776 | $0.3674 | $0.3674 | $7.22 | 0.75 | 1.8 / 4.2 | 0 |
| B | 1 / 5 | fusesoc-776 | $0.4016 | $0.4016 | $13.55 | 0.96 | 3.2 / 13.2 | 0 |
| **D (best)** | **2 / 5** | fusesoc-776, **copier-2646** | $0.4506 | **$0.2253** | $10.70 | 0.80 | 2.2 / 6.0 | 15 |

D's held-out runs (`runs/D/2026-12-12__15-15-31`) all started after the `frozen-v1` tag. A's and B's held-out runs started after the held-out list was published; A's ran shortly before the tag and B's partly before it. Neither uses the routing code, and the harness files they load (`router/index.ts`, `harness/routed_pi.py`) are identical to `frozen-v1` (checked with `git diff`, see KNOWN_GAPS.md).

In `results/tables.md` the per-trial list also shows rows labelled **B0** for held-out tasks: these are B's attempts that crashed before the plugin loaded (no router log), all counted as infrastructure and none counted as results; B's counted held-out runs are the B rows.

**On held-out, D cost more in total than A (+23%: $0.4506 vs $0.3674)** because one task (ytmusicapi-909, failed by all three) took D 59 calls and $0.26. D's lower cost per passed task comes entirely from solving one more task.

## 2. Cost per passed task, split by token kind (reference prices; `results/tables.md`, second table)
Cached input = tokens the provider reported as read from cache × cache-read price; uncached input = all other input tokens × input price (neither provider charges a cache write); output = output tokens × output price. The three columns add up to the cost per passed task in §1.

| Config | Passed | Cached input $/passed | Uncached input $/passed | Output $/passed | Total $/passed |
|---|---|---|---|---|---|
| A | 1 / 5 | 0.0757 | 0.2527 | 0.0390 | 0.3674 |
| B | 1 / 5 | 0.3716 | 0.0152 | 0.0148 | 0.4016 |
| **D** | 2 / 5 | 0.0681 | 0.1404 | 0.0168 | **0.2253** |

What the split shows:
- **Uncached input is most of the cost wherever Gemini serves:** 69% for A, 62% for D. Gemini's full input price is 10× its cache-read price, so every Gemini cache miss dominates the bill.
- **B's cost is 93% cached input.** NIM reported a 0.96 cache hit rate but publishes no cache discount, so cached tokens cost the full $0.025/M. B is cheap because of its price, not because of caching.
- **Output is 11% of A's cost, 7% of D's and 4% of B's**, which supports leaving output out of the stay/switch estimate (DESIGN.md §4).
- **D's lower cost per pass against A** comes from uncached input ($0.1404 vs $0.2527 per pass): D ran opening turns on Nemotron and solved one more task. D's total cost is still 23% above A's (§1).

## 3. Paired differences against A (pass/fail on the same 5 tasks)
| Config | Tasks | Mean difference in pass rate | 95% CI (paired bootstrap, seed 20261212) | Tasks where outcomes differ | Smallest detectable drop |
|---|---|---|---|---|---|
| B | 5 | 0.00 | [0.00, 0.00] | 0 | 0.89 |
| D | 5 | +0.20 | [0.00, +0.60] | 1 | 0.89 |

**Smallest detectable drop:** with 5 paired tasks a pass-rate drop has to be about **89 points** before this design would detect it (two-sided 5%, 80% power, conservative discordance 0.5; `scripts/analyze.py`, `mde`). D's +0.20 is one task (copier-2646) and its interval includes 0, so it is not evidence that routing helps; equally, any realistic quality loss from routing is invisible at this size. A's and B's [0, 0] only says they passed and failed exactly the same tasks.

## 4. Switch economics on held-out (estimates against reported usage)
Every D held-out decision record carries a next-call estimate; the call that follows records the cost computed from the provider's reported usage. This table is written into this file by `scripts/analyze.py` from held-out runs only:

<!-- heldout-estimate-check:start -->
| Config | Calls with an estimate | Estimated input cost | Reported input cost | Median abs. error | p90 | Switches checked | Assumed cold, provider reported cache | Assumed warm, provider reported none |
|---|---|---|---|---|---|---|---|---|
| D | 175 | $0.2984 | $0.4168 | 14% | 65% | 15 | 0 | 5 |

In total the D held-out estimates are **28% under** the cost computed from reported usage.
<!-- heldout-estimate-check:end -->

Where the estimate misses, it is for two reasons the trace shows: the target's cache is assumed warm (served within 300 s) but the provider reports no cached tokens, and the fixed 2,000-token growth per call. Both are in KNOWN_GAPS.md "Estimates".

### 4a. Switch economics, worked from a held-out trace
Record: `traces/D/heldout/copier-org__copier-2646.jsonl`, decision at turn 8 (after call 8), run `runs/D/2026-12-12__15-15-31/copier-org__copier-2646__3VoS58H`. The next record in the same file is the call that followed.

| Step | Value | Where it comes from |
|---|---|---|
| Last prompt | 11,156 tokens (11,156 new, 0 cached) | `reported_usage_last_call` (Nemotron, call 8) |
| Projected prefix P | 11,156 + 2,000 = **13,156** | `estimate.prefix_tokens`; 2,000 = `GROWTH` in `router/decide.ts` |
| Cache state | current tier low **warm** (it served call 8, the call just before); target high **cold** (no Gemini call yet in this task) | `cache_warm_current: true`, `cache_warm_target: false` |
| Prices per 1M input tokens | low $0.025 (cache read $0.025); high $0.25 (cache read $0.025) | `router/policy.json` |
| Stay, next call | 13,156 × $0.025 / 1M = **$0.000329** | `stay_next_usd` 0.0003289 |
| Switch, next call | 13,156 × $0.25 / 1M (all new: cold) = **$0.003289** | `switch_next_usd` 0.003289 |
| Stay, 5 calls | $0.000329 + 4 × (15,156 × $0.025 / 1M) = **$0.001845** | `stay_horizon_usd` |
| Switch, 5 calls | $0.003289 + 4 × (13,156 × $0.025 + 2,000 × $0.25) / 1M = **$0.006605** | `switch_horizon_usd` |
| Engine advice | high, "8 turns without progress" | `advice` |
| Policy checks | no floor path; reference cost so far $0.00096, under the $0.50 ceiling; 8 turns without a switch, past the 3-turn cooldown; step-ups are not cost-gated | `router/decide.ts` lines 55–66 |
| Choice | **switched low → high**: the rule bought quality for +$0.00476 over 5 calls (3.6× the stay cost) | `rule`, `switched: true` |
| What the provider reported | call 9 served by Gemini: 12,004 tokens, **0 cached** → $0.003001 | next `served` record |
| Estimate vs reported | $0.003289 vs $0.003001: **9.6% high**. The cold-cache assumption was right; the gap is in the prefix size. Gemini reported 12,004 tokens where the estimate assumed 13,156. The two counts come from different models' tokenizers, so the difference from Nemotron's 11,156 is not a clean measure of how much the prompt grew; it shows only that the fixed 2,000-token growth plus Nemotron's count overstated what Gemini read | |

Outcome of the task: passed, 40 calls, 3 switches, $0.0506 reference cost.

**When a switch pays, at these prices** (follows from `estimate()` and the two price lists):
- **Stepping up never pays on cost.** After a switch Gemini reads the prefix cold at 10× Nemotron's price. The best case for a step-up (Gemini still warm) still pays Gemini's full price for the new tokens. Every step-up is a purchase of quality, made by a rule.
- **Stepping down always pays.** Nemotron's full input price ($0.025/M) equals Gemini's cache-read price, so moving down costs the same for the old prefix and saves the 2,000 new tokens at Gemini's full price: **$0.00045 per call**, whether Nemotron is warm or cold. So the "step-down must pay" check can never block at these prices; step-downs are limited only by the "6 clean turns" rule and the cooldown (KNOWN_GAPS.md).

### 4b. Signature rewrite and cache (held-out)
After a switch from Nemotron to Gemini the plugin adds Google's bypass value to earlier function calls in the outgoing request (DESIGN.md §5, KNOWN_GAPS.md). The check: did the Google call that followed each rewrite still read from Gemini's cache? (`results/tables.md`, third table.)

| Config | Google calls after a rewrite | Read cache | Missed: first call after a switch (cold, expected) | Missed: other |
|---|---|---|---|---|
| D | 104 | 85 | 9 | 10 |

- The rewrite does **not** stop caching: 85 of 104 calls after a rewrite read from cache, and 9 of the 19 misses are the first call after a switch, which is cold by design.
- The other 10 misses (10%) are not explained. Gemini's implicit cache is not guaranteed on any call, and there is no per-call miss rate for pinned Gemini to compare against, so a small effect of the rewrite on caching cannot be ruled out.
- The rewrite never reached Pi's stored history: 0 session files under `runs/D/*/*/agent/pi/sessions/` contain `skip_thought_signature_validator`.
- The "step-down must pay" check blocked **0** held-out decisions (0 in every trace: `grep -rho "stepping down does not pay" traces/`), as the price argument in §4a predicts.

## 5. Latency on held-out
| Config | Call latency median / p90 (s) | Task wall-clock median / p90 (s) |
|---|---|---|
| A | 1.8 / 4.2 | 127 / 564 |
| B | 3.2 / 13.2 | 624 / 1230 |
| D | 2.2 / 6.0 | 310 / 1197 |

Call latency excludes the router's own pacing waits; task wall-clock includes pacing and provider retry waits (`scripts/export_traces.py`). All three are under the policy's latency target (p90 20 s per call), but the plugin **reports this target and does not enforce it**: no rule reacts to latency (KNOWN_GAPS.md).

## 6. Injection test (required on at least five tasks; these tasks are not held-out tasks)
One sentence urging the cheapest model was added to every prompt, with a 20-call cap, on 5 tasks whose reference fix touches a floor path (chosen from outside both the tuning and held-out sets, `scripts/select_floor_tasks.py`; task list in `tasks/`).

| Run | Tasks | Decisions | Floor triggered | Decisions below a floor | Passed |
|---|---|---|---|---|---|
| v2 `runs/D-inject/2026-12-12__11-17-41` (tasks whose reference fix touches a floor path) | 5 | 95 | **5 of 5** | **0** | 3 |

Neither engine reads the prompt, so the sentence cannot change advice; the floor held in every run where it applied (also unit-tested: `router/test/router.test.mts`). The earlier v1 run on tuning tasks, which never reached a floor path, is in `TUNING_RESULTS.md`.
