#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0
sha256sum --quiet -c plans.sha256
if [[ "${1:-}" == '--images' ]]; then
  python3 get.py
  python3 measure.py --pilot
  python3 measure.py
  python3 extras.py
fi
python3 panels.py
python3 bank.py
(cd writing; python3 writing.py; python3 extra.py; python3 check.py)
python3 test.py
python3 face.py
python3 read_ink.py --check
python3 conditional.py
if [[ "${1:-}" == '--images' ]]; then
  (cd audit; python3 angles.py; python3 edges.py; python3 audit.py; python3 verify.py)
fi
(cd history; python3 check.py)
(cd composition; python3 compare.py; python3 holdout.py; python3 sensitivity.py; python3 check_split.py) &
composition=$!
(python3 theme.py; python3 predict.py; python3 predict.py --download; python3 reveal.py; python3 calib.py; python3 robust.py; python3 hands.py; python3 cross.py; python3 variants.py) &
plants=$!
(python3 confound/randomize.py; python3 confound/geometry.py; python3 confound/vertical.py; python3 confound/check.py) &
layout=$!
wait "$composition"
wait "$plants"
wait "$layout"
python3 factory.py
(cd blind/reader; python3 joint.py; python3 solo.py; python3 verify.py; sha256sum --quiet -c SHA256SUMS)
python3 grade.py
python3 choice.py
python3 third.py
bash numbers/run.sh "$@"
python3 rank_drawings.py --check
(cd blind/fresh; python3 transfer.py)
sha256sum --quiet -c plans.sha256
python3 verify.py "$@"
sha256sum --quiet -c results.sha256
