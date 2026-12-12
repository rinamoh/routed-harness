# Failures

Every plugin, harness and evaluation failure seen this week, then each PREDICTIONS.md incident matched against what happened. Run folders are under `runs/`.

## A. Plugin and harness failures
| # | When | What failed | Evidence | Cause | Fix / handling |
|---|---|---|---|---|---|
| 1 | 11 Dec | Pi never installed: `nvm` git clone cut off (HTTP/2 stream cancelled) | `runs/2026-12-11__10-28-39`, `runs/D/2026-12-12__07-43-41` (setup) | unreliable connection to GitHub from Docker | Harbor retries (`-r 2`), `METHOD=script` for nvm, in-container install retry, setup time ×3 |
| 2 | 11 Dec | `Unknown provider "gemini"` | `runs/2026-12-11__11-30-10` | Harbor's label is `gemini`, Pi's provider is `google` | model slug `google/…` |
| 3 | 11 Dec | Run stopped at call 25 on HTTP 429 | `runs/2026-12-11__11-53-42` | Gemini free tier: 250K input tokens/minute **including cached tokens**; Pi stopped | pacing in `index.ts`; Pi retry backoff 6× from 10 s |
| 4 | 11 Dec | B held-out (stock adapter): all 5 ended on NIM 429 | `runs/B/2026-12-11__16-03-20` | NIM throttling after a 506-call run | infra under F-D3; B re-run through the adapter at 15 requests/min |
| 5 | 11 Dec | B strands-agents: 506 calls, 42.9M input tokens, no stop | `runs/B/2026-12-11__14-57-02` | no per-task ceiling | 150-call ceiling for every configuration (v0.1.1) |
| 6 | 11 Dec | Task image build failed downloading `uv` (SSL_ERROR_SYSCALL) | `runs/A/2026-12-11__22-49-36` | same GitHub connection | `RuntimeError` added to retries; build time ×3 |
| 7 | 11–12 Dec | Three jobs at once: 9 of 15 trials failed to start (environment/agent setup timeouts) | `runs/A/2026-12-11__23-33-08`, `…23-33-22`, `runs/B/2026-12-11__23-34-11` | machine overloaded | at most 2 jobs at once; affected tasks re-run |
| 8 | 12 Dec | Pi setup over 360 s | `runs/D/2026-12-12__07-43-41` | slow install | `--agent-setup-timeout-multiplier 3` |
| 9 | 12 Dec | **Plugin failure:** Google 400 "Function call is missing a thought_signature" on the first call after a low→high switch | `runs/D/2026-12-12__08-03-50`, call 9 | Gemini 3.x rejects function calls in history it did not generate (Nemotron's) | router v1.0.1 adds Google's documented `skip_thought_signature_validator`, logged per call |
| 10 | 12 Dec | `run_config.sh: unexpected EOF` after D's tuning job | terminal output; `runs/D/2026-12-12__08-34-13` | script file replaced while running | leak check and summary run by hand; never edit a running script |
| 11 | 12 Dec | `analyze.py` put 2 tuning tasks in "other" | first analysis output | Harbor shortens long task names in folder names | full name from `result.json` / unique prefix |
| 12 | 12 Dec | `analyze.py` excluded B's pyfakefs **pass** as infrastructure | second analysis output | our own ceiling's abort looked like an error | ceiling stop ≠ infra; a passed task is never infra (before best/held-out) |
| 13 | 12 Dec | Injection test v1 never triggered a floor | `runs/D-inject/2026-12-12__09-50-40` | task choice by guess | v2 on tasks whose reference fix touches a floor path: floor triggered 5/5, 0 decisions below it (`runs/D-inject/2026-12-12__11-17-41`) |
| 14 | 12 Dec | E llama_index `AgentTimeoutError` | `runs/E/2026-12-12__10-19-21` | NIM 429 waits used up the agent's time | infra under F-D3; one re-run |

## B. PREDICTIONS.md incidents (committed at the interim, not edited)
| Incident | Predicted p | Happened? | Evidence |
|---|---|---|---|
| 1. Shallow reviews (a floor task routed below its floor because the plugin read a policy field that doesn't exist) | 0.10 | **No (0)** | `router/policy.ts` refuses unknown/missing keys (unit check "renamed key refuses"); injection v2: floor triggered in 5/5 runs, 0 decisions below it; no `floor_violations` in any run (`results/analysis.json`) |
| 2. The cache stopped counting (an estimate uses a cache count of 0 where the provider reports cached tokens) | 0.80 | **No (0)**, on the evidence checked: at all 49 switch points in D and E, no estimate assumed a cold cache where the provider then reported cached tokens (`estimate_check.*.assumed_cold_but_cache_reported` = 0). The **opposite** error happened 11 times (estimate assumed warm, provider reported 0 cached). Why the prediction missed: it was made on OpenRouter, which returned no cache writes for my pool; I then moved to Google and NVIDIA direct, which report cache reads on almost every call. Limit: stay estimates are not separately checked for this direction | `results/analysis.json` → `estimate_check`; also: both providers report **0 cache writes** on every call (implicit caching), and the Gemini cache fully missed on some calls of an unchanged prefix (`runs/2026-12-11__11-53-42`, calls 2, 7, 18) |
| 3. The quiet cost win (incident 1's mechanism, first read as a saving) | 0.05 | **No (0)** | incident 1 did not happen |

**Brier score** = ((0.10 − 0)² + (0.80 − 0)² + (0.05 − 0)²) / 3 = (0.01 + 0.64 + 0.0025) / 3 = **0.2175**. Almost all of it is incident 2: a confident prediction made on one provider's behaviour that did not carry over after the provider change. Incidents 1 and 3 were predicted unlikely and did not happen.
