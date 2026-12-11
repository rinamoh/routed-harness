"""List SWE-rebench leaderboard tasks with their creation dates (for TUNING_SET.md).
Source: the Hugging Face dataset behind Harbor's swe-rebench-leaderboard (nebius/SWE-rebench-leaderboard),
read through the public datasets-server API. Writes tasks/all_tasks_dated.csv and prints a per-month count.
Usage: python3 scripts/list_tasks_by_date.py"""
import csv, json, os, sys, urllib.parse, urllib.request
from collections import Counter

DS = "nebius/SWE-rebench-leaderboard"
API = "https://datasets-server.huggingface.co"

def get(path, **q):
    url = f"{API}/{path}?" + urllib.parse.urlencode({"dataset": DS, **q})
    with urllib.request.urlopen(url, timeout=60) as r:
        return json.load(r)

splits = get("splits")["splits"]
rows = []
for s in splits:
    off = 0
    while True:
        page = get("rows", config=s["config"], split=s["split"], offset=off, length=100)
        batch = [x["row"] for x in page.get("rows", [])]
        if not batch:
            break
        if off == 0 and not rows:
            print("columns:", ", ".join(batch[0].keys()))
        for r in batch:
            rows.append({"split": s["split"], "instance_id": r.get("instance_id"),
                         "created_at": r.get("created_at") or r.get("pr_created_at") or ""})
        off += len(batch)
        if off >= page.get("num_rows_total", off):
            break

os.makedirs("tasks", exist_ok=True)
rows.sort(key=lambda r: str(r["created_at"]))
with open("tasks/all_tasks_dated.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["split", "instance_id", "created_at"])
    w.writeheader(); w.writerows(rows)

print(f"{len(rows)} rows from splits: {', '.join(s['split'] for s in splits)}")
for month, n in sorted(Counter(str(r['created_at'])[:7] for r in rows).items()):
    print(month, n)
print("written: tasks/all_tasks_dated.csv")
