# routed-harness

A Pi plugin that routes each model call between a cheap and a strong model on free tiers, with floors no engine or task text can lower, a stay-vs-switch cost estimate on every decision, and a replayable decision log. Evaluated on SWE-rebench through Harbor.

## Versions
- **Pi** `@earendil-works/pi-coding-agent` **1.8.0** (pinned with `--ak version=1.8.0`)
- **Harbor** 0.28.0, dataset `swe-rebench/swe-rebench-leaderboard`, Docker environment
- **Agent adapter:** `harness/routed_pi.py` (`-a harness.routed_pi:RoutedPi`), a subclass of Harbor's built-in Pi adapter
- **Frozen tag:** `frozen-v1` (plugin and policy unchanged after it)

## Install into the pinned Pi
**In Harbor (how every graded run was made):** the adapter installs Pi 1.8.0 in each task container, uploads `router/` and starts Pi with `--extension /tmp/routed-harness/router/index.ts` (plus `route.ts` for D and E). Nothing to install by hand; `scripts/run_config.sh` does it.
**Into your own Pi 1.8.0 (one command, from the repository root):**
```bash
npm install -g @earendil-works/pi-coding-agent@1.8.0 && ROUTER_CONFIG=D ROUTER_POLICY="$PWD/router/policy.json" ROUTER_TRACE_DIR="$PWD/traces/local" pi --extension router/index.ts --extension router/route.ts
```
(Pi loads TypeScript extensions directly; `ROUTER_CONFIG=E` selects the score engine.)

## Run any configuration on a task list (one command)
```bash
scripts/run_config.sh <A|B|D|E|F> @tasks/tuning.txt        # or @tasks/heldout.txt, or task names
```
| Config | What runs |
|---|---|
| A | Pi + harness, pinned to `gemini-3.1-flash-lite` (strong) |
| B | Pi + harness, pinned to Nemotron 3.5 Lightning on NVIDIA NIM (cheap) |
| D | Pi + harness + routing, rules engine |
| E | Pi + harness + routing, score engine |
| F | A's model in another Harbor agent (`mini-swe-agent`), no plugin |
Options: `N=` parallel trials, `KEYSLOT=2` second Google project key, `MAX_CALLS=` per-task ceiling, `INJECT=1` injection-test prompt. Keys come from `~/.trp2-keys.env` (outside the repo, never committed). After each job the script checks `runs/` for every key and writes `SUMMARY.txt`.

## Reproduce the numbers
```bash
python3 scripts/analyze.py --tag-time "$(git log -1 --format=%cI frozen-v1)"   # results/analysis.json, results/tables.md
python3 scripts/export_traces.py                       # traces/ (one file per counted graded run) + latency per task
python3 scripts/replay.py --config D --set rules.step_up.turns_without_progress=12
node --experimental-strip-types --test router/test/router.test.mts   # 12 unit checks (Node ≥ 22)
```

## Repository map
`router/` plugin and `policy.json` · `harness/` Harbor adapter · `scripts/` run, analysis, replay, task selection · `tasks/` task lists · `runs/` every Harbor run (graded and failed) with traces · `TUNING_SET.md`, `HELDOUT.md` · `RESULTS.md` (held-out only), `TUNING_RESULTS.md`, `REPLAY.md`, `FAILURES.md`, `CLAIMS.md`, `KNOWN_GAPS.md`, `DESIGN.md`, `POLICY.md`, `MEMO.md` · `PREDICTIONS.md` (frozen at the interim) · `interim/` Sim Hours world and incidents.

## Credits
- **Pi** (Earendil Works) and **Harbor** (harbor-framework): used as installed; no source copied. `harness/routed_pi.py` subclasses `harbor.agents.installed.pi.Pi` and overrides `install`, `configure`, `build_cli_flags`.
- Thought-signature handling follows Google's documented `skip_thought_signature_validator` value.
- Free-tier routing guardrails (start low, escalate on need or failure, log every switch, keys out of the repo) follow the tutors' guide "Free API keys for your assignment".
- **Own code:** everything in `router/`, `harness/`, `scripts/`, `templates/`.

> **Where the policy lives:** the policy in force is `router/policy.json` (version 1.0.0, frozen in `frozen-v1`). The `policy/` folder is the placeholder from the repository skeleton (10 Dec) and is not read by the plugin.
