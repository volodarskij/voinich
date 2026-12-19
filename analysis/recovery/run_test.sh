#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
PY="${PY:-python3}"
"$PY" blind/reader.py public/test.jsonl out/blind.tsv
"$PY" separate.py
"$PY" predict.py evaluate &
p1=$!
"$PY" predict.py sensitivity &
p2=$!
(
"$PY" ../hidden/reader/decode.py public/test.jsonl out/unlocked.tsv --pads private/pads.tsv
"$PY" contexts.py --sim 
"$PY" distance.py --sim
) &
p3=$!
(cd structure && "$PY" analyse.py ../out/empty.jsonl ../out/structure)
wait "$p1"; wait "$p2"; wait "$p3"
