#!/bin/sh
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
(cd controls && python3 run.py > sizes.txt && python3 robustness.py && sha256sum -c verify.sha256)
(cd key && python3 run.py > results.txt && python3 exhaustive.py > extension.txt)
(cd units && python3 run.py > results.txt && python3 sensitivity.py)
(cd images && python3 experiment.py)
python3 make_blind.py
sha256sum -c seal.sha256
python3 check_blind.py
python3 blind_score.py
python3 transfer.py > diagnostics.txt
