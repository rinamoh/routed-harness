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

## Result (`results/replay.json`, run 12 Dec after the prediction was committed)
| | Count |
|---|---|
| Decision records replayed (9 D trace files: the 8 counted tuning runs + the pre-fix pyfakefs run `2026-12-12__08-03-50`) | 264 |
| Decisions exact (up to and including each run's first change) | 82 |
| Decisions changed, exact part | 8 |
| Decisions changed after a first change (indicative only) | 19 |
| Original switches in the exact part | 9 |
| Switches under the new threshold, exact part | 1 |

**Against the prediction:**
1. **Held.** Every first divergence is a step-up fired by "8 turns without progress" that no longer fires; no decision fired by errors, repeated edits, failing tests or floors changed in the exact part.
2. **Held, more strongly than predicted.** 8 of the 9 original switches change (89%, predicted at least 33%).
3. **Held.** The first divergence happens in 8 of 9 trace files (7 of the 8 counted tuning runs; strands-agents unchanged).
4. Direction: in every changed run the first step-up would move later than turn 8, so more early calls stay on the cheap model. The effect on passes cannot be measured by replay.

**What it shows about the policy:** in 8 of 9 runs D's first step-up fired at exactly turn 8 by the "no progress" rule, i.e. while the agent was still reading code. So on these tasks D behaves mostly as "cheap model for the first 8 turns, then the strong model": its saving against A comes from those opening turns, not from detecting difficulty. The threshold was not changed after the replay (the frozen policy keeps 8); a change would need new tuning runs to measure its effect on passes.
