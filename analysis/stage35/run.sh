#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0
sha256sum --quiet -c plans.sha256
python3 -c 'import numpy,cv2,PIL'
( cd trace; bash rerun.sh; sha256sum --quiet -c SHA256SUMS ) &
a=$!
( cd copy; bash repeat.sh; sha256sum --quiet -c reproducibility.sha256 ) &
b=$!
( cd gapcheck; sha256sum --quiet -c plan.sha256 conditional_plan.sha256; python3 check.py; python3 conditional.py; sha256sum --quiet -c outputs.sha256 ) &
c=$!
( python3 history/fetch.py; python3 extract.py; python3 history_test.py; python3 make.py
  (cd control/reader && python3 read.py)
  python3 grade.py; python3 strict.py ) &
d=$!
( python3 pairs.py; python3 split.py; python3 exchange.py; python3 repair.py; python3 routes.py ) &
e=$!
PYTHONPATH=. python3 signs/inventory.py
PYTHONPATH=. python3 signs/samples.py
python3 picture.py
python3 crossviews.py
python3 cross.py
python3 compare.py
wait "$d"
( cd histwrap; sha256sum --quiet -c plan.sha256 volume-plan.sha256; python3 run.py ) &
f=$!
python3 inner.py
for job in "$a" "$b" "$c" "$e" "$f"; do wait "$job";done
python3 size.py
sha256sum --quiet -c plans.sha256
sha256sum --quiet -c results.sha256
python3 verify.py
echo 'PASS stage35'
