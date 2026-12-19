#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0
python3 counts.py
python3 tally.py
python3 transfer_num.py
python3 numbers/medieval/compare.py
bash numbers/ordinal/run.sh
if [[ "${1:-}" == '--images' ]]; then
  python3 numbers/minims/match.py
fi
python3 series.py --text 'dain chey lsh daiin chey lchedy'
grep '  ./numbers/' results.sha256 | sha256sum --quiet -c -
