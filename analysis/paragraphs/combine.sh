#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export PY="${PY:-python3}"
printf '%s\n' 'ZL 0' 'IT 0' 'ZL 1' 'IT 1' 'ZL 2' 'IT 2' 'ZL 3' 'IT 3' | xargs -P "${JOBS:-4}" -n 2 "$PY" stacked.py
"$PY" stacked.py
