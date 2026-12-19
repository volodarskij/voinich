#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0
unset WRONG_EXIF
sha256sum --quiet -c plans.sha256
python3 -c 'import numpy,cv2,PIL'
(
 cd variant
 for file in test_variant calibrate simple suffix conditional matched check; do python3 "$file.py"; done
 sha256sum --quiet -c hashes.sha256
) &
pa=$!
(
 cd room
 python3 test.py > output
 python3 glyph.py > glyph_output
 python3 scans.py
 python3 gapscans.py
 python3 distance.py
) &
pb=$!
(
 cd debit
 python3 debit.py
 python3 extensions.py
 python3 verify.py
) &
pc=$!
(
 python3 links.py
 python3 chance.py
 python3 audit/check.py
) &
pd=$!
python3 field.py | diff -u pilot/raw.txt -
python3 align.py
python3 optics.py
python3 strokes.py
python3 back/measure.py
python3 bleed.py
python3 notch.py
python3 confirm.py
python3 tie.py
python3 menu.py
python3 grade.py
python3 scoreit.py
python3 read_notch.py --f116v tip/other/{P102,P103,P118,P119}.jpg
python3 context/check.py
( cd hand && python3 run.py && sha256sum --quiet -c check.sha256 )
python3 make.py
( cd imitate/reader && python3 read.py )
python3 scorem.py
for job in "$pa" "$pb" "$pc" "$pd";do wait "$job";done
sha256sum --quiet -c plans.sha256
sha256sum --quiet -c results.sha256
python3 verify.py
echo 'PASS stage34'
