# Tuning set

Committed 2026-12-11, before any tuning run.

## Rule
- Source: Harbor dataset `swe-rebench/swe-rebench-leaderboard` (860 tasks = split `test` of `nebius/SWE-rebench-leaderboard`), dates from its `created_at` field (`scripts/list_tasks_by_date.py` → `tasks/all_tasks_dated.csv`).
- Window: created 2026-01-01 to before 2026-04-01, older than the newest leaderboard window (15 May – 1 Jul 2026), so the tuning set cannot overlap a held-out draw from the newest window.
- One task per repository (the earliest in the window), so no repo dominates.
- Excluded: BerriAI__litellm-14715 (used for smoke and calibration runs).
- Seeded random sample: `random.Random(20261211).sample(pool, 8)`; pool size 105 repositories. Re-run `python3 scripts/select_tuning.py 8` to reproduce.
- Size 8: set by the free-tier request budget (~80 calls per task; Gemini Flash-Lite 500 requests/day/project), see KNOWN_GAPS.md.

## Tasks
| # | Task | Created |
|---|---|---|
| 1 | `con__nwb2bids-347_interface` | 2026-03-18 |
| 2 | `delgan__loguru-1425` | 2026-01-04 |
| 3 | `jmcgeheeiv__pyfakefs-1286` | 2026-02-22 |
| 4 | `modelcontextprotocol__python-sdk-1864` | 2026-01-15 |
| 5 | `narwhals-dev__narwhals-3478` | 2026-02-16 |
| 6 | `opsmill__infrahub-8407` | 2026-02-17 |
| 7 | `run-llama__llama_index-20748_interface` | 2026-02-19 |
| 8 | `strands-agents__sdk-python-1719` | 2026-02-18 |
