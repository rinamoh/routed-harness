# Memo: should Copperline route coding-agent calls between a cheap and a strong model?

**To:** VP of Engineering, Copperline · **From:** routed-harness evaluation · **12 Dec 2026**

**Recommendation: don't roll routing out yet. Run it as an opt-in trial and measure again on at least 50 of our own tasks.** In this evaluation, routing cut cost per solved task against always using the stronger model, but not against always using the cheaper one, and the samples are far too small to tell whether it costs us solved tasks.

**What routing saves.** On 8 practice tasks, the router solved the same 3 tasks as the always-strong setup for **25% less** at published prices ($0.31 vs $0.41 for all 8; actual spend was $0, free tiers). Against the always-cheap setup it saved nothing ($0.31 vs $0.32). On the 5 independent test tasks it solved **2 against 1** for both fixed setups, but it **cost 23% more in total** than always-strong, because one hard task ran long. Priced at the model we assume the team uses today (Claude Opus 5), the same tokens would have cost $7–14 per configuration instead of $0.31–0.45; that gap is what any routing saving should be compared with.

**What it costs in failed tasks.** We cannot tell. With 5–8 tasks, a drop in solved tasks would have to be about 70–90 percentage points before this evaluation could detect it. The one difference we saw (2 vs 1 solved) is within chance.

**Why the saving is smaller than it looks.** The router's main rule moves to the strong model after 8 steps without progress, and in 8 of 9 runs that happened at exactly step 8, while the agent was still reading code. So the saving comes from the first few cheap steps, not from spotting hard moments. A better rule needs more measured runs.

**What an engineer will see.** Nothing changes in how they use the agent. The model may change between steps; a receipt at the end shows which models ran, how often it switched, the cost at published prices and what the same work would cost on the strong model alone. Typing `/route` explains the latest decisions in plain words. Example from one of the test tasks, where the agent had read code for 8 steps without changing anything:

> `turn 8: switched low -> high because engine: 8 turns without progress; next call: stay $0.00033 vs switch $0.00329`

That tells the engineer three things: the router judged the agent stuck, it moved to the strong model, and it knowingly paid 10× for the next step. That task was then solved. If the switch looks wrong for the task in hand, `/route off` keeps the strong model for the rest of the session. (Source: `traces/D/heldout/copier-org__copier-2646.route.txt`, same wording as the command. `/route` needs an interactive session, so the test runs record its text rather than a typed command.) Work on files such as `auth/`, `*token*` or `*secret*` always runs on the strong model, and no text in a task can change that (tested). Each run stops at 150 model calls, after one uncapped run used 506 calls and 43M tokens.

**Risks we found.** Switching from the NVIDIA model to Google's breaks requests unless the plugin adds a marker Google documents as a last resort (it may lower Google's answer quality; not measured). Free tiers throttle heavily: 565 rate-limit errors this week.

**How to turn it off.** In a session: `/route off` pins the strong model. For everyone: run the agent without the routing extension (configuration A in `scripts/run_config.sh`); nothing else changes.

Evidence: RESULTS.md (held-out), TUNING_RESULTS.md, CLAIMS.md, KNOWN_GAPS.md, `runs/`.
