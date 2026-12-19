#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
python_bin="${PY:-python3}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
sha256sum --quiet -c PLAN.sha256 blind/reader_plan.sha256
for folder in sequence boundary topic decay; do
  (cd "$folder" && sha256sum --quiet -c ./*.sha256)
done
(cd blind && sha256sum --quiet -c design.sha256 submitted.sha256
 (cd private && sha256sum --quiet -c ../public/key.sha256)
 "$python_bin" private/generate.py --check
 "$python_bin" private/score.py --json | cmp - report.json)
"$python_bin" boundary/verify.py
"$python_bin" sequence/verify.py
"$python_bin" sequence/residual_check.py
"$python_bin" sequence/calibration_check.py
echo 'Memory checks passed'
