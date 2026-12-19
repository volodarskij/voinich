#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0
sha256sum --quiet -c plans.sha256
python3 -c 'import numpy,PIL'
( cd witness; python3 run.py; python3 facsimiles.py; python3 audit.py; python3 show.py
  cd ..; python3 encode.py; sha256sum --quiet -c plans.sha256
  python3 apply_read.py &
  positions_job=$!
  (cd code/reader; python3 reader.py; python3 verify.py)
  python3 grade.py; python3 transfer.py; wait "$positions_job" ) &
history_job=$!
( python3 pilot.py; python3 exposure.py; python3 missing.py; python3 strict.py ) &
cloze_job=$!
( cd prefix; python3 study.py pilot > pilot.txt; sha256sum --quiet -c lock.sha256; python3 study.py test > test.txt; python3 checks.py > checks.txt; sha256sum --quiet -c outputs.sha256
  cd ../switch; python3 pilot.py > pilot.txt; sha256sum --quiet -c prereg.sha256; python3 confirm.py > results.txt
  cd ../review; python3 review.py ) &
rival_job=$!
( python3 fold.py; python3 side.py; python3 last.py; sha256sum --quiet -c rivals/plan.sha256; python3 rivals/check.py ) &
fold_job=$!
( cd echo; sha256sum --quiet -c PLAN.sha256; python3 scan.py; python3 inject.py; python3 audit.py
  cd ../glyph; sha256sum --quiet -c plan.sha256; python3 export.py; python3 measure.py; python3 view.py ) &
echo_job=$!
( python3 links.py; python3 chain.py; python3 judge.py; python3 photos.py; python3 link_power.py ) &
plant_job=$!
for job in "$history_job" "$cloze_job" "$rival_job" "$fold_job" "$echo_job" "$plant_job"; do wait "$job";done
sha256sum --quiet -c plans.sha256
sha256sum --quiet -c results.sha256
python3 verify.py
echo 'PASS stage37'
