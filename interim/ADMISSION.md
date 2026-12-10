# ADMISSION

Each incident's Sim Hours Admission result, and the date it passed. All six admission checks (schema and lints, oracle 5×, no-op and no drift, baselines fail, browser and headless agree, no leakage) must pass. Times are UTC unless marked.

**Final submitted versions** (world `software/sebuakmel-copperline` 1.2.0):

| Incident | Scenario id | Version | Result | Date passed |
|---|---|---|---|---|
| 1. Shallow reviews | `sebuakmel-shallow-reviews` | 1.0.3 | Admitted | 10 Dec 2026 |
| 2. The cache stopped counting | `sebuakmel-cache-read-as-zero` | 1.0.2 | Admitted | 10 Dec 2026 |
| 3. The quiet cost win | `sebuakmel-quiet-cost-win` | 1.0.2 | Admitted | 10 Dec 2026 |

## Every version taken through Sim Hours

| Date | Item | Version | World | Result | Note |
|---|---|---|---|---|---|
| 9 Dec | World | 1.0.0 | — | Saved; compiles, in domain, has observability, 8 of 6 components | hash `sha256:8c6d0bd4…3296` |
| 9 Dec | Shallow reviews | 1.0.0 | 1.0.0 | **Failed**: `oracle_5x` → `oracle_call_refused` ("a step of the oracle trajectory was refused") | The reference solution read an evidence item the router never emits and passed a parameter the action already fixed |
| 9 Dec | Shallow reviews | 1.0.1 | 1.0.0 | **Admitted** 14:20:58 (job `b6defa5f-4bac-4e67-83ae-f3b210c3fa8c`, report `01a25b2d-cfaa-732d-b64a-d4856570e44d`) | hash `sha256:81084941…37c8e1` |
| 9 Dec | Cache read as zero | — | 1.0.0 | Not saved, 5 times: `"scenario.yaml has no id: check it first"` | Cause found with the skill's local `check.py`: an unquoted `17:00` made the file unreadable |
| 9 Dec | Cache read as zero | — | 1.0.0 | Upload check: `schema.string_pattern_mismatch` on a trigger word; then `fault_hook_unknown` on the rubric's near miss | Trigger words can't contain a colon; the near miss must name a fault the meter has |
| 9 Dec | Cache read as zero | 1.0.0 | 1.0.0 | **Admitted** | — |
| 9 Dec | Quiet cost win | 1.0.0 | 1.0.0 | **Admitted** | — |
| 10 Dec | World | 1.1.0 | — | Saved | Real pool models, prices, cache facts (text only) |
| 10 Dec | All three | 1.0.2 / 1.0.1 / 1.0.1 | 1.1.0 | **Admitted** | Re-pinned to 1.1.0 |
| 10 Dec | **Project attempt 1 submitted** | | 1.1.0 | Grade first shown **37/100** (realism 20: "insufficient data: no evidence from kb, web"; sealed half 60). Later shown **60/100** for the same attempt (realism 60, sealed half 60) after the platform re-graded | `interim/evidence/simhours-grade-attempt1-*.txt` |
| 10 Dec | World | 1.2.0 | — | Saved | Sources with links, observed-runs doc (text only) |
| 10 Dec | All three | 1.0.3 / 1.0.2 / 1.0.2 | 1.2.0 | **Admitted** | Decision records, dashboard snapshots with readings, KB sources, second decoys, four-step reference solutions |
| 10 Dec | Project attempt 2 | | 1.2.0 | _to fill: submitted or not, and the grade_ | |
