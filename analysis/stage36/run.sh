#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0
sha256sum --quiet -c plans.sha256
python3 -c 'import numpy,PIL'
( cd verse; python3 test_verse.py; python3 followup.py; python3 check.py ) &
a=$!
( bash stem/reproduce.sh; sha256sum --quiet -c stem/outputs.sha256 ) &
b=$!
( python3 control_views.py; python3 recipe.py; python3 factory.py; sha256sum --quiet -c plans.sha256; python3 clue/reader/read.py; python3 grade.py; python3 audit.py ) &
c=$!
( python3 heads.py ) &
d=$!
( python3 get.py; python3 layout.py; python3 align.py; python3 hand.py; python3 scan.py; python3 targets.py ) &
e=$!
python3 flourish.py
python3 tip.py
python3 room.py
python3 edge.py
python3 edgescore.py
for job in "$a" "$b" "$c" "$d" "$e"; do wait "$job";done
sha256sum --quiet -c plans.sha256
sha256sum --quiet -c results.sha256
python3 verify.py
echo 'PASS stage36'
