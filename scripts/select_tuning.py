"""Pick the tuning set reproducibly and write tasks/tuning.txt + TUNING_SET.md.
Rule: Harbor's 860 tasks (split "test"), created 2026-01-01 .. 2026-03-31 (older than the newest
leaderboard window, 15 May - 1 Jul 2026), one task per repository, tasks already used for smoke runs
excluded, then a seeded random sample. Same input + same seed = same set.
Usage: python3 scripts/select_tuning.py [N]   (default N = 8)"""
import csv, datetime, random, sys

N = int(sys.argv[1]) if len(sys.argv) > 1 else 8
SEED = 20261211
START, END = "2026-01-01", "2026-04-01"
EXCLUDE = {"BerriAI__litellm-14715"}  # smoke/calibration task, already run

rows = [r for r in csv.DictReader(open("tasks/all_tasks_dated.csv"))
        if r["split"] == "test" and START <= r["created_at"][:10] < END and r["instance_id"] not in EXCLUDE]

by_repo = {}
for r in sorted(rows, key=lambda r: (r["created_at"], r["instance_id"])):
    repo = r["instance_id"].rsplit("-", 1)[0]
    by_repo.setdefault(repo, r)          # earliest task of each repo in the window
pool = sorted(by_repo.values(), key=lambda r: r["instance_id"])
pick = sorted(random.Random(SEED).sample(pool, min(N, len(pool))), key=lambda r: r["instance_id"])

with open("tasks/tuning.txt", "w") as f:
    for r in pick:
        f.write(r["instance_id"] + "\n")

today = datetime.date.today().isoformat()
with open("TUNING_SET.md", "w") as f:
    f.write(f"# Tuning set\n\nCommitted {today}, before any tuning run.\n\n")
    f.write("## Rule\n")
    f.write(f"- Source: Harbor dataset `swe-rebench/swe-rebench-leaderboard` (860 tasks = split `test` of "
            f"`nebius/SWE-rebench-leaderboard`), dates from its `created_at` field "
            f"(`scripts/list_tasks_by_date.py` → `tasks/all_tasks_dated.csv`).\n")
    f.write(f"- Window: created {START} to before {END}, older than the newest leaderboard window "
            f"(15 May – 1 Jul 2026), so the tuning set cannot overlap a held-out draw from the newest window.\n")
    f.write("- One task per repository (the earliest in the window), so no repo dominates.\n")
    f.write(f"- Excluded: {', '.join(sorted(EXCLUDE))} (used for smoke and calibration runs).\n")
    f.write(f"- Seeded random sample: `random.Random({SEED}).sample(pool, {N})`; "
            f"pool size {len(pool)} repositories. Re-run `python3 scripts/select_tuning.py {N}` to reproduce.\n")
    f.write(f"- Size {len(pick)}: set by the free-tier request budget (~80 calls per task; Gemini "
            f"Flash-Lite 500 requests/day/project), see KNOWN_GAPS.md.\n\n")
    f.write("## Tasks\n| # | Task | Created |\n|---|---|---|\n")
    for i, r in enumerate(pick, 1):
        f.write(f"| {i} | `{r['instance_id']}` | {r['created_at'][:10]} |\n")

print(f"pool {len(pool)} repos; picked {len(pick)}:")
for r in pick:
    print(" ", r["instance_id"], r["created_at"][:10])
print("written: tasks/tuning.txt, TUNING_SET.md")
