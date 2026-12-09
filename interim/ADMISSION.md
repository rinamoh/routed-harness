# ADMISSION

Each incident's Sim Hours Admission result, and the date it passed. World: `software/sebuakmel-copperline` 1.0.0 (hash `sha256:8c6d0bd481975636157b62956a3ed4d8690c0ddb3cb702988ebc7afed4623296`), saved 9 Dec 2026.

| Incident | Scenario id | Version | Result | Date passed | Report summary |
|---|---|---|---|---|---|
| 1. Shallow reviews | `sebuakmel-shallow-reviews` | 1.0.1 (`sha256:81084941970f1496476f71325adb8711b72554421f0095c8e594b6058337c8e1`) | **Admitted** (all six checks passed, `failed_checks: []`) | 9 Dec 2026, 14:20:58 UTC | Check job `b6defa5f-4bac-4e67-83ae-f3b210c3fa8c`, report `01a25b2d-cfaa-732d-b64a-d4856570e44d`, 1 attempt, started 14:16:55, finished 14:20:58 UTC. Sealed half complete. |
| 2. Cache read as zero | `sebuakmel-cache-read-as-zero` | _pending_ | _pending_ | _pending_ | _pending_ |
| 3. _to be written_ | | | | | |

## History (failed attempts)

| Date | Incident | Version | Check that failed | Code | What I changed |
|---|---|---|---|---|---|
| 9 Dec 2026 | Shallow reviews | 1.0.0 (`sha256:7b8de558…196cd`) | `oracle_5x` (passed `schema_lints`) | `oracle_call_refused`: "a step of the oracle trajectory was refused" | The oracle passed `{field: min_tier}` to an action whose effect already fixed that parameter, and read an evidence id (`ev-router-all`) that no router observable carries. v1.0.1 removes both. |