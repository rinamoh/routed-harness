#!/usr/bin/env bash
# One command to run any configuration through Harbor (deliverable 1).
# Usage:  scripts/run_config.sh <A|B> <task> [<task> ...]
#         scripts/run_config.sh <A|B> @tasks/tuning.txt      (one task name per line)
# Env:    N=<parallel trials> (default 1)
# Every run: keys loaded from ~/.trp2-keys.env (outside the repo), Pi pinned to 1.8.0,
# nvm installed without git clone (METHOD=script), setup crashes retried (F-D3),
# key-leak check, and a one-screen summary written next to the run.
set -euo pipefail

CONFIG="${1:?config A or B}"; shift
[ $# -ge 1 ] || { echo "give at least one task or @file"; exit 1; }

case "$CONFIG" in
  A) MODEL="google/gemini-3.1-flash-lite";              KEY="GEMINI_API_KEY" ;;
  B) MODEL="nvidia/nvidia/nemotron-3.5-lightning-30b-a3b"; KEY="NVIDIA_API_KEY" ;;
  *) echo "unknown config $CONFIG (D/E/F added with the plugin)"; exit 1 ;;
esac

set -a; source "$HOME/.trp2-keys.env"; set +a
[ -n "${!KEY:-}" ] || { echo "$KEY is not set in ~/.trp2-keys.env"; exit 1; }

TASKS=()
for t in "$@"; do
  if [[ "$t" == @* ]]; then
    while IFS= read -r line; do [ -n "$line" ] && TASKS+=("$line"); done < "${t#@}"
  else
    TASKS+=("$t")
  fi
done
INC=()
for t in "${TASKS[@]}"; do
  [[ "$t" == swe-rebench/* ]] || t="swe-rebench/$t"
  INC+=(-i "$t")
done

OUT="runs/$CONFIG"
mkdir -p "$OUT"
harbor run -d "swe-rebench/swe-rebench-leaderboard" "${INC[@]}" \
  -a pi -m "$MODEL" --api-key-name "$KEY" --ak version=1.8.0 \
  --ae METHOD=script -r 2 --retry-include NonZeroAgentExitCodeError \
  -n "${N:-1}" -o "$OUT" || true

JOB="$(ls -td "$OUT"/*/ | head -1)"

LEAK=0
for k in GEMINI_API_KEY NVIDIA_API_KEY OPENROUTER_API_KEY; do
  v="${!k:-}"
  if [ -n "$v" ] && grep -rlF "$v" runs/ >/dev/null 2>&1; then
    echo "!!! KEY LEAK: $k found under runs/ - do NOT commit; tell Claude"; LEAK=1
  fi
done
[ "$LEAK" = 0 ] && echo "key-leak check: clean"

python3 scripts/summarize_run.py "$JOB" | tee "$JOB/SUMMARY.txt"
