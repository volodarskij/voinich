#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1
sha256sum -c prereg.sha256
sha256sum -c input.sha256
gcc -O3 -fPIC -shared solver.c -o solver.so -lm
python3 data.py >counts.log
for db in ZL IT LAT NULL; do
  python3 measure.py "$db" > "$db.log"
  if [[ "$db" != NULL ]]; then
    python3 symmetry.py "$db" > "${db}_sym.log"
  fi
done
python3 report.py
python3 diagnostic.py
