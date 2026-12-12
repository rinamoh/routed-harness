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

D's estimates run **28% low** in total; E's are within 4%. D's errors concentrate on calls right after a switch and on implicit-cache misses (10 of 36 switches: the estimate assumed the target still had the conversation cached, the provider reported no cached tokens). **When a switch paid:** stepping up never paid on the next call (example, D smoke test: stay $0.000143 vs switch $0.00143; 5-call horizon $0.00092 vs $0.0040) and is made for quality; a step-down is only made when the 5-call horizon is cheaper after switching. D's saving against A on tuning comes from the opening turns on the cheap model: the replay (REPLAY.md) shows the first step-up fired at exactly turn 8 by the "no progress" rule in 8 of 9 D traces.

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
