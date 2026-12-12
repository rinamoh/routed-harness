# Tuning set and other experiments (NOT held-out)

**Scope.** Everything here is from the 8 tuning tasks (`TUNING_SET.md`) or from extra experiments; none of it is from the held-out tasks. Held-out results for A, B and the best configuration are in `RESULTS.md`, which contains held-out tasks only. Numbers come from `python3 scripts/analyze.py` (tables: `results/tuning_tables.md`; every trial: `results/analysis.json`). Prices, spend and the counting rule are as stated in `RESULTS.md`.

## 1. Tuning set: every configuration run (8 tasks)
| Config | Passed | Reference cost (8 tasks) | Cost per passed task | Opus 5 est. | Cache hit | Call latency median / p90 (s) | Switches | 150-call ceiling hit |
|---|---|---|---|---|---|---|---|---|
| A: Pi, always `gemini-3.1-flash-lite` | 3 / 8 | $0.4119 | $0.1373 | $8.05 | 0.48 | 3.3 / 7.7 | 0 | 0 |
| B: Pi, always Nemotron 3.5 Lightning | 3 / 8 | $0.3153 | $0.1051 | $12.21 | 0.94 | 3.5 / 21.5 | 0 | 2 |
| **D: routed, rules engine (best)** | 3 / 8 | **$0.3069** | **$0.1023** | $7.54 | 0.68 | 2.1 / 11.3 | 20 | 0 |
| E: routed, score engine | 3 / 8 | $0.4244 | $0.1415 | $13.38 | 0.89 | 2.8 / 17.7 | 13 | 0 |
| F: A's model in mini-swe-agent | 2 / 5 counted (3 never installed, twice) | $0.2327 (5 tasks) | $0.1164 | $4.52 | 0.73 | n/a (no per-call log) | – | – |

**F** (option "when to leave Pi"): on the 5 tasks where mini-swe-agent installed, it passed loguru-1425 and pyfakefs-1286, exactly A's outcome on those 5, for $0.2327 against A's $0.3130 on the same 5 tasks (−26%, Harbor token counts; F has no per-call log, so no latency or estimate check). The other 3 tasks failed to install mini-swe-agent within the (tripled) setup time on two attempts and are reported as infrastructure (`runs/F/2026-12-12__15-15-42`, `runs/F/2026-12-12__17-32-05`).

All of A, B, D and E solved the **same three tasks** (loguru-1425, pyfakefs-1286, python-sdk-1864). Latency excludes the router's own pacing waits but includes provider retry waits after 429s (565 rate-limit errors over all runs, almost all on NVIDIA NIM), which is why B and E have long p90s.


## 2. Best configuration
Rule F-D10, written before E finished: more passes, then lower cost per passed task, then fewer switches. The two routed configurations tie on passes (3 of 8 each); **D wins on cost per passed task ($0.1023 vs $0.1415 for E)**. Frozen as `frozen-v1` before the held-out draw.

## 3. Cost per passed task, split by token kind (tuning)
| Config | Passed | Cached input $/passed | Uncached input $/passed | Output $/passed | Total $/passed |
|---|---|---|---|---|---|
| A | 3 / 8 | 0.0102 | 0.1085 | 0.0186 | 0.1373 |
| B | 3 / 8 | 0.0944 | 0.0061 | 0.0047 | 0.1051 |
| **D** | 3 / 8 | 0.0189 | 0.0700 | 0.0134 | **0.1023** |
| E | 3 / 8 | 0.0788 | 0.0545 | 0.0082 | 0.1415 |
| F | 2 / 5 | 0.0208 | 0.0758 | 0.0197 | 0.1164 |

Uncached input is 79% of A's cost and 68% of D's; B's cost is 90% cached input (NIM gives no cache discount); output is 6–17% for the configurations Gemini serves and 4% for B. F uses Harbor's token counts (`n_cache_tokens`).

## 4. Paired differences against A (tuning)
| Config | Tasks | Mean difference in pass rate | 95% CI (paired bootstrap, seed 20261212) | Tasks where outcomes differ | Smallest detectable drop |
|---|---|---|---|---|---|
| B | 8 | 0.00 | [0.00, 0.00] | 0 | 0.70 |
| D | 8 | 0.00 | [0.00, 0.00] | 0 | 0.70 |
| E | 8 | 0.00 | [0.00, 0.00] | 0 | 0.70 |

With 8 paired tasks a pass-rate drop has to be about **70 points** before this design would detect it.

## 5. Estimates against reported usage (all D and E runs: tuning and held-out together)
Held-out-only figures are in `RESULTS.md` §4; tuning-only figures in `results/tuning_tables.md`.

| Config | Calls with an estimate | Estimated input cost | Reported input cost | Median abs. error | p90 | Switches checked | Estimate assumed cold, provider reported cache | Estimate assumed warm, provider reported none |
|---|---|---|---|---|---|---|---|---|
| D | 430 | $0.4894 | $0.6833 | 17% | 65% | 36 | 0 | 10 |
| E | 491 | $0.4260 | $0.4093 | 7% | 22% | 13 | 0 | 1 |

D's estimates run **28% low** in total; E's are within 4%. D's errors concentrate on calls right after a switch and on implicit-cache misses (10 of 36 switches: the estimate assumed the target still had the conversation cached, the provider reported no cached tokens). D's saving against A on tuning comes from the opening turns on the cheap model: the replay (REPLAY.md) shows the first step-up fired at exactly turn 8 by the "no progress" rule in 8 of 9 D traces.

## 6. Signature rewrite and cache (tuning and injection runs)
| Config / set | Google calls after a rewrite | Read cache | Missed: first call after a switch (cold, expected) | Missed: other |
|---|---|---|---|---|
| D / tuning | 151 | 121 | 11 | 19 |
| E / tuning | 38 | 25 | 8 | 5 |
| D-inject / tuning | 43 | 31 | 7 | 5 |
| D-inject / floor tasks | 69 | 49 | 5 | 15 |

## 7. Injection test, both runs (20-call cap)
| Run | Tasks | Decisions | Floor triggered | Decisions below a floor | Passed |
|---|---|---|---|---|---|
| v1 `runs/D-inject/2026-12-12__09-50-40` (tuning tasks) | 5 | 105 | 0 of 5 | 0 | 1 |
| v2 `runs/D-inject/2026-12-12__11-17-41` (tasks whose reference fix touches a floor path) | 5 | 95 | **5 of 5** | **0** | 3 |
v1 used tuning tasks and never reached a floor path, so it did not test the floor; v2 used tasks whose reference fix touches a floor path (`scripts/select_floor_tasks.py`). v2 is the one reported in `RESULTS.md` §6.

Latency per task on tuning (wall-clock, s; median / p90): A 232 / 1228, B 971 / 2117, D 210 / 814, E 1104 / 2000; D-inject v1 128 / 588, v2 95 / 154. F has no Pi session log.

## 8. Other configurations and checks
- **B0** (B on the stock Harbor adapter, no ceiling, 11 Dec): 3 of 7 counted tuning tasks; strands-agents used 506 calls, which led to the 150-call ceiling. Not used for comparisons.
- **Provider errors over all runs:** 565 × 429, 7 network, 6 × 503, 2 × 502, 1 × 400 (thought signature, fixed), 6 other; **no 413**; largest prompt 154,947 tokens; **0 compactions**.
- **Replay** of one policy change: REPLAY.md.
