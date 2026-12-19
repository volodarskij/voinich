#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0
sha256sum --quiet -c {width/plan,physical/plan,review,column/prereg,split/design,seam/protocol,seam/points}.sha256
(cd language && sha256sum --quiet -c prereg.sha256)
python3 width/measure.py > width/counts.txt
python3 width/fetch.py
python3 width/power.py > width/power.txt
python3 width/check.py > width/result.txt
python3 width/review.py > width/review.txt
python3 holes/grab.py
python3 holes/audit.py > holes/check.txt
python3 physical/scan.py
sha256sum --quiet -c physical/plan.sha256
python3 physical/measure_top.py > physical/results.txt
python3 physical/compare.py > physical/compare.txt
python3 width/editions.py > width/editions.txt
python3 seam/source.py
python3 anchor/check.py > anchor/results.json
python3 anchor/shapes.py > anchor/shapes.json
python3 column/get.py
python3 split/study.py
sha256sum --quiet -c column/prereg.sha256 split/design.sha256
python3 column/compare.py > column/compare.txt &
ranking=$!
python3 split/score.py > split/score.txt
(cd radial && python3 measure.py > results.txt) &
geometry=$!
(cd language && python3 test.py pilot > pilot.txt && python3 test.py holdout > holdout.txt && python3 direct.py > direct.txt) &
language=$!
(cd scribe && python3 scribe.py > results.txt && python3 lexical.py > lexical.txt && python3 merged.py > merged.txt && python3 checks.py > checks.txt) &
scribe=$!
wait "$geometry"
(cd radial && python3 separation.py > separation.txt)
python3 seam/measure.py > seam/result.txt
python3 seam/onset.py > seam/onset.txt
wait "$ranking"
wait "$language"
wait "$scribe"
python3 verify.py
for j in 1 2; do python3 score_new.py column "column/reader$j.tsv" > /dev/null; python3 score_new.py split "split/reader$j.tsv" > /dev/null; done
sha256sum --quiet -c artifacts.sha256
echo 'All checks passed.'
