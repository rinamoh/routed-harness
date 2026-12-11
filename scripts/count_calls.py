"""Count LLM calls in a Harbor run of Pi and print each call's provider-reported usage.
Usage: python3 scripts/count_calls.py runs/<job-folder>
One assistant message in Pi's session file = one model call."""
import glob, json, os, sys

run = sys.argv[1]
files = [f for f in glob.glob(os.path.join(run, "**", "*.jsonl"), recursive=True) if "/sessions/" in f]
if not files:
    print("No Pi session files found. Files under agent/:")
    for f in glob.glob(os.path.join(run, "**", "agent", "**", "*"), recursive=True):
        print("  ", f)
    sys.exit(1)

for f in files:
    calls = []
    for line in open(f):
        try:
            d = json.loads(line)
        except json.JSONDecodeError:
            continue
        m = d.get("message") if isinstance(d.get("message"), dict) else d
        if m.get("role") == "assistant":
            u = m.get("usage") or {}
            calls.append([m.get("provider"), m.get("model"), u.get("input"), u.get("cacheRead"),
                          u.get("cacheWrite"), u.get("output"), m.get("stopReason"),
                          (m.get("errorMessage") or "")[:80]])
    print(f"\n{f}\nLLM calls: {len(calls)}")
    print("#  provider  model  input  cacheRead  cacheWrite  output  stopReason  error")
    for i, c in enumerate(calls, 1):
        print(i, *c)
    tot = lambda k: sum((c[k] or 0) for c in calls)
    print(f"TOTAL input={tot(2)} cacheRead={tot(3)} cacheWrite={tot(4)} output={tot(5)}")
