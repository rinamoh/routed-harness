"""Replay recorded routing decisions under a changed policy (deliverable 6, REPLAY.md). No model is called.

Usage: python3 scripts/replay.py --config D --set rules.step_up.turns_without_progress=12
Reads runs/<config>/*/*/agent/router/decisions.jsonl. For every recorded decision it re-runs the rules
engine (router/engines.ts, rulesEngine, re-implemented here line for line) and the policy order of
router/decide.ts (floor -> ceiling -> cooldown -> step-down must pay) on the RECORDED features.

Limit (stated in REPLAY.md): features after the first changed decision would have been different in a
real run (another model would have answered), so per run only decisions up to and including the first
divergence are exact; later ones are reported separately as indicative.
"""
import argparse, copy, glob, json, os

ap = argparse.ArgumentParser()
ap.add_argument("--config", default="D")
ap.add_argument("--set", action="append", default=[], help="dotted.key=value, e.g. rules.step_up.turns_without_progress=12")
a = ap.parse_args()

base = json.load(open("router/policy.json"))
new = copy.deepcopy(base)
for kv in a.set:
    k, v = kv.split("=", 1)
    node = new
    *path, last = k.split(".")
    for p in path:
        node = node[p]
    if last not in node:
        raise SystemExit(f"unknown policy key {k} (the strict loader would refuse it too)")
    node[last] = type(node[last])(json.loads(v))


def rules(f, pol):
    u = pol["rules"]["step_up"]
    if f["errors_last3"] >= u["errors_in_last_3_tool_results"]:
        return "high", "errors"
    if f["same_file_edits"] >= u["same_file_edits"]:
        return "high", "same file"
    if f["failing_tests_seen"] and f["turns_without_progress"] >= u["failing_tests_and_turns_without_progress"]:
        return "high", "failing tests + no progress"
    if f["turns_without_progress"] >= u["turns_without_progress"]:
        return "high", "turns without progress"
    if f["tier"] == "high" and f["clean_turns"] >= pol["rules"]["step_down"]["clean_turns_on_high"]:
        return "low", "clean turns on high"
    return f["tier"], "no rule"


def decide(pol, current, advice, rec, since_switch):
    to = advice
    floor = rec.get("floor")
    if floor:
        to = "high"
    if not floor and to == "high" and current == "low" and (rec.get("ref_cost_so_far_usd") or 0) > pol["ceilings"]["max_reference_cost_usd_per_task"]:
        to = "low"
    est = rec.get("estimate") or {}
    if to != current and not floor and since_switch < pol["rules"]["no_switch"]["cooldown_turns_after_switch"]:
        to = current
    elif to == "low" and current == "high" and pol["rules"]["no_switch"]["step_down_requires_saving_over_horizon"] \
            and (est.get("switch_horizon_usd") or 0) >= (est.get("stay_horizon_usd") or 0):
        to = current
    return to


rows, tot = [], {"decisions": 0, "exact": 0, "changed_exact": 0, "changed_after": 0, "switches_orig": 0, "switches_new_exact": 0}
for path in sorted(glob.glob(f"runs/{a.config}/*/*/agent/router/decisions.jsonl")):
    recs = [json.loads(l) for l in open(path) if '"kind":"decision"' in l.replace(" ", "")]
    recs = [r for r in recs if r.get("features")]
    if not recs:
        continue
    since_o = since_n = 99
    diverged = False
    changed, first = 0, None
    for r in recs:
        f = r["features"]
        cur = f["tier"]
        orig_to = r["to"]
        since_o += 1
        since_n += 1
        new_adv, why = rules(f, new)
        new_to = decide(new, cur, new_adv, r, since_n)
        tot["decisions"] += 1
        if orig_to != cur:
            since_o = 0
            if not diverged:
                tot["switches_orig"] += 1
        if not diverged:
            tot["exact"] += 1
            if new_to != cur:
                tot["switches_new_exact"] += 1
                since_n = 0
        if new_to != orig_to:
            if not diverged:
                tot["changed_exact"] += 1
                first = {"turn": r.get("turn"), "orig": f"{cur}->{orig_to} ({r.get('rule')})", "new": f"{cur}->{new_to} ({why})"}
                diverged = True
            else:
                tot["changed_after"] += 1
            changed += 1
    rows.append({"run": path.split("/")[2] + "/" + path.split("/")[3], "decisions": len(recs), "first_divergence": first})

out = {"config": a.config, "change": a.set, "totals": tot, "runs": rows}
os.makedirs("results", exist_ok=True)
json.dump(out, open("results/replay.json", "w"), indent=1)
print(json.dumps(tot, indent=1))
for r in rows:
    print(r["run"], "decisions", r["decisions"], "first divergence:", r["first_divergence"])
print("written: results/replay.json")
