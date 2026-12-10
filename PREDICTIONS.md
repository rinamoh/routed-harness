# PREDICTIONS

For each incident: the probability (0 to 1) that it happens during this week's tuning and held-out runs, with reasons. Committed before the interim deadline and not edited afterwards. Scored on Saturday against FAILURES.md with a Brier score (Brier 1950).

## What "happens" means for each incident
An incident **happens** if its mechanism occurs in my own Harbor runs this week **and** changes what my plugin decides or records, whether or not anyone notices at the time:
- **Incident 1 (Shallow reviews):** at least one task on a floor path is routed below its floor because the plugin read a policy field that doesn't exist.
- **Incident 2 (The cache stopped counting):** at least one cost or switch estimate my plugin logs uses a cache count of 0 (read or write) on a call where the provider's own usage or price sheet shows a non-zero cached amount.
- **Incident 3 (The quiet cost win):** incident 1's mechanism occurs **and** I first read it as a cost saving (configuration D looking cheaper than expected) before finding the cause.

## State of my plugin and runs today (10 Dec)
- **Plugin:** not built yet. Design fixed for v0: the policy file is read once at start-up; a per-path floor that no engine can lower; JSONL decision records with the raw provider usage; a stay-or-switch estimate from Pi's normalised usage (`cacheRead`, `cacheWrite`) priced from published prices.
- **Runs so far:** Monday's end-to-end run done with Harbor's **oracle** agent only (`BerriAI__litellm-14715`, reward 1.0); Pi through Harbor not yet run; no routing tests; no A and B runs on the tuning set. Free tier only (50 requests a day; no paid credits available), which limits how many runs happen at all.

| Incident | Probability | Reasons |
|---|---|---|
| 1. Shallow reviews | **0.10** | **Lower:** I write both the policy file and the plugin, so a field rename only happens if I change the policy's schema mid-week; and the v0 loader will **refuse unknown keys and refuse to start without a floor**, which turns a silent default into a crash. SWE-rebench repositories have no `payments/` or `auth/` paths, so floors may rarely be exercised at all. **Higher:** I expect to edit the policy several times while tuning on Thursday and Friday; if the strict loader slips, a rename would fall back silently, exactly as in the incident. |
| 2. The cache stopped counting | **0.80** | **Higher:** it has already half-happened before the plugin exists. In my 9 Dec session (O1), cache writes never appeared in 17 usage records and cost was 0 on all of them. OpenRouter returns write counts only for models with explicit caching and a write price, and none of my three pool models lists one, so any switch estimate that uses cache writes will see 0 on calls that did write. Pi's catalogue also lists different prices from OpenRouter for all three models. **Lower:** cache reads were reported (2,112 tokens), so the estimate is wrong on writes, not blind on reads; and I plan to log the raw usage block in every decision record, which makes the gap visible quickly. |
| 3. The quiet cost win | **0.05** | Needs incident 1's mechanism (0.10) **and** a misreading. **Lower:** my RESULTS compare cost per *passed* task against configuration A, so a cheaper configuration with a lower pass rate on floor tasks shows up as a pass-rate drop, not only as a saving; and the decision records name the rule that fired, so a floor not applied is visible. **Higher:** with few runs on the free tier, a pass-rate drop on a handful of tasks may not look significant, and a cheaper D is exactly what I hope to see. |

**Why the spread:** incident 2 depends on what providers report, which I don't control, and my own runs already show the gap (0.80). Incident 1 depends on a mistake I can prevent with one check in my own code (0.10). Incident 3 needs that mistake plus a misreading that my own reporting is designed to catch (0.05).
