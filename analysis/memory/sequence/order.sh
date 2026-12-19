#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
PY=${PY:-"$HOME/.cache/voinich-torch/bin/python"}
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
pids=()
for ed in ZL IT; do
    for series in "mamba" "lstm" "count rnn"; do
        (for mode in $series; do "$PY" order.py "$ed" "$mode"; done) & pids+=("$!")
    done
done
err=0
for id in "${pids[@]}"; do wait "$id" || err=1; done
if [[ $err != 0 ]]; then exit "$err"; fi
for ed in ZL IT; do "$PY" order.py "$ed" score; done
