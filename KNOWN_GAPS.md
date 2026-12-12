# Known gaps

Every assumption, limit and deviation I know of, disclosed before grading.

## Sample size
- Tuning set 8 tasks; held-out 5 tasks (the tutors' list). One task moves a pass rate by 12.5 or 20 points. The smallest detectable pass-rate drop at these sizes is computed in `results/tables.md` and is **capped at 100 points**, i.e. no realistic drop is detectable. Cost differences are reported per task with that caveat.
- One run per configuration per task (no repeats): run-to-run variance is not measured.

## Prices and spend
- Actual spend is $0 everywhere (free tiers). All costs are **reported tokens × published prices**, dated 11 Dec 2026 in `router/policy.json`. Opus 5 repricing is an estimate of the same tokens, not of what Opus 5 would have done.
- Nemotron 3.5 Lightning: no published cache-read price, so cached tokens are priced at the full input price (conservative for B and D).
- Cache lifetime 5 minutes for both providers is an assumption (implicit caching publishes none).
- Pi's catalogue lists NIM models at $0, so Harbor's `cost_usd` covers only Google calls; `analyze.py` and `receipt.json` add NIM at its published price.

## Free-tier effects on results
- NIM returned many 429s (10–64 per task on some runs); Pi retried. Waiting inflates latency and caused one `AgentTimeoutError` (E, llama_index). Latency figures subtract the router's own pacing waits but not provider retry waits.
- Gemini's free tier counts cached tokens toward its 250K tokens/minute limit (inferred from 11 Dec numbers), so A, D and E are paced; this affects latency, not outcomes.
- Two Google AI Studio projects (one account) were used to get two daily quotas; Google's free-tier terms were not checked in detail.

## Harness deviations (same for A, B, D, E)
- Custom Harbor adapter (subclass) instead of the stock Pi adapter: uploads the plugin, longer Pi retry backoff, Pi install retried in-container.
- 150-call ceiling per task (added after B's strands-agents run used 506 calls). B's first tuning runs (`runs/B/2026-12-11__14-57-02`, stock adapter, no ceiling) are reported as **B0**, not B.
- From 12 Dec: Harbor `--agent-setup-timeout-multiplier 3 --environment-build-timeout-multiplier 3` (setup and image builds only; agent time unchanged). Runs before that include setup timeouts, counted as infrastructure.
- `run_config.sh` was replaced while D's tuning job was running; the job finished, its leak check and summary were run by hand. Harbor arguments for D were identical in both script versions.

## Counting rules
- Infrastructure = Harbor exception, or a failed task whose final call ended in an error. Each infra task gets one re-run (F-D3). **Two corrections to `analyze.py` were made on 12 Dec before choosing the best configuration or running held-out:** (1) Harbor shortens long task names in folder names, which had put 2 tasks outside the tuning set; (2) a stop by our own call ceiling and any passed task are not infrastructure (B's pyfakefs pass had been excluded).
- D's pyfakefs smoke runs before the thought-signature fix are not counted (plugin failure, listed in FAILURES.md); the counted D pyfakefs run used router v1.0.1.

## Estimates
- D's next-call estimates total $0.191 against $0.267 computed from reported usage (**28% under**); median error 19%, 90th percentile 61% over 255 calls. E: $0.399 vs $0.384, median 7%, p90 22% over 448 calls (`results/analysis.json`, `estimate_check`). D's under-estimate comes mostly from calls just after a switch and from implicit-cache misses: in 5 of D's 21 checked switches the estimate assumed a warm cache and the provider reported none.
- The check covers every served call's next-call estimate; the "cache assumed cold but provider reported cache" test covers switch points only (34 in D and E).

## Not built or not measured
- **Sub-task routing with a fresh context** (requirement on levels of routing): not built. Only call-level routing exists.
- Thought-signature bypass: Google warns it may degrade Gemini's performance; not measured separately (no D run without it can reach the strong tier).
- Injection test v1 (`runs/D-inject/2026-12-12__09-50-40`) never triggered a floor; v2 used 5 tasks outside tuning/held-out whose reference fix touches a floor path (`scripts/select_floor_tasks.py`). Both reported.
- Compaction occurred in **0** runs (`runs_with_compaction` in `results/analysis.json`), so the cache-reset path is unit-tested only.
- Step-down after a long pause (cache expired) was not observed live.
