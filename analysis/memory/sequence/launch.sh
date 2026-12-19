#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
PY=${PY:-"$HOME/.cache/voinich-torch/bin/python"}
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
"$PY" inputs.py
pids=()
for ed in ZL IT; do
    for series in "mamba" "lstm" "base count rnn"; do
        "$PY" train.py "$ed" $series & pids+=("$!")
    done
done
err=0
for id in "${pids[@]}"; do wait "$id" || err=1; done
exit "$err"
