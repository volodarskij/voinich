#!/bin/sh
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 BLIS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
python3 -B experiment.py
python3 -B permutation.py
python3 -B transfer.py
python3 -B side.py
python3 -B verify.py
python3 -B examples.py
