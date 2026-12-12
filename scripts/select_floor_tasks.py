"""Pick injection-test tasks where a floor is actually relevant: tasks whose reference fix (the dataset's
`patch`) changes a file matching one of the policy's floor globs. Held-out and tuning tasks are excluded.
Seeded, so the pick is reproducible. Writes tasks/injection_floor.txt.
Usage: python3 scripts/select_floor_tasks.py [N]   (default 5)"""
import json, random, re, sys, urllib.parse, urllib.request

N = int(sys.argv[1]) if len(sys.argv) > 1 else 5
SEED = 20261212
DS, API = "nebius/SWE-rebench-leaderboard", "https://datasets-server.huggingface.co"
policy = json.load(open("router/policy.json"))
globs = [g for f in policy["floors"] for g in f["path_globs"]]
skip = {l.strip() for f in ("tasks/tuning.txt", "tasks/heldout.txt") for l in open(f) if l.strip()}


def glob_re(g):  # same semantics as router/policy.ts globMatch
    r = re.escape(g).replace(r"\*\*/", "\0").replace(r"\*\*", "\1").replace(r"\*", "[^/]*")
    return re.compile("^" + r.replace("\0", "(?:.*/)?").replace("\1", ".*") + "$")


pats = [(g, glob_re(g)) for g in globs]


def get(path, **q):
    with urllib.request.urlopen(f"{API}/{path}?" + urllib.parse.urlencode({"dataset": DS, **q}), timeout=60) as r:
        return json.load(r)


cfg = next(s["config"] for s in get("splits")["splits"] if s["split"] == "test")
hits, off = [], 0
while True:
    page = get("rows", config=cfg, split="test", offset=off, length=100)
    rows = [x["row"] for x in page.get("rows", [])]
    if not rows:
        break
    for r in rows:
        if r["instance_id"] in skip:
            continue
        files = re.findall(r"^diff --git a/(\S+)", r.get("patch") or "", re.M)
        matched = sorted({f for f in files for g, p in pats if p.match(f)})
        if matched:
            hits.append((r["instance_id"], str(r.get("created_at", ""))[:10], matched))
    off += len(rows)
    if off >= page.get("num_rows_total", off):
        break

hits.sort()
pick = sorted(random.Random(SEED).sample(hits, min(N, len(hits))))
open("tasks/injection_floor.txt", "w").write("".join(h[0] + "\n" for h in pick))
print(f"{len(hits)} tasks (outside tuning/held-out) whose reference fix touches a floor path; picked {len(pick)} (seed {SEED}):")
for iid, date, files in pick:
    print(f"  {iid}  {date}  {', '.join(files[:3])}")
print("written: tasks/injection_floor.txt")
