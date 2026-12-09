# PREDICTIONS

For each incident: the probability (0 to 1) that it happens during this week's tuning and held-out runs, with reasons. Committed on Wednesday 9 December 2026, before 21:00 UTC, and not edited after. Scored on Saturday against FAILURES.md with a Brier score (Brier 1950).

**What "happens" means here:** the incident's mechanism occurs in my own Harbor runs this week and changes what my plugin decides or records, whether or not anyone notices it at the time.

**State of my plugin today (9 Dec):** not built yet. The design for v0 is fixed: a policy file read once at start-up, a per-path floor that no engine can lower, decision records written as JSONL, and a stay-or-switch estimate that uses the cache fields Pi reports (`cacheRead`, `cacheWrite`). The reasons below use that design and what I observed in my runs on 9 Dec.

| Incident | Probability | Reasons |
|---|---|---|
| 1. Shallow reviews: policy field renamed, floor read as 0 | **0.10** | *Lower:* I write both the policy file and the plugin, so a field rename only happens if I change the policy schema mid-week. The loader will reject unknown keys and refuse to start without a floor, which turns a silent fallback into an error. *Higher:* I expect to change the policy file several times while tuning (Thursday–Friday). If the strict loader slips, a rename falls back silently. |
| 2. Cache read as zero: usage under a different field than the meter reads | **0.75** | *Higher:* it has already half-happened. In my 9 Dec session (O1), `cacheWrite` never appeared in 17 records and `cost` was 0 on every record. OpenRouter only returns cache writes for models with explicit cache-write pricing, so for the free models in my pool my stay-or-switch estimate will see 0 cache writes on calls that did write. *Lower:* the read side worked (`cacheRead` = 2,112), so the estimate is wrong on writes, not blind on reads. |
| 3. To be written | — | — |

**Why the spread:** incident 1 depends on a mistake I can prevent with one check in my own code. Incident 2 depends on what providers report, which I don't control, and my own runs already show the gap.
