#!/bin/sh
# Run in this checkout, using the original images and text files already here.
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONHASHSEED=0
for manifest in inputs follow breaks optics transfer scripts historical; do
    sha256sum --quiet -c "$manifest.sha256"
done
for job in order rays check_order breaks inventory optics detect transfer gallery historical consistency opposite verify; do
    echo "$job.py"
    if [ "$job" = detect ]; then sha256sum --quiet -c detection.sha256; fi
    if [ "$job" = consistency ]; then sha256sum --quiet -c consistency.sha256; fi
    if [ "$job" = opposite ]; then sha256sum --quiet -c opposite.sha256; fi
    python3 -B "$job.py"
done
sha256sum --quiet -c results.sha256
echo "MS 408 — контрольные суммы результатов совпали."
