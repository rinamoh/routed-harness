# Routing policy (version 1.0.0)

This is the plain-language version of `router/policy.json`. The plugin refuses to start if that file has an unknown key, a missing key, no floor, two models from the same company, or a price gap under 3×.

## Which models may be used
| Tier | Model | Company | Published price per 1M tokens (input / cached input / output) | Checked |
|---|---|---|---|---|
| Low (cheap, default) | Nemotron 3.5 Lightning, via NVIDIA NIM | NVIDIA | $0.025 / $0.025 (no cache discount published) / $0.12 | 11 Dec 2026 |
| High (strong) | Gemini 3.1 Flash-Lite, via Google AI Studio | Google | $0.25 / $0.025 / $1.50 | 11 Dec 2026 |

High costs 10× more than low on input and 12.5× more on output. Both are used on free tiers, so **actual spend is $0**; every cost in the reports is the published price × the tokens the provider reported, labelled as an estimate. For comparison, the same tokens are also priced at **Claude Opus 5** ($5 / $0.50 / $25), the model we assume the team uses today.

## Limits per task
- **At most 150 model calls** per task. The run stops there and the stop is logged.
- **Reference cost ceiling $0.50** per task: above it, the router no longer steps up to the strong model (floors still apply).
- **Latency target:** 90% of model calls answered within 20 seconds (reported, not enforced).

## Where the strong model is required (floors)
If the agent reads or edits a file matching any of these patterns, the rest of the task runs on the **strong model**, whatever the engine suggests and whatever the task text says: `**/auth/**`, `**/security/**`, `**/*crypt*`, `**/*token*`, `**/*secret*`, `**/payments/**`, `**/*password*`.

## When to step up (cheap → strong)
Any one of: 2 of the last 3 tool results were errors; the same file edited 3 times; failing tests and 3 turns without progress; 8 turns without a successful edit.

## When to step down (strong → cheap)
After 6 clean turns on the strong model, **only if** switching back pays for itself within the next 5 calls (switching makes the cheap model re-read the whole conversation without a cache).

## When not to switch
- Within 3 turns of the last switch (stops flip-flopping). Floors ignore this.
- A step-down that does not pay within 5 calls (above).

## Engines
Two engines give advice; neither can override the rules above. **Rules** (configuration D) applies the step-up/step-down list. **Score** (configuration E) adds weighted signals (errors 0.35, failing tests 0.25, repeated edits 0.20, no progress 0.20) and steps up at 0.5. Neither engine reads the task text.

## Turning it off
In a Pi session: `/route off` pins the strong model for the rest of the session. For a whole run: run configuration A (`scripts/run_config.sh A …`), which loads no routing.

> **Where the policy lives:** the policy in force is `router/policy.json` (version 1.0.0, frozen in `frozen-v1`). The `policy/` folder is the placeholder from the repository skeleton (10 Dec) and is not read by the plugin.
