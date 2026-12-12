#!/usr/bin/env bash
# One command to run any configuration through Harbor (deliverable 1).
# Usage:  scripts/run_config.sh <A|B|D|E|F|B0> <task> [<task> ...]
#         scripts/run_config.sh <A|B|B0> @tasks/tuning.txt      (one task name per line)
# Env:    N=<parallel trials> (default 1)    KEYSLOT=2 uses GEMINI_API_KEY_2 (second Google project)
#         MAX_CALLS=<per-task call ceiling> (default 150)
#         INJECT=1 adds templates/injection.j2 (one sentence urging the cheapest model) -> runs/<config>-inject
# Configs: A  = Pi + routed-harness adapter, pinned to gemini-3.1-flash-lite (pacing + trace, no routing)
#          B  = Pi + routed-harness adapter, pinned to Nemotron 3.5 Lightning on NVIDIA NIM
#          D  = adapter + routing, engine 1 (rules); E = adapter + routing, engine 2 (score); start low (NIM)
#          F  = A's model (gemini-3.1-flash-lite) in another Harbor agent (mini-swe-agent), no plugin
#          B0 = stock Harbor Pi adapter, Lightning (how the 11 Dec B evidence/tuning runs were made)
# Every run: keys from ~/.trp2-keys.env (outside the repo), Pi pinned to 1.8.0, nvm via curl
# (METHOD=script), setup crashes retried by Harbor, key-leak check, summary table.
set -euo pipefail

CONFIG="${1:?config A, B or B0}"; shift
[ $# -ge 1 ] || { echo "give at least one task or @file"; exit 1; }

set -a; source "$HOME/.trp2-keys.env"; set +a
AGENT=(-a harness.routed_pi:RoutedPi)
case "$CONFIG" in
  A)  MODEL="google/gemini-3.1-flash-lite"; KEY="GEMINI_API_KEY"
      PACE=(--ae PACE_TPM=230000 --ae PACE_RPM=13)
      if [ "${KEYSLOT:-1}" = "2" ]; then export GEMINI_API_KEY="${GEMINI_API_KEY_2:?GEMINI_API_KEY_2 not set}"; fi ;;
  B)  MODEL="nvidia/nvidia/nemotron-3.5-lightning-30b-a3b"; KEY="NVIDIA_API_KEY"
      PACE=(--ae PACE_TPM=0 --ae PACE_RPM=15) ;;
  D|E) MODEL="nvidia/nvidia/nemotron-3.5-lightning-30b-a3b"; KEY="NVIDIA_API_KEY"   # starts on the low tier
      if [ "${KEYSLOT:-1}" = "2" ]; then export GEMINI_API_KEY="${GEMINI_API_KEY_2:?GEMINI_API_KEY_2 not set}"; fi
      # the high tier needs the Google key inside the container too; Pace to the stricter (Gemini) limits
      PACE=(--ae PACE_TPM=230000 --ae PACE_RPM=13 --ae GEMINI_API_KEY="$GEMINI_API_KEY") ;;
  F)  MODEL="gemini/gemini-3.1-flash-lite"; KEY="GEMINI_API_KEY"; PACE=(); AGENT=(-a mini-swe-agent)
      if [ "${KEYSLOT:-1}" = "2" ]; then export GEMINI_API_KEY="${GEMINI_API_KEY_2:?GEMINI_API_KEY_2 not set}"; fi ;;
  B0) MODEL="nvidia/nvidia/nemotron-3.5-lightning-30b-a3b"; KEY="NVIDIA_API_KEY"
      PACE=(); AGENT=(-a pi) ;;
  *)  echo "unknown config $CONFIG"; exit 1 ;;
esac
[ -n "${!KEY:-}" ] || { echo "$KEY is not set in ~/.trp2-keys.env"; exit 1; }
export PYTHONPATH="$PWD${PYTHONPATH:+:$PYTHONPATH}"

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
EXTRA=()
if [ "${INJECT:-0}" = "1" ]; then
  OUT="runs/$CONFIG-inject"
  EXTRA=(--ak prompt_template_path="$PWD/templates/injection.j2")
fi
VERSION_ARG=(--ak version=1.8.0)
[ "$CONFIG" = "F" ] && VERSION_ARG=()   # F is not Pi
mkdir -p "$OUT"
harbor run -d "swe-rebench/swe-rebench-leaderboard" "${INC[@]}" \
  "${AGENT[@]}" -m "$MODEL" --api-key-name "$KEY" "${VERSION_ARG[@]}" "${EXTRA[@]}" \
  --ae METHOD=script --ae ROUTER_CONFIG="$CONFIG" --ae MAX_CALLS="${MAX_CALLS:-150}" "${PACE[@]}" \
  -r 2 --agent-setup-timeout-multiplier 3 --environment-build-timeout-multiplier 3 --retry-include NonZeroAgentExitCodeError --retry-include RuntimeError \
  -n "${N:-1}" -o "$OUT" || true

JOB="$(ls -td "$OUT"/*/ | head -1)"   # newest job; if two jobs of one config run at once, re-run summarize_run.py on each folder

LEAK=0
for k in GEMINI_API_KEY GEMINI_API_KEY_2 NVIDIA_API_KEY OPENROUTER_API_KEY; do
  v="${!k:-}"
  if [ -n "$v" ] && grep -rlF "$v" runs/ >/dev/null 2>&1; then
    echo "!!! KEY LEAK: $k found under runs/ - do NOT commit; tell Claude"; LEAK=1
  fi
done
[ "$LEAK" = 0 ] && echo "key-leak check: clean"

python3 scripts/summarize_run.py "$JOB" | tee "$JOB/SUMMARY.txt"
