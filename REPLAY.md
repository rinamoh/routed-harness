# Policy replay

## The change
`rules.step_up.turns_without_progress`: **8 → 12** (policy 1.0.0). Today D steps up to the strong model after 8 turns without a successful edit. Reading files while exploring counts as "no progress", so the rule may fire while the cheap model is still doing useful exploration.

## Prediction (written 12 Dec, before running the replay)
On D's tuning-set traces (`runs/D/`):
1. Only decisions whose rule was "turns without progress" change; decisions fired by errors, repeated edits, failing tests or floors do not.
2. At least **one third** of D's original switches on the tuning set change (step-ups that fired at 8–11 turns without progress do not fire, so the matching step-downs also disappear).
3. The first divergence happens in **at least 3 of the 8** tuning runs.
4. Direction of effect if these runs were repeated: more calls on the cheap model before the first step-up, so lower reference cost per task; the effect on passes cannot be measured by replay (a different model would have answered).

## How it was replayed
`python3 scripts/replay.py --config D --set rules.step_up.turns_without_progress=12` re-runs the rules engine and the decision order of `router/decide.ts` (floor → ceiling → cooldown → step-down must pay) on the **recorded features** of every decision. No model is called. Exact up to each run's first changed decision; later decisions are indicative only, because a different model would have produced different features after that point.

## Result
_(filled in from `results/replay.json` after the run; prediction above is not edited)_
