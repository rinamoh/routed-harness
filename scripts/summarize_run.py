"""One-screen summary of a Harbor job of Pi: per trial, the outcome, the model calls and why it stopped.
Usage: python3 scripts/summarize_run.py runs/<CONFIG>/<job-folder>
A model call = one assistant message in Pi's session file."""
import glob, json, os, re, sys

job = sys.argv[1].rstrip("/")
trials = sorted(d for d in glob.glob(os.path.join(job, "*")) if os.path.isfile(os.path.join(d, "result.json")))
print(f"JOB {job}  trials={len(trials)}")
print("task | reward | exception | calls | errors | input(all) cached output | cost_usd(ref) | nvm | last error")

for d in trials:
    r = json.load(open(os.path.join(d, "result.json")))
    task = os.path.basename(d).rsplit("__", 1)[0]
    rew = ((r.get("verifier_result") or {}).get("rewards") or {}).get("reward")
    exc = (r.get("exception_info") or {}).get("exception_type") if r.get("exception_info") else None
    ag = r.get("agent_result") or {}

    calls = errs = 0
    last_err = ""
    for f in glob.glob(os.path.join(d, "agent", "**", "sessions", "*.jsonl"), recursive=True):
        for line in open(f, errors="replace"):
            try:
                m = json.loads(line)
            except json.JSONDecodeError:
                continue
            m = m.get("message") if isinstance(m.get("message"), dict) else m
            if m.get("role") == "assistant":
                calls += 1
                if m.get("stopReason") == "error":
                    errs += 1
                    em = m.get("errorMessage") or ""
                    code = re.search(r'code\\*"?:\s*(\d{3})', em)
                    quota = re.search(r'quotaId\\*"?:\s*\\*"([A-Za-z-]+)', em)
                    last_err = " ".join(x for x in [code and code.group(1), quota and quota.group(1)] if x) or em[:100]

    nvm = "?"
    for f in glob.glob(os.path.join(d, "**", "*"), recursive=True):
        if os.path.isfile(f) and os.path.getsize(f) < 5_000_000:
            txt = open(f, errors="replace").read()
            if "Downloading nvm as script" in txt: nvm = "script"; break
            if "Downloading nvm from git" in txt: nvm = "git"; break

    print(f"{task} | {rew} | {exc} | {calls} | {errs} | {ag.get('n_input_tokens')} {ag.get('n_cache_tokens')} "
          f"{ag.get('n_output_tokens')} | {ag.get('cost_usd')} | {nvm} | {last_err}")
