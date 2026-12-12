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
- The planned tag `baseline-harness-v0.1.1` was never created (the tag command did not run); the harness version used by the baseline runs is identified by its commit message "Adapter + extension v0.1.1".
- F (mini-swe-agent) failed to install within the tripled setup time on 3 of 8 tuning tasks, on both attempts; F is compared with A on the remaining 5 only.
- From 12 Dec: Harbor `--agent-setup-timeout-multiplier 3 --environment-build-timeout-multiplier 3` (setup and image builds only; agent time unchanged). Runs before that include setup timeouts, counted as infrastructure.
- `run_config.sh` was replaced while D's tuning job was running; the job finished, its leak check and summary were run by hand. Harbor arguments for D were identical in both script versions.

## Counting rules
- Infrastructure = Harbor exception, or a failed task whose final call ended in an error. Each infra task gets one re-run (F-D3). **Two corrections to `analyze.py` were made on 12 Dec before choosing the best configuration or running held-out:** (1) Harbor shortens long task names in folder names, which had put 2 tasks outside the tuning set; (2) a stop by our own call ceiling and any passed task are not infrastructure (B's pyfakefs pass had been excluded).
- D's pyfakefs smoke runs before the thought-signature fix are not counted (plugin failure, listed in FAILURES.md); the counted D pyfakefs run used router v1.0.1.

## Estimates
- D's next-call estimates total $0.4894 against $0.6833 computed from reported usage (**28% under**); median error 17%, 90th percentile 65% over 430 calls. E: $0.4260 vs $0.4093, median 7%, p90 22% over 491 calls (`results/tables.md`, estimate check). D's under-estimate comes mostly from calls just after a switch and from implicit-cache misses: in 10 of D's 36 checked switches the estimate assumed a warm cache and the provider reported none.
- The "cache assumed cold but provider reported cache" test covers switch points only (49 in D and E); stay estimates are not separately checked in that direction.

## Held-out timing
- D's (best) held-out runs all started after `frozen-v1`. A's held-out runs (`runs/A/2026-12-12__14-12-51`, 11:12–11:47 UTC) and B's counted runs for hermes-webui and ytmusicapi (`runs/B/2026-12-11__23-34-11`, overnight) started after the held-out list was posted (11 Dec) but before the tag; B's other three (`runs/B/2026-12-12__16-23-14`) started after it. They load no routing code. Between the commit "Adapter + extension v0.1.1" and `frozen-v1`, `router/index.ts` is unchanged and `harness/routed_pi.py` changed in 10 lines (7 added, 3 removed: the docstring and `build_cli_flags`, which adds `route.ts` only when `ROUTER_CONFIG` is D or E), so A's and B's start command is the same in both versions (`git diff --stat`, 12 Dec).
- For hermes-webui and ytmusicapi, B's counted held-out runs are the overnight ones (paced at 30 requests/min, before the change to 15); the 12 Dec re-runs of those two tasks also failed, so B's count is the same either way.

## Traces and /route
- `traces/` was exported on 12 Dec, after the runs, by `scripts/export_traces.py`: each counted graded run's router log with the task outcome added (the outcome is only known after Harbor's verifier runs). The original logs stay unchanged in `runs/…/agent/router/decisions.jsonl`.
- `/route` is an interactive Pi command and cannot be typed in a headless Harbor run, so no run contains its live output. `traces/<config>/<set>/<task>.route.txt` applies the `/route` wording from `router/route.ts` to every recorded decision. `receipt.json` in each routed run is written by the plugin itself.

## Not built or not measured
- **Sub-task routing with a fresh context** (the brief's second level of routing): **not built**. Only call-level routing exists, so there are no sub-task specs in `traces/`. This limits the context-integrity criterion. Why it was not added (DESIGN.md §3): it would change what the model sees as well as which model sees it, so D vs A would no longer compare models alone. It cannot be added now without changing the plugin after `frozen-v1`, which would void the held-out results.
- **The plugin rewrites the request outside sub-tasks.** After a low → high switch, `before_provider_request` adds Google's bypass value `skip_thought_signature_validator` to the first function call of each earlier model turn that has no signature (`router/route.ts` lines 30–40, 84–94). Only that field changes, in the outgoing request; text, order and tool results do not. Because the same bytes are written every call, Gemini's cache still works afterwards (counts in RESULTS.md, "Signature rewrite and cache"). Not removable after the tag: without it every step-up fails with HTTP 400.
- Thought-signature bypass: Google warns it may degrade Gemini's performance; not measured separately (no D run without it can reach the strong tier).
- **The latency target is reported, not enforced.** `router/policy.json` sets `latency_target_s_per_call_p90: 20`, and `router/policy.ts` checks that the key exists, but no rule in `router/decide.ts` or `router/engines.ts` uses it, so a slow model is never routed away from. On held-out every configuration stayed under it (p90 per call 4.2 / 13.2 / 6.0 s for A / B / D, RESULTS.md §5), so it would not have fired; it cannot be added after `frozen-v1`.
- **The "step-down must pay" check is inert at these prices.** Nemotron's full input price equals Gemini's cache-read price ($0.025/M), so a step-down is always cheaper over 5 calls and the check can never block one (RESULTS.md §4a). The rule would bind only with a price list where the cheap model's input costs more than the strong model's cache read.
- **Compaction leaves one value stale.** The `session_compact` handler resets both tiers' cache state but not `cache.prompt_tokens`, so the first projected prefix after a compaction uses the pre-compaction size and overstates the next call's cost (`router/route.ts` lines 145–148). No run compacted, so this never affected a recorded estimate.
- Injection test v1 (`runs/D-inject/2026-12-12__09-50-40`) never triggered a floor; v2 used 5 tasks outside tuning/held-out whose reference fix touches a floor path (`scripts/select_floor_tasks.py`). Both reported.
- Compaction occurred in **0** runs (`runs_with_compaction` in `results/analysis.json`), so the cache-reset path is unit-tested only.
- Step-down after a long pause (cache expired) was not observed live.
