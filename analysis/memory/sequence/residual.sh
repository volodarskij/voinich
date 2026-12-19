#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
PY=${PY:-"$HOME/.cache/voinich-torch/bin/python"}
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
run_residual_comparison() {
  "$PY" residual.py "$1" cross
  local trials=() failed=0
  for model in rnn lstm mamba; do
    "$PY" residual.py "$1" "$model" & trials+=("$!")
  done
  for pid in "${trials[@]}"; do wait "$pid" || failed=1; done
  if [[ $failed != 0 ]]; then return 1; fi
  "$PY" residual.py "$1" score
}
run_residual_comparison ZL & p1=$!
run_residual_comparison IT & p2=$!
wait "$p1"
wait "$p2"
