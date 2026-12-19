#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0
sha256sum --quiet -c design.sha256 cite/hash glyph/cards.sha256
python3 source.py
python3 fetch.py
python3 register.py > mirror/results.txt &
p1=$!
python3 correspondence.py > mirror/reverse.txt &
p2=$!
python3 cards.py
python3 grade.py > glyph/result.txt
python3 spaces.py > glyph/gaps.txt
python3 atlas.py > glyph/atlas.txt &
p3=$!
python3 infrared.py > glyph/ir.txt
python3 infrared_check.py > glyph/ir_local.txt
(cd key && sha256sum --quiet -c PLAN.sha256 EXTRA.sha256 && python3 check.py && python3 genres.py && python3 audit.py && sha256sum --quiet -c MANIFEST.sha256) &
p4=$!
(cd groups && python3 grouping.py && sha256sum --quiet -c reproducibility.sha256) &
p5=$!
(cd rare && bash reproduce.sh && sha256sum --quiet -c measured.sha256) &
p6=$!
(cd repeat && sha256sum --quiet -c protocol.sha256 joined-protocol.sha256 && python3 check.py | diff -u results.txt - && python3 joined.py | diff -u joined.txt -) &
p7=$!
(cd paint && python3 fetch.py && python3 analyze.py && sha256sum --quiet -c references.sha256 results.sha256)
(cd number && sha256sum --quiet -c sha256.txt && python3 compare.py && sha256sum --quiet -c results.sha256)
python3 mixed/eva_check.py | diff -u mixed/eva_check.txt -
python3 adjacent.py > first/copy.txt
python3 margins.py > rows/results.txt
python3 coincidences.py > rows/association.txt
python3 dd.py > rows/multitest.txt
python3 cite/make.py
python3 cite/reader1/solve.py
python3 cite/reader2/reader.py
sha256sum --quiet -c cite/hash glyph/cards.sha256
python3 cite/score.py > cite/results.txt
python3 cite/restrict.py > cite/refined.txt
python3 locate.py > cite/check.txt
for p in "$p1" "$p2" "$p3" "$p4" "$p5" "$p6" "$p7"; do wait "$p"; done
sha256sum --quiet -c results.sha256
echo 'Verified stage 33'
