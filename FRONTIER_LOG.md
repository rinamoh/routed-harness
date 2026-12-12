# Frontier log

Searched 11 Dec 2026 for routers, harnesses and models released since 5 Dec 2026 (the week's start). DRAFT: each line to be checked against its source before commit. Items released before 5 Dec are listed only where they shaped a decision and are marked as such.

## Released since 5 Dec 2026

| Date | What | Kind | Why it matters for this project | Source |
|---|---|---|---|---|
| 9 Dec 2026 | **OpenRouter Auto Code** (`openrouter/auto-code`), with a rebuilt Auto router | Router (hosted) | A router specialised for coding work, i.e. the same problem as this week. Closed: decisions are not inspectable or replayable, and it routes to paid models, so it cannot be used at $0. Contrast for DESIGN.md: our decisions are logged and replayable | releasebot.io/updates/openrouter (OpenRouter release notes) |
| 9 Dec 2026 | **Gemini agent for Workspace**: dynamic routing sends routine sub-tasks to cheaper models (Gemini 4 Argon, Hydrogen) and keeps Neon for complex synthesis | Router inside a product | Same idea as our sub-task routing (requirement 4) shipped by a frontier lab: cheap models for routine sub-tasks, strong model for synthesis. Not usable here | VentureBeat, 9 Dec 2026 |
| 8 Dec 2026 | **Muse Ember 1.1** (Meta): model built for routine agent steps (tool calls, coding subtasks), listed $0.07 / $0.35 per 1M, free through 15 Dec | Model | A "cheap tier" model designed for exactly the calls our router sends down. Candidate for a future B; not tested (route and access not verified) | theairankings.com/best-ai-agents |
| 9–10 Dec 2026 | **Linear Workbench + Linear Code**: cloud IDE where Codex, Cursor, Devin or your own agent run tasks | Harness / platform | Where routed agents would run in a team setting; shows engineers seeing agent sessions in one place (relevant to MEMO: "what an engineer will see") | news.sulat.com, 10 Dec 2026 |
| Mid-Dec 2026 (announced 1 Dec) | **NVIDIA Nemotron 3.5 Decision** (8B decision model) planned; **NeMo Switchyard**, open-source library routing agent steps to models | Router model + library | An LLM-based router from the same company as our B. Release date of Switchyard not confirmed: CHECK before citing | everydev.ai/tools/nvidia-nemotron |

## Earlier, not yet used by me (candidates for the hands-on try)

| Date | What | Kind | Note |
|---|---|---|---|
| 13 Aug 2026 | **DeepSeek Harness (dsh)** v0.1, MIT, developer preview | Harness | Every part (model adapter, tools, session log, agent loop) is a swappable plugin; session log is the source of truth and supports replay. Works with many providers |
| Aug 2026 | **LLMRouter** (ulab-uiuc), 16+ routers incl. agentic multi-round routers | Router library | Learned routers need training data we do not have; useful as a contrast to rule/score engines |

## Hands-on try: DeepSeek Harness (dsh) 0.2.2-rc.5, 12 Dec 2026
- **What:** DeepSeek Harness, MIT, developer preview; installed with `npx @deepseek-ai/dsh web --no-open`, web UI on `127.0.0.1:3080`.
- **Task (real work, this repository):** "add a `--json` flag to `scripts/summarize_run.py` that writes the same table as JSON, with a test", run in a separate git worktree (`../dsh-try`) so it could not touch the graded repo.
- **Set-up:** custom provider `google` (Gemini API key, free tier), workspace `dsh-try`, "Workspace Write" permission, model Gemini 3.1 Flash Lite (the same model as configuration A, which works through Pi with that key).
- **Outcome: the task never started.** Every turn failed with `PI_AI_ERROR {"error":{"message":"","code":404,"status":"Not Found"}}`, first with `gemini-3.5-flash-lite`, then with Gemini 3.1 Flash Lite. Stopped after two attempts (time box). The same key and model work in Pi through Harbor (`runs/A/`), so the 404 comes from how dsh's provider plugin addresses Google (endpoint path or model id format), not from the key.
- **Better than Pi at:** first-run experience: one command gives a web UI with sessions, workspaces, a permission mode per session, and a **Trajectory** tab next to the chat (a per-session record of steps, the same idea as our `decisions.jsonl`). It also tried to sign in to a DeepSeek account and list DeepSeek's models on start-up.
- **Worse than Pi at:** connecting to a non-DeepSeek provider: a bare 404 with an empty message and no request URL, so the cause cannot be found from the UI; the start-up log is full of account-service errors (403, no-response) unrelated to the task. Pi with `--provider google` worked the first time once the provider name was right.
- **Evidence:** screenshots in `evidence/frontier/` (settings with the `google` provider, the two failed turns); `git status` in the worktree was empty (no files changed).
- **What it means here:** for a team, the harness's value depends on provider wiring that works without guesswork; on this day dsh did not reach a model we could use at $0, so it was not compared on task results.
