#!/bin/bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1
cd "$(dirname "$0")"
sha256sum --quiet -c start.sha256 four.sha256 model.sha256
for name in binary four power shares transform predict verify; do
    python3 -B "$name.py"
done
sha256sum --quiet -c results.sha256
