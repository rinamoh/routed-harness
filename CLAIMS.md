# Claims

Each claim, how confident I am, and where the evidence is. "Tables" = `results/tables.md` and `results/analysis.json` produced by `scripts/analyze.py` from `runs/`.

| # | Claim | Confidence | Evidence |
|---|---|---|---|
| 1 | The plugin loads and routes inside Harbor's container on SWE-rebench tasks | High | first line of every D/E trace `agent/router/decisions.jsonl` (`router_loaded`); `runs/D/2026-12-12__08-14-09` (3 switches) |
| 2 | A model change made with `pi.setModel()` at the end of a turn takes effect on the next call | High | `runs/D/2026-12-12__08-03-50`: decision after call 8 low→high, call 9 served by Google; every D/E `served` record compares decided and served tier |
| 3 | Floors cannot be lowered by an engine or by text in the task | High (code), medium (live: 5 runs) | `router/decide.ts` applies floors after the engine; engines never receive the prompt (`router/engines.ts`); unit check "floor wins over engine advice"; injection v2: floor triggered 5/5, 0 decisions below it |
| 4 | A renamed or missing policy key, no floors, a <3× price gap or a single company stops the router from starting | High | `router/policy.ts`; unit checks "renamed key refuses", "no floors refuses", "price gap under 3x refuses" |
| 5 | On the tuning set, D solved the same tasks as A at **25% lower reference cost** ($0.3069 vs $0.4119; $0.1023 vs $0.1373 per passed task) | Medium on the number, **low** on generalising it (8 tasks, one run each) | Tables, tuning rows A and D |
| 6 | On the tuning set, D was **not** cheaper than always using the cheap model B in any meaningful way ($0.1023 vs $0.1051 per passed task) | Medium | Tables, tuning rows B and D |
| 7 | On held-out, D passed 2 of 5 against 1 of 5 for A and B; this difference is **not** distinguishable from chance | High (that it is not distinguishable) | Tables, held-out rows; paired CI [0.00, +0.60]; smallest detectable drop 89 points |
| 8 | On held-out, D cost **more** in total than A (+23%), and less per passed task only because of the extra pass | High | Tables, held-out rows; ytmusicapi-909 D run $0.26 |
| 9 | D's saving against A comes from running the opening turns on the cheap model, not from detecting hard moments | Medium | REPLAY.md: first step-up at exactly turn 8 by "no progress" in 8 of 9 D traces |
| 10 | The stay/switch estimates are close for E (median error 7%) and biased low for D (28% under in total) | High | Tables, estimate check; KNOWN_GAPS.md "Estimates" |
| 11 | Gemini's free tier counts cached tokens toward its 250K input-tokens/minute limit | Medium (inferred from one run's numbers, not documented) | `runs/2026-12-11__11-53-42`: 429 `GenerateContentInputTokensPerModelPerMinute` while uncached input over the whole run was 136,657 |
| 12 | Switching from an NVIDIA model to Gemini 3.x breaks the request (HTTP 400) unless earlier function calls get a thought signature; Google's documented bypass fixes it | High | `runs/D/2026-12-12__08-03-50` call 9; `runs/D/2026-12-12__08-14-09` (29 calls with the bypass, task passed) |
| 13 | Without a call ceiling, one free-tier run can consume tens of millions of tokens | High | `runs/B/2026-12-11__14-57-02`, strands-agents: 506 calls, 42.9M input tokens |
| 14 | Moving A's model from Pi to mini-swe-agent gave the same outcomes at 26% lower reference cost on the 5 tasks where mini-swe-agent installed; this does **not** show that leaving Pi is better (5 tasks, 3 more never ran) | Low | RESULTS.md §1; `runs/F/2026-12-12__15-15-42`, `runs/F/2026-12-12__17-32-05`; A's runs on the same 5 tasks |
| 15 | A stay/switch estimate in the traces can be recomputed by hand from the prefix, cache state and prices, and is close to what the provider then reported (held-out copier-2646, turn 8: estimate $0.003289, reported $0.003001, 9.6% high) | High for this record; the overall accuracy is claim 10 | RESULTS.md §4a; `traces/D/heldout/copier-org__copier-2646.jsonl` (decision turn 8 and the next `served` record) |
| 16 | At these prices a step-up never pays on input cost and a step-down always does ($0.00045 per call; output left out, as in the estimate), so the "step-down must pay" check never blocks | High (arithmetic from `router/policy.json` and `router/decide.ts`); confirmed live: 0 blocks | RESULTS.md §4a, §4b; `grep -rho "stepping down does not pay" traces/` = 0 |
| 17 | Uncached input is most of the cost wherever Gemini serves (62–79% for A and D); B's cost is 90–93% cached input because NIM gives no cache discount; output is under 17% everywhere | High | RESULTS.md §2a; `results/tables.md`, second table |
| 18 | The thought-signature rewrite does not stop Gemini's caching (311 of 405 following calls read cache; 40 of the misses are expected cold starts) and never changes Pi's stored session | Medium: 54 misses are unexplained and there is no pinned-Gemini per-call baseline | RESULTS.md §4b; `results/tables.md`, third table; 0 session files contain the bypass value |

**Weakest claim:** 5 (the 25% saving). It rests on 8 tasks, one run each, and the held-out set reverses the sign on total cost.
