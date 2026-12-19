#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
PY=${PY:-"$HOME/.cache/voinich-torch/bin/python"}
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
"$PY" prepare.py
pids=()
for ed in ZL IT; do
    for i in 0 1; do
        "$PY" net.py "$ed" --split 2 --index "$i" & pids+=("$!")
    done
done
failed=0
for pid in "${pids[@]}"; do wait "$pid" || failed=1; done
exit "$failed"
