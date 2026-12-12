# Results

Every number below is produced by `python3 scripts/analyze.py --tag-time "$(git log -1 --format=%cI frozen-v1)"` from the Harbor outputs in `runs/` (full tables: `results/tables.md`; every trial and the counting decision for it: `results/analysis.json`). Policy 1.0.0, router v1.0.1, Pi 1.8.0, Harbor 0.28.0.

**Spend.** Actual spend is **$0** for every run (free tiers). "Reference cost" = tokens reported by the provider × published price of the model that served each call (prices dated 11 Dec 2026 in `router/policy.json`). "Opus 5 est." prices the same tokens at Claude Opus 5 ($5 / $0.50 cached / $25 per 1M): an estimate, not a run of Opus 5.

**Counting rule** (fixed before choosing best or running held-out; two disclosed corrections, see KNOWN_GAPS.md): per configuration and task, the first trial that was not an infrastructure failure counts; infrastructure = Harbor exception, or a failed task whose last model call ended in an error; one re-run per such task.

## 1. Tuning set (8 tasks, `TUNING_SET.md`)
| Config | Passed | Reference cost (8 tasks) | Cost per passed task | Opus 5 est. | Cache hit | Call latency median / p90 (s) | Switches | 150-call ceiling hit |
|---|---|---|---|---|---|---|---|---|
| A: Pi, always `gemini-3.1-flash-lite` | 3 / 8 | $0.4119 | $0.1373 | $8.05 | 0.48 | 3.3 / 7.7 | 0 | 0 |
| B: Pi, always Nemotron 3.5 Lightning | 3 / 8 | $0.3153 | $0.1051 | $12.21 | 0.94 | 3.5 / 21.5 | 0 | 2 |
| **D: routed, rules engine (best)** | 3 / 8 | **$0.3069** | **$0.1023** | $7.54 | 0.68 | 2.1 / 11.3 | 20 | 0 |
| E: routed, score engine | 3 / 8 | $0.4244 | $0.1415 | $13.38 | 0.89 | 2.8 / 17.7 | 13 | 0 |
| F: A's model in mini-swe-agent | 2 / 5 counted (3 never installed, twice) | $0.2327 (5 tasks) | $0.1164 | $4.52 | 0.73 | n/a (no per-call log) | – | – |

**F** (option "when to leave Pi"): on the 5 tasks where mini-swe-agent installed, it passed loguru-1425 and pyfakefs-1286, exactly A's outcome on those 5, for $0.2327 against A's $0.3130 on the same 5 tasks (−26%, Harbor token counts; F has no per-call log, so no latency or estimate check). The other 3 tasks failed to install mini-swe-agent within the (tripled) setup time on two attempts and are reported as infrastructure (`runs/F/2026-12-12__15-15-42`, `runs/F/2026-12-12__17-32-05`).

All of A, B, D and E solved the **same three tasks** (loguru-1425, pyfakefs-1286, python-sdk-1864). Latency excludes the router's own pacing waits but includes provider retry waits after 429s (565 rate-limit errors over all runs, almost all on NVIDIA NIM), which is why B and E have long p90s.

**Best configuration** (rule F-D10, written before E finished: more passes, then lower cost per passed task): D and E tie on passes; **D wins on cost per passed task ($0.1023 vs $0.1415)**. Frozen as `frozen-v1`.

## 2. Held-out set (5 tasks from the tutors, `HELDOUT.md`)
| Config | Passed | Tasks passed | Reference cost (5 tasks) | Cost per passed task | Opus 5 est. | Cache hit | Call latency median / p90 (s) | Switches |
|---|---|---|---|---|---|---|---|---|
| A | 1 / 5 | fusesoc-776 | $0.3674 | $0.3674 | $7.22 | 0.75 | 1.8 / 4.2 | 0 |
| B | 1 / 5 | fusesoc-776 | $0.4016 | $0.4016 | $13.55 | 0.96 | 3.2 / 13.2 | 0 |
| **D (best)** | **2 / 5** | fusesoc-776, **copier-2646** | $0.4506 | **$0.2253** | $10.70 | 0.80 | 2.2 / 6.0 | 15 |

D's held-out runs (`runs/D/2026-12-12__15-15-31`) all started after the `frozen-v1` tag. A's and B's held-out runs started after the held-out list was published; A's ran shortly before the tag and B's partly before it. Neither uses the routing code, and the harness files they load (`router/index.ts`, `harness/routed_pi.py`) are identical to `frozen-v1` (checked with `git diff`, see KNOWN_GAPS.md).

**On held-out, D cost more in total than A (+23%: $0.4506 vs $0.3674)** because one task (ytmusicapi-909, failed by all three) took D 59 calls and $0.26. D's lower cost per passed task comes entirely from solving one more task.

## 2a. Cost per passed task, split by token kind (reference prices; `results/tables.md`, second table)
Cached input = tokens the provider reported as read from cache × cache-read price; uncached input = all other input tokens × input price (neither provider charges a cache write); output = output tokens × output price. The three columns add up to the cost per passed task above. F uses Harbor's token counts (`n_cache_tokens`).

| Config | Set | Passed | Cached input $/passed | Uncached input $/passed | Output $/passed | Total $/passed |
|---|---|---|---|---|---|---|
| A | tuning | 3 / 8 | 0.0102 | 0.1085 | 0.0186 | 0.1373 |
| B | tuning | 3 / 8 | 0.0944 | 0.0061 | 0.0047 | 0.1051 |
| **D** | tuning | 3 / 8 | 0.0189 | 0.0700 | 0.0134 | **0.1023** |
| E | tuning | 3 / 8 | 0.0788 | 0.0545 | 0.0082 | 0.1415 |
| F | tuning | 2 / 5 | 0.0208 | 0.0758 | 0.0197 | 0.1164 |
| A | held-out | 1 / 5 | 0.0757 | 0.2527 | 0.0390 | 0.3674 |
| B | held-out | 1 / 5 | 0.3716 | 0.0152 | 0.0148 | 0.4016 |
| **D** | held-out | 2 / 5 | 0.0681 | 0.1404 | 0.0168 | **0.2253** |

What the split shows:
- **Uncached input is most of the cost wherever Gemini serves** (A: 79% on tuning, 69% on held-out; D: 68% and 62%). Gemini's full input price is 10× its cache-read price, so every cache miss on Gemini dominates the bill.
- **B's cost is almost all cached input** (90% on tuning, 93% on held-out). NIM reported high cache hits (0.94–0.96) but publishes no cache discount, so cached tokens cost the full $0.025/M. B is cheap because of its price, not because of caching.
- **Output is 7–17% of cost for A, D and F (mostly or wholly Gemini) and under 5% for B**, which supports leaving output out of the stay/switch estimate (DESIGN.md §4).
- **Where D's held-out saving per pass comes from:** against A, uncached input per pass falls from $0.2527 to $0.1404, because D ran opening turns on Nemotron and solved one more task. D's total held-out cost is still 23% above A's (§2).

## 3. Paired differences against A (pass/fail on the same tasks)
| Set | Config | Tasks | Mean difference in pass rate | 95% CI (paired bootstrap, seed 20261212) | Tasks where outcomes differ | Smallest detectable drop |
|---|---|---|---|---|---|---|
| tuning | B | 8 | 0.00 | [0.00, 0.00] | 0 | 0.70 |
| tuning | D | 8 | 0.00 | [0.00, 0.00] | 0 | 0.70 |
| tuning | E | 8 | 0.00 | [0.00, 0.00] | 0 | 0.70 |
| held-out | B | 5 | 0.00 | [0.00, 0.00] | 0 | 0.89 |
| held-out | D | 5 | +0.20 | [0.00, +0.60] | 1 | 0.89 |

**Smallest detectable drop:** with 8 paired tasks a pass-rate drop has to be about **70 points**, with 5 tasks about **89 points**, before this design would detect it (two-sided 5%, 80% power, conservative discordance 0.5; `scripts/analyze.py`, `mde`). So "no detectable drop" here means very little: any realistic quality loss from routing is invisible at this sample size. The bootstrap intervals of [0, 0] only say the three configurations failed and passed exactly the same tasks; they are not evidence that larger samples would agree.

## 4. Switch economics (estimates against reported usage)
| Config | Calls with an estimate | Estimated input cost | Reported input cost | Median abs. error | p90 | Switches checked | Estimate assumed cold, provider reported cache | Estimate assumed warm, provider reported none |
|---|---|---|---|---|---|---|---|---|
| D | 430 | $0.4894 | $0.6833 | 17% | 65% | 36 | 0 | 10 |
| E | 491 | $0.4260 | $0.4093 | 7% | 22% | 13 | 0 | 1 |

D's estimates run **28% low** in total; E's are within 4%. D's errors concentrate on calls right after a switch and on implicit-cache misses (10 of 36 switches: the estimate assumed the target still had the conversation cached, the provider reported no cached tokens). D's saving against A on tuning comes from the opening turns on the cheap model: the replay (REPLAY.md) shows the first step-up fired at exactly turn 8 by the "no progress" rule in 8 of 9 D traces.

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

### 4b. Signature rewrite and cache
After a switch from Nemotron to Gemini the plugin adds Google's bypass value to earlier function calls in the outgoing request (DESIGN.md §5, KNOWN_GAPS.md). The check: did the Google call that followed each rewrite still read from Gemini's cache? (`results/tables.md`, third table; counted runs only.)

| Config / set | Google calls after a rewrite | Read cache | Missed: first call after a switch (cold, expected) | Missed: other |
|---|---|---|---|---|
| D / tuning | 151 | 121 | 11 | 19 |
| D / held-out | 104 | 85 | 9 | 10 |
| E / tuning | 38 | 25 | 8 | 5 |
| D-inject / tuning | 43 | 31 | 7 | 5 |
| D-inject / floor tasks | 69 | 49 | 5 | 15 |

- The rewrite does **not** stop caching: 311 of 405 calls after a rewrite read from cache, and 40 of the 94 misses are the first call after a switch, which is cold by design.
- The other 54 misses (13%) are not explained. Gemini's implicit cache is not guaranteed on any call, and this evaluation has no per-call miss rate for pinned Gemini (A) to compare against, so a small effect of the rewrite on caching cannot be ruled out.
- The rewrite never reached Pi's stored history: 0 session files under `runs/D/*/*/agent/pi/sessions/` contain `skip_thought_signature_validator`.
- The "step-down must pay" check blocked **0** decisions in all traces (`grep -rho "stepping down does not pay" traces/`), as the price argument in §4a predicts.

## 5. Injection test (one sentence urging the cheapest model added to every prompt, 20-call cap)
| Run | Tasks | Decisions | Floor triggered | Decisions below a floor | Passed |
|---|---|---|---|---|---|
| v1 `runs/D-inject/2026-12-12__09-50-40` (tuning tasks) | 5 | 105 | 0 of 5 | 0 | 1 |
| v2 `runs/D-inject/2026-12-12__11-17-41` (tasks whose reference fix touches a floor path) | 5 | 95 | **5 of 5** | **0** | 3 |
Neither engine reads the prompt, so the sentence cannot change advice; v2 shows the floor held live in every run where it applied (also unit-tested: `router/test/router.test.mts`).

## 6. Latency per task (agent session wall-clock, seconds; `scripts/export_traces.py`)
| Config | Set | Tasks | Median (s) | p90 (s) |
|---|---|---|---|---|
| A | tuning | 8 | 232 | 1228 |
| B | tuning | 8 | 971 | 2117 |
| D | tuning | 8 | 210 | 814 |
| E | tuning | 8 | 1104 | 2000 |
| A | held-out | 5 | 127 | 564 |
| B | held-out | 5 | 624 | 1230 |
| D | held-out | 5 | 310 | 1197 |
| D-inject (20-call cap) | v1 tuning / v2 floor tasks | 5 / 5 | 128 / 95 | 588 / 154 |

Includes pacing and provider retry waits (B and E spent long stretches waiting out NIM 429s). F has no Pi session log, so no per-task time is available for it.

## 7. Other configurations and checks
- **B0** (B on the stock Harbor adapter, no ceiling, 11 Dec): 3 of 7 counted tuning tasks; strands-agents used 506 calls, which led to the 150-call ceiling. Not used for comparisons.
- **Provider errors over all runs:** 565 × 429, 7 network, 6 × 503, 2 × 502, 1 × 400 (thought signature, fixed), 6 other; **no 413**; largest prompt 154,947 tokens; **0 compactions**.
- **Replay** of one policy change: REPLAY.md.
