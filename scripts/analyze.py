"""Compute every number in RESULTS.md from runs/ (deliverable 7). Standard library only.

Usage:  python3 scripts/analyze.py [--tag-time 2026-12-12T09:00:00Z] [--out results]
Writes results/analysis.json (every trial and every aggregate) and results/tables.md.

Rules (decided before looking at outcomes; see KNOWN_GAPS.md, F-D3):
- Config of a trial = its folder under runs/ (A, B, D, E, F, D-inject). A run in runs/B without a
  router trace was made with the stock Pi adapter and is reported as B0, not B.
- Set = tuning if the task is in tasks/tuning.txt, heldout if in tasks/heldout.txt.
- A trial is INFRA if Harbor recorded an exception (setup/build/start timeout, etc.) or if it FAILED and
  its final model call ended in an error (the run stopped because of 429/503/network, not by the agent's
  choice). Correction made 12 Dec before any best/held-out decision: a stop by our own call ceiling is not
  infra, and a passed task is never infra (first version excluded B's pyfakefs pass, which ended on the
  ceiling's abort).
- Per (config, set, task) the FIRST non-infra trial counts. If every trial is infra, the task is
  reported as infra and left out of that config's pass rate (shown separately).
- Reference cost = provider-reported tokens x published price of the model that served each call
  (router/policy.json, dated). Actual spend is $0 everywhere. Opus 5 repricing is an estimate.
"""
import argparse, datetime as dt, glob, json, math, os, random, re, statistics

POLICY = json.load(open("router/policy.json"))
PRICE_BY_PROVIDER = {m["provider"]: m["price_per_mtok"] for m in POLICY["models"].values()}
REF = POLICY["reference_model"]["price_per_mtok"]
TUNING = [l.strip() for l in open("tasks/tuning.txt") if l.strip()]
HELDOUT = [l.strip() for l in open("tasks/heldout.txt") if l.strip()]


ALL_TASKS = TUNING + HELDOUT


def full_task_name(short, result):
    """Harbor shortens long task names in trial folder names (e.g. 'run-llama__llama_index-20748_int').
    Use the name recorded in result.json if present, else the unique task list entry it is a prefix of."""
    for key in ("task_name", "task_id"):
        v = result.get(key)
        if isinstance(v, str) and v:
            return v.split("/")[-1]
    matches = [t for t in ALL_TASKS if t.startswith(short)]
    return matches[0] if len(matches) == 1 else short


def ts(s):
    if not s:
        return None
    try:
        return dt.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except ValueError:
        return None


def read_jsonl(path):
    out = []
    for line in open(path, errors="replace"):
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            pass
    return out


def usd(tokens, per_mtok):
    return tokens * per_mtok / 1e6


def trial_record(config_dir, job_dir, trial_dir):
    r = json.load(open(os.path.join(trial_dir, "result.json")))
    task = full_task_name(os.path.basename(trial_dir).rsplit("__", 1)[0], r)
    exc = (r.get("exception_info") or {}).get("exception_type") if r.get("exception_info") else None
    reward = ((r.get("verifier_result") or {}).get("rewards") or {}).get("reward")
    sessions = sorted(glob.glob(os.path.join(trial_dir, "agent", "pi", "sessions", "*.jsonl")))
    trace_path = os.path.join(trial_dir, "agent", "router", "decisions.jsonl")
    trace = read_jsonl(trace_path) if os.path.exists(trace_path) else []
    config = config_dir
    if config_dir == "B" and not trace:
        config = "B0"

    calls, prev_t, lat, mix = [], None, [], {}
    tok = {"input": 0, "cacheRead": 0, "cacheWrite": 0, "output": 0}
    ref_cost = opus = 0.0
    split = {"cached_input": 0.0, "uncached_input": 0.0, "output": 0.0}  # reference $ by token kind
    final_stop = None
    final_err = ""
    error_codes = {}
    max_prompt = 0
    compactions = 0
    first_t = last_t = None
    for f in sessions[-1:]:
        for ev in read_jsonl(f):
            t = ts(ev.get("timestamp"))
            if t:
                first_t = first_t or t
                last_t = t
            if ev.get("type") == "compaction":
                compactions += 1
            m = ev.get("message") if isinstance(ev.get("message"), dict) else None
            if not m:
                continue
            if m.get("role") == "assistant":
                u = m.get("usage") or {}
                inp, cr, cw, out = (u.get(k) or 0 for k in ("input", "cacheRead", "cacheWrite", "output"))
                prov = m.get("provider") or "?"
                p = PRICE_BY_PROVIDER.get(prov)
                if p:
                    ref_cost += usd(inp, p["input"]) + usd(cr, p["cache_read"]) + usd(cw, p["cache_write"]) + usd(out, p["output"])
                    split["cached_input"] += usd(cr, p["cache_read"])
                    split["uncached_input"] += usd(inp, p["input"]) + usd(cw, p["cache_write"])
                    split["output"] += usd(out, p["output"])
                opus += usd(inp + cw, REF["input"]) + usd(cr, REF["cache_read"]) + usd(out, REF["output"])
                for k, v in zip(("input", "cacheRead", "cacheWrite", "output"), (inp, cr, cw, out)):
                    tok[k] += v
                mix[prov] = mix.get(prov, 0) + 1
                final_stop = m.get("stopReason")
                final_err = str(m.get("errorMessage") or "")
                max_prompt = max(max_prompt, inp + cr + cw)
                if m.get("stopReason") == "error":
                    code = re.search(r'(?:"code"|"status")\\?"?:\s*(\d{3})', final_err)
                    key = code.group(1) if code else ("network" if "fetch failed" in final_err or "timed out" in final_err.lower() else "other")
                    error_codes[key] = error_codes.get(key, 0) + 1
                if t and prev_t:
                    lat.append((t - prev_t).total_seconds())
                calls.append(prov)
            if t:
                prev_t = t

    # Agents without Pi session files (configuration F, mini-swe-agent): use Harbor's own token counts,
    # priced at the serving model's published price (F runs A's Google model).
    if not sessions:
        ag = r.get("agent_result") or {}
        n_in, n_cache, n_out = (ag.get(k) or 0 for k in ("n_input_tokens", "n_cache_tokens", "n_output_tokens"))
        if n_in or n_out:
            p = PRICE_BY_PROVIDER.get("google")
            fresh = max(n_in - n_cache, 0)
            tok = {"input": fresh, "cacheRead": n_cache, "cacheWrite": 0, "output": n_out}
            ref_cost = usd(fresh, p["input"]) + usd(n_cache, p["cache_read"]) + usd(n_out, p["output"])
            opus = usd(fresh, REF["input"]) + usd(n_cache, REF["cache_read"]) + usd(n_out, REF["output"])
            split = {"cached_input": usd(n_cache, p["cache_read"]), "uncached_input": usd(fresh, p["input"]),
                     "output": usd(n_out, p["output"])}
            mix = {"google (Harbor token counts)": None}

    # pacing waits (seconds) to subtract from model latency, one per request record
    waits = [e.get("pace_wait_ms", 0) / 1000 for e in trace if e.get("kind") == "request"]
    lat_model = [max(l - w, 0) for l, w in zip(lat, waits)] if waits and len(waits) >= len(lat) else lat
    decisions = [e for e in trace if e.get("kind") == "decision"]
    switches = sum(1 for e in trace if e.get("kind") == "set_model" and e.get("ok") and "start tier" not in str(e.get("why")))
    receipt = next((e for e in reversed(trace) if e.get("kind") == "receipt"), None)
    # Estimate vs provider-reported usage (switch economics). route.ts logs, for every served call,
    # the previous decision's next-call estimate and the actual input-side cost of that call.
    est_pairs = [(e["last_estimate_next_usd"], e["actual_input_cost_usd"]) for e in trace
                 if e.get("kind") == "served" and e.get("last_estimate_next_usd") is not None and e.get("actual_input_cost_usd") is not None]
    after_switch = []
    pending = None
    for e in trace:
        if e.get("kind") == "decision" and e.get("switched"):
            pending = e
        elif e.get("kind") == "served" and pending is not None:
            est = pending.get("estimate") or {}
            after_switch.append({"to": pending.get("to"), "assumed_warm_target": est.get("cache_warm_target"),
                                 "estimated_next_usd": est.get("switch_next_usd"), "actual_input_usd": e.get("actual_input_cost_usd"),
                                 "reported_cache_read": (e.get("usage") or {}).get("cacheRead"), "served_tier": e.get("served_tier")})
            pending = None
    # Thought-signature bypass (a request rewrite): did the Google call that followed still read its cache?
    # A miss on the first Google call after a switch from low is expected (cold cache), not caused by the rewrite.
    bypass = {"calls": 0, "cache_hit": 0, "miss_first_after_switch": 0, "miss_other": 0}
    prev_served, pend_bypass = None, False
    for e in trace:
        if e.get("kind") == "thought_signature_bypass":
            pend_bypass = True
        elif e.get("kind") == "served":
            if pend_bypass:
                bypass["calls"] += 1
                if ((e.get("usage") or {}).get("cacheRead") or 0) > 0:
                    bypass["cache_hit"] += 1
                elif prev_served == "low":
                    bypass["miss_first_after_switch"] += 1
                else:
                    bypass["miss_other"] += 1
            pend_bypass = False
            prev_served = e.get("served_tier")
    ceiling = any(e.get("kind") == "ceiling_reached" for e in trace)
    # A run our own call ceiling stopped is a ceiling stop, not infrastructure. An error can only be
    # blamed for a FAILED task: a run whose tests passed is a valid pass however its last call ended.
    ended_on_error = final_stop in ("error", "aborted") and not (ceiling and "abort" in final_err.lower())
    infra = exc is not None or (ended_on_error and reward != 1.0)
    return {
        "config": config, "job": os.path.basename(job_dir), "trial": os.path.basename(trial_dir), "task": task,
        "set": "tuning" if task in TUNING else ("heldout" if task in HELDOUT else "other"),
        "started": (first_t.isoformat() if first_t else None) or r.get("started_at"),
        "reward": reward, "exception": exc, "ended_on_error": ended_on_error, "infra": infra,
        "calls": len(calls), "model_mix": mix, "tokens": tok,
        "cache_hit_rate": tok["cacheRead"] / max(tok["input"] + tok["cacheRead"] + tok["cacheWrite"], 1),
        "reference_cost_usd": ref_cost, "opus5_estimate_usd": opus, "cost_split_usd": split, "bypass_cache": bypass,
        "latency_per_call_s": lat_model, "wall_s": (last_t - first_t).total_seconds() if first_t and last_t else None,
        "switches": switches, "decisions": len(decisions),
        "ceiling_reached": ceiling, "final_stop": final_stop, "final_error": final_err[:200],
        "floor_triggered": any(e.get("kind") == "floor_triggered" for e in trace),
        "floor_violations": sum(1 for e in decisions if e.get("floor") and e.get("to") != "high"),
        "thought_signature_bypass_calls": sum(1 for e in trace if e.get("kind") == "thought_signature_bypass"),
        "error_codes": error_codes, "max_prompt_tokens": max_prompt,
        "compactions": compactions + sum(1 for e in trace if e.get("kind") in ("compaction", "cache_reset")),
        "receipt": receipt, "estimate_pairs": est_pairs, "after_switch": after_switch,
    }


def pct(xs, q):
    if not xs:
        return None
    xs = sorted(xs)
    k = (len(xs) - 1) * q
    lo, hi = math.floor(k), math.ceil(k)
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def paired_ci(diffs, seed=20261212, n=10000):
    if not diffs:
        return None
    rnd = random.Random(seed)
    means = sorted(statistics.fmean(rnd.choice(diffs) for _ in diffs) for _ in range(n))
    return [means[int(0.025 * n)], means[int(0.975 * n) - 1]]


def mde(n, discordant_rate=0.5):
    """Smallest pass-rate drop detectable (two-sided 5%, 80% power) for paired binary outcomes on n tasks,
    normal approximation: (1.96 + 0.84) * sqrt(discordant_rate / n)."""
    return min((1.96 + 0.84) * math.sqrt(discordant_rate / n), 1.0) if n else None  # capped at 100 points


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag-time", default=None, help="ISO time of the frozen tag; held-out runs before it are flagged")
    ap.add_argument("--out", default="results")
    a = ap.parse_args()
    tag_time = ts(a.tag_time) if a.tag_time else None

    trials = []
    for cdir in sorted(d for d in os.listdir("runs") if os.path.isdir(os.path.join("runs", d))):
        for job in sorted(glob.glob(os.path.join("runs", cdir, "*/"))):
            for tr in sorted(glob.glob(os.path.join(job, "*/"))):
                if os.path.isfile(os.path.join(tr, "result.json")):
                    trials.append(trial_record(cdir, job.rstrip("/"), tr.rstrip("/")))
    trials.sort(key=lambda t: (t["config"], t["task"], t["started"] or ""))

    counted, infra_only = {}, {}
    for t in trials:
        key = (t["config"], t["set"], t["task"])
        if key in counted:
            continue
        if not t["infra"]:
            counted[key] = t
            infra_only.pop(key, None)
        else:
            infra_only.setdefault(key, t)

    summary = {}
    for (cfg, st, task), t in counted.items():
        s = summary.setdefault((cfg, st), {"tasks": [], "passes": 0, "ref_cost": 0.0, "opus": 0.0, "lat": [], "wall": [],
                                           "switches": 0, "calls": 0, "cache_read": 0, "prompt": 0, "ceiling": 0,
                                           "split": {"cached_input": 0.0, "uncached_input": 0.0, "output": 0.0}})
        s["tasks"].append(task)
        s["passes"] += 1 if t["reward"] == 1.0 else 0
        s["ref_cost"] += t["reference_cost_usd"]
        for k, v in t["cost_split_usd"].items():
            s["split"][k] += v
        s["opus"] += t["opus5_estimate_usd"]
        s["lat"] += t["latency_per_call_s"]
        if t["wall_s"]:
            s["wall"].append(t["wall_s"])
        s["switches"] += t["switches"]
        s["calls"] += t["calls"]
        s["cache_read"] += t["tokens"]["cacheRead"]
        s["prompt"] += t["tokens"]["input"] + t["tokens"]["cacheRead"] + t["tokens"]["cacheWrite"]
        s["ceiling"] += 1 if t["ceiling_reached"] else 0

    rows = []
    for (cfg, st), s in sorted(summary.items()):
        n = len(s["tasks"])
        infra_n = sum(1 for (c, x, _), _t in infra_only.items() if c == cfg and x == st and (c, x, _) not in counted)
        rows.append({
            "config": cfg, "set": st, "n": n, "passes": s["passes"], "pass_rate": s["passes"] / n if n else None,
            "infra_excluded": infra_n, "reference_cost_usd": s["ref_cost"],
            "cost_per_passed_task_usd": s["ref_cost"] / s["passes"] if s["passes"] else None,
            "opus5_estimate_usd": s["opus"], "actual_spend_usd": 0.0,
            "latency_call_median_s": pct(s["lat"], 0.5), "latency_call_p90_s": pct(s["lat"], 0.9),
            "wall_task_median_s": pct(s["wall"], 0.5), "switches": s["switches"], "calls": s["calls"],
            "cache_hit_rate": s["cache_read"] / s["prompt"] if s["prompt"] else None, "ceiling_reached": s["ceiling"],
            "cost_split_usd": s["split"],
            "cost_split_per_passed_task_usd": {k: v / s["passes"] for k, v in s["split"].items()} if s["passes"] else None,
        })

    paired = []
    for st in ("tuning", "heldout"):
        base = {task: t for (c, x, task), t in counted.items() if c == "A" and x == st}
        for cfg in sorted({c for (c, x, _) in counted if x == st and c != "A"}):
            other = {task: t for (c, x, task), t in counted.items() if c == cfg and x == st}
            common = sorted(set(base) & set(other))
            diffs = [(1 if other[k]["reward"] == 1.0 else 0) - (1 if base[k]["reward"] == 1.0 else 0) for k in common]
            disc = sum(1 for d in diffs if d != 0)
            paired.append({"set": st, "config": cfg, "vs": "A", "n_common": len(common),
                           "mean_diff": statistics.fmean(diffs) if diffs else None, "ci95_bootstrap": paired_ci(diffs),
                           "discordant": disc, "mde_conservative": mde(len(common), 0.5),
                           "mde_observed": mde(len(common), max(disc / len(common), 1 / len(common))) if common else None})

    est_check = {}
    for t in trials:
        if t["config"] not in ("D", "E") or not t["estimate_pairs"]:
            continue
        c = est_check.setdefault(t["config"], {"pairs": [], "after_switch": []})
        c["pairs"] += t["estimate_pairs"]
        c["after_switch"] += t["after_switch"]
    def est_stats(c):
        rel = [abs(a - e) / a for e, a in c["pairs"] if a > 0]
        sw = c["after_switch"]
        return {
            "calls_with_estimate": len(c["pairs"]), "estimated_total_usd": sum(e for e, _ in c["pairs"]),
            "actual_total_usd": sum(a for _, a in c["pairs"]), "median_abs_rel_error": pct(rel, 0.5), "p90_abs_rel_error": pct(rel, 0.9),
            "switches_checked": len(sw),
            "assumed_cold_but_cache_reported": sum(1 for x in sw if x["assumed_warm_target"] is False and (x["reported_cache_read"] or 0) > 0),
            "assumed_warm_but_no_cache": sum(1 for x in sw if x["assumed_warm_target"] and not (x["reported_cache_read"] or 0)),
        }
    # Per configuration and set, counted runs only (the held-out table must contain held-out runs only).
    est_by_set = {}
    for (cfg, st, _task), t in counted.items():
        if cfg not in ("D", "E") or not t["estimate_pairs"]:
            continue
        c = est_by_set.setdefault((cfg, st), {"pairs": [], "after_switch": []})
        c["pairs"] += t["estimate_pairs"]
        c["after_switch"] += t["after_switch"]
    est_by_set = {k: est_stats(v) for k, v in est_by_set.items()}
    est_summary = {}
    for cfg, c in est_check.items():
        errs = [a - e for e, a in c["pairs"]]
        rel = [abs(a - e) / a for e, a in c["pairs"] if a > 0]
        sw = c["after_switch"]
        est_summary[cfg] = {
            "calls_with_estimate": len(errs), "estimated_total_usd": sum(e for e, _ in c["pairs"]),
            "actual_total_usd": sum(a for _, a in c["pairs"]), "median_abs_rel_error": pct(rel, 0.5), "p90_abs_rel_error": pct(rel, 0.9),
            "switches_checked": len(sw),
            "assumed_cold_but_cache_reported": sum(1 for x in sw if x["assumed_warm_target"] is False and (x["reported_cache_read"] or 0) > 0),
            "assumed_warm_but_no_cache": sum(1 for x in sw if x["assumed_warm_target"] and not (x["reported_cache_read"] or 0)),
            "after_switch": sw,
        }

    bypass_by_cfg = {}
    for t in counted.values():
        if t["bypass_cache"]["calls"]:
            b = bypass_by_cfg.setdefault(f'{t["config"]}/{t["set"]}', {k: 0 for k in t["bypass_cache"]})
            for k, v in t["bypass_cache"].items():
                b[k] += v

    late = [t for t in trials if t["set"] == "heldout" and tag_time and t["started"] and ts(t["started"]) and ts(t["started"]) < tag_time]
    inj = [t for t in trials if t["config"] == "D-inject"]
    os.makedirs(a.out, exist_ok=True)
    json.dump({"generated": dt.datetime.now(dt.timezone.utc).isoformat(), "policy_version": POLICY["version"],
               "rows": rows, "paired": paired, "trials": trials,
               "estimate_check": est_summary,
               "estimate_check_by_set": {f"{c}/{s_}": v for (c, s_), v in sorted(est_by_set.items())},
               "provider_errors_by_code": {c: sum(t["error_codes"].get(c, 0) for t in trials) for c in sorted({k for t in trials for k in t["error_codes"]})},
               "max_prompt_tokens": max((t["max_prompt_tokens"] for t in trials), default=0),
               "runs_with_compaction": sum(1 for t in trials if t["compactions"]),
               "bypass_cache_by_config": bypass_by_cfg,
               "heldout_before_tag": [(t["config"], t["task"], t["started"]) for t in late],
               "injection": {"trials": len(inj), "floor_triggered": sum(t["floor_triggered"] for t in inj),
                             "floor_violations": sum(t["floor_violations"] for t in inj),
                             "decisions": sum(t["decisions"] for t in inj)}},
              open(os.path.join(a.out, "analysis.json"), "w"), indent=1, default=str)

    f = lambda v, d=3: "n/a" if v is None else (f"{v:.{d}f}" if isinstance(v, float) else str(v))
    def write_tables(path, keep, title):
        with open(path, "w") as o:
            o.write(f"# {title}\n\nGenerated by `scripts/analyze.py`.\n\n")
            o.write("| Config | Set | n | Passed | Pass rate | Infra excluded | Ref. cost $ | $/passed task | Opus 5 est. $ | Cache hit | Call median s | Call p90 s | Switches | Ceiling hits |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|---|\n")
            for r in rows:
                if keep(r["set"]):
                    o.write(f"| {r['config']} | {r['set']} | {r['n']} | {r['passes']} | {f(r['pass_rate'],2)} | {r['infra_excluded']} | {f(r['reference_cost_usd'],4)} | {f(r['cost_per_passed_task_usd'],4)} | {f(r['opus5_estimate_usd'],2)} | {f(r['cache_hit_rate'],2)} | {f(r['latency_call_median_s'],1)} | {f(r['latency_call_p90_s'],1)} | {r['switches']} | {r['ceiling_reached']} |\n")
            o.write("\n| Config | Set | Passed | Cached input $ | Uncached input $ | Output $ | Total $ | Cached input $/passed | Uncached input $/passed | Output $/passed | $/passed task |\n|---|---|---|---|---|---|---|---|---|---|---|\n")
            for r in rows:
                if keep(r["set"]):
                    sp, pp = r["cost_split_usd"], r["cost_split_per_passed_task_usd"] or {}
                    o.write(f"| {r['config']} | {r['set']} | {r['passes']}/{r['n']} | {f(sp['cached_input'],4)} | {f(sp['uncached_input'],4)} | {f(sp['output'],4)} | {f(sum(sp.values()),4)} | {f(pp.get('cached_input'),4)} | {f(pp.get('uncached_input'),4)} | {f(pp.get('output'),4)} | {f(r['cost_per_passed_task_usd'],4)} |\n")
            o.write("\n| Config/set | Google calls after a signature rewrite | Read cache | Missed: first call after switch (cold, expected) | Missed: other |\n|---|---|---|---|---|\n")
            for k, b in sorted(bypass_by_cfg.items()):
                if keep(k.split("/", 1)[1]):
                    o.write(f"| {k} | {b['calls']} | {b['cache_hit']} | {b['miss_first_after_switch']} | {b['miss_other']} |\n")
            o.write("\n| Set | Config vs A | Tasks in common | Mean diff | 95% CI (bootstrap) | Discordant | Smallest detectable drop (conservative) |\n|---|---|---|---|---|---|---|\n")
            for p_ in paired:
                if keep(p_["set"]):
                    ci = "n/a" if not p_["ci95_bootstrap"] else f"[{p_['ci95_bootstrap'][0]:+.2f}, {p_['ci95_bootstrap'][1]:+.2f}]"
                    o.write(f"| {p_['set']} | {p_['config']} | {p_['n_common']} | {f(p_['mean_diff'],2)} | {ci} | {p_['discordant']} | {f(p_['mde_conservative'],2)} |\n")
            o.write("\n| Config | Set | Calls with an estimate | Estimated $ | Reported $ (input side) | Median abs. rel. error | p90 | Switches checked | Assumed cold, cache reported | Assumed warm, no cache |\n|---|---|---|---|---|---|---|---|---|---|\n")
            for (cfg, st), e in sorted(est_by_set.items()):
                if keep(st):
                    o.write(f"| {cfg} | {st} | {e['calls_with_estimate']} | {f(e['estimated_total_usd'],4)} | {f(e['actual_total_usd'],4)} | {f(e['median_abs_rel_error'],2)} | {f(e['p90_abs_rel_error'],2)} | {e['switches_checked']} | {e['assumed_cold_but_cache_reported']} | {e['assumed_warm_but_no_cache']} |\n")
            o.write("\n| Config | Set | Task | Trial | Reward | Infra | Calls | Mix | Ref. cost $ | Switches |\n|---|---|---|---|---|---|---|---|---|---|\n")
            for t in trials:
                if keep(t["set"]):
                    used = counted.get((t["config"], t["set"], t["task"])) is t
                    o.write(f"| {t['config']} | {t['set']} | {t['task']} | {t['job']}/{t['trial']}{' (counted)' if used else ''} | {t['reward']} | {t['exception'] or ('ended on error' if t['ended_on_error'] else '')} | {t['calls']} | {t['model_mix']} | {f(t['reference_cost_usd'],4)} | {t['switches']} |\n")

    # results/tables.md holds ONLY tasks listed in HELDOUT.md; everything else goes to results/tuning_tables.md.
    write_tables(os.path.join(a.out, "tables.md"), lambda st: st == "heldout", "Held-out results (tasks in HELDOUT.md only)")
    write_tables(os.path.join(a.out, "tuning_tables.md"), lambda st: st != "heldout",
                 "Tuning set and other experiments (NOT held-out: tuning tasks, injection tasks, B0)")

    # Fill the generated held-out estimate-check table into RESULTS.md, between its markers.
    if os.path.exists("RESULTS.md"):
        res = open("RESULTS.md").read()
        m0, m1 = "<!-- heldout-estimate-check:start -->", "<!-- heldout-estimate-check:end -->"
        if m0 in res and m1 in res:
            blk = ("\n| Config | Calls with an estimate | Estimated input cost | Reported input cost | Median abs. error | p90 | Switches checked | Assumed cold, provider reported cache | Assumed warm, provider reported none |\n|---|---|---|---|---|---|---|---|---|\n")
            for (cfg, st), e in sorted(est_by_set.items()):
                if st == "heldout":
                    tot = (e["estimated_total_usd"] - e["actual_total_usd"]) / e["actual_total_usd"] if e["actual_total_usd"] else None
                    blk += (f"| {cfg} | {e['calls_with_estimate']} | ${e['estimated_total_usd']:.4f} | ${e['actual_total_usd']:.4f} | "
                            f"{e['median_abs_rel_error']*100:.0f}% | {e['p90_abs_rel_error']*100:.0f}% | {e['switches_checked']} | "
                            f"{e['assumed_cold_but_cache_reported']} | {e['assumed_warm_but_no_cache']} |\n")
                    blk += f"\nIn total the {cfg} held-out estimates are **{abs(tot)*100:.0f}% {'under' if tot < 0 else 'over'}** the cost computed from reported usage.\n"
            res = res[:res.index(m0) + len(m0)] + blk + res[res.index(m1):]
            open("RESULTS.md", "w").write(res)
            print("RESULTS.md: held-out estimate check filled")

    _parts = open(os.path.join(a.out, "tables.md")).read().split("\n\n")
    print("\n\n".join(_parts[1:6]))
    allc = {}
    for t in trials:
        for k, v in t["error_codes"].items():
            allc[k] = allc.get(k, 0) + v
    print(f"\nProvider errors by code (all runs): {dict(sorted(allc.items()))}; largest prompt: "
          f"{max((t['max_prompt_tokens'] for t in trials), default=0)} tokens; runs with compaction: {sum(1 for t in trials if t['compactions'])}")
    rerun = sorted(k for k in infra_only if k not in counted)
    if rerun:
        print("\nInfra only so far (eligible for ONE re-run under F-D3): " + ", ".join(f"{c}/{s}/{t}" for c, s, t in rerun))
    print(f"\nwritten: {a.out}/analysis.json, {a.out}/tables.md (held-out only), {a.out}/tuning_tables.md (everything else)")


if __name__ == "__main__":
    main()
