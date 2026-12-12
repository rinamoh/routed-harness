# traces/

One folder per configuration and set; one JSONL file per counted graded run (`scripts/export_traces.py`).
Each line is a record from the run's router log with `task`, `run` and `task_outcome` added; the last line is the task outcome.
Record kinds: `plugin_loaded`, `router_loaded`, `request` (pacing), `response`/`served` (provider-reported usage per call), `decision` (engine inputs `features`, engine output `advice`, `rule`, `estimate`, `reported_usage_last_call`), `set_model`, `thought_signature_bypass`, `floor_triggered`, `ceiling_reached`, `receipt`.
A and B have no routing decisions (pinned model): their files hold the per-call records and the outcome. B0 and F have no router log.
`<task>.route.txt`: the `/route` explanation of every decision in a routed run.
