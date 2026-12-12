"""Build traces/ (deliverable 4) from runs/ and results/analysis.json. Run after scripts/analyze.py.

For every COUNTED graded trial (same rule as analyze.py: first non-infrastructure trial per config, set
and task) it writes traces/<config>/<set>/<task>.jsonl: every record of that run's router log
(agent/router/decisions.jsonl) with the task, the run folder and the task outcome added, then one
closing `task_outcome` record. Decision records already carry the engine inputs (`features`) and
output (`advice`), the policy rule that fired (`rule`), the stay and switch estimates (`estimate`) and
the provider-reported usage of the last call (`reported_usage_last_call`; per-call usage is in the
`response`/`served` records).

For routed runs (D, E, D-inject) it also writes <task>.route.txt: the plain-words explanation that the
`/route` command (router/route.ts) gives, applied to every decision of the run, because `/route` itself
cannot be typed in a headless Harbor run.
It also prints latency per task (median and p90 wall-clock) for RESULTS.md.
"""
import json, math, os

A = json.load(open("results/analysis.json"))
trials = sorted(A["trials"], key=lambda t: (t["config"], t["set"], t["task"], t["started"] or ""))
counted = {}
for t in trials:
    if t["set"] not in ("tuning", "heldout", "other"):
        continue
    k = (t["config"], t["set"], t["task"])
    if k not in counted and not t["infra"]:
        counted[k] = t


def route_line(d):  # same wording as the /route handler in router/route.ts
    e = d.get("estimate") or {}
    act = f"switched {d['from']} -> {d['to']}" if d.get("switched") else f"stayed on {d.get('from')}"
    return (f"turn {d.get('turn')}: {act} because {d.get('rule')}; next call: stay ${e.get('stay_next_usd', 0):.5f} "
            f"vs switch ${e.get('switch_next_usd', 0):.5f}")


def pct(xs, q):
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return None
    k = (len(xs) - 1) * q
    lo, hi = math.floor(k), math.ceil(k)
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


written = 0
for (cfg, st, task), t in sorted(counted.items()):
    cfg_dir = "B" if cfg == "B0" else cfg
    run = os.path.join("runs", cfg_dir, t["job"], t["trial"])
    src = os.path.join(run, "agent", "router", "decisions.jsonl")
    out_dir = os.path.join("traces", cfg, st)
    os.makedirs(out_dir, exist_ok=True)
    outcome = {"reward": t["reward"], "passed": t["reward"] == 1.0, "calls": t["calls"],
               "reference_cost_usd": t["reference_cost_usd"], "switches": t["switches"]}
    decisions = []
    with open(os.path.join(out_dir, f"{task}.jsonl"), "w") as o:
        if os.path.exists(src):
            for line in open(src, errors="replace"):
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError:
                    continue
                rec.update({"task": task, "run": run, "task_outcome": outcome})
                o.write(json.dumps(rec) + "\n")
                if rec.get("kind") == "decision" and rec.get("features"):
                    decisions.append(rec)
        o.write(json.dumps({"kind": "task_outcome", "config": cfg, "set": st, "task": task, "run": run,
                            "router_trace": os.path.exists(src), **outcome}) + "\n")
    if decisions:
        with open(os.path.join(out_dir, f"{task}.route.txt"), "w") as o:
            o.write(f"/route explanation for {cfg} {st} {task} ({run}); generated from the trace with the wording of router/route.ts\n")
            o.write(f"outcome: reward {t['reward']}, {t['calls']} calls, {t['switches']} switches\n\n")
            for d in decisions:
                o.write(route_line(d) + "\n")
    written += 1

with open("traces/README.md", "w") as o:
    o.write("# traces/\n\nOne folder per configuration and set; one JSONL file per counted graded run (`scripts/export_traces.py`).\n"
            "Each line is a record from the run's router log with `task`, `run` and `task_outcome` added; the last line is the task outcome.\n"
            "Record kinds: `plugin_loaded`, `router_loaded`, `request` (pacing), `response`/`served` (provider-reported usage per call), "
            "`decision` (engine inputs `features`, engine output `advice`, `rule`, `estimate`, `reported_usage_last_call`), `set_model`, "
            "`thought_signature_bypass`, `floor_triggered`, `ceiling_reached`, `receipt`.\n"
            "A and B have no routing decisions (pinned model): their files hold the per-call records and the outcome. B0 and F have no router log.\n"
            "`<task>.route.txt`: the `/route` explanation of every decision in a routed run.\n")
print(f"traces written for {written} counted runs")

print("\nLatency per task (wall-clock of the agent session, seconds)")
print("| Config | Set | Tasks | Median | p90 |\n|---|---|---|---|---|")
groups = {}
for (cfg, st, task), t in counted.items():
    groups.setdefault((cfg, st), []).append(t["wall_s"])
for (cfg, st), ws in sorted(groups.items()):
    m, p = pct(ws, 0.5), pct(ws, 0.9)
    print(f"| {cfg} | {st} | {len(ws)} | {'n/a' if m is None else round(m)} | {'n/a' if p is None else round(p)} |")
