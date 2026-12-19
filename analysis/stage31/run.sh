#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0
sha256sum -c design.sha256 reader/plan.sha256 reader/submitted.sha256 homolog/plan.sha256 homolog/submitted.sha256 alternation/design.sha256 alternation/follow.sha256 alternation/gap.sha256 visual/freeze.sha256
python3 historical/extract.py
python3 german/extract.py > /dev/null
python3 english/parse.py
python3 english/pairs.py
python3 challenge/private/verify.py
python3 hblind/private/verify.py
python3 parity/test_parity.py
python3 proof/bound.py | diff -u proof/bound.json -
python3 tests/check.py
python3 visual/predict.py
python3 visual/evaluate.py > visual/result.txt
python3 visual/effect.py > visual/effect.txt
python3 benchmark.py > tests/benchmark.txt
python3 clique.py > tests/clique.txt
python3 ambiguity.py > tests/ambiguity.txt
python3 reader/solve.py submit
sha256sum -c reader/submitted.sha256
python3 reader/evaluate.py > reader/score.txt
python3 homolog/evaluate.py > homolog/results.txt
if [[ "${1:-}" == full ]]; then
  python3 parity/parity.py > /dev/null &
  parity=$!
  python3 author_model/experiment.py > /dev/null &
  am=$!
  python3 homolog/read.py submit &
  hs=$!
  python3 alternation/test.py > alternation/results.txt
  python3 alternation/follow.py > alternation/follow.txt
  python3 alternation/line_start.py > alternation/line_start.txt
  python3 alternation/gap.py > alternation/gap.txt
  python3 alternation/restart.py > alternation/restart.txt
  python3 alternation/reflow.py > alternation/reflow.txt
  python3 visual/get.py
  python3 visual/lines.py
  python3 reader/solve.py pilot > reader/pilot.txt
  python3 reader/solve.py ms > reader/real.txt
  python3 homolog/read.py ms > homolog/ms.txt
  python3 homolog/segment.py > homolog/segment.txt
  python3 homolog/read.py pilot > homolog/pilot.txt
  wait "$hs"
  wait "$am"
  wait "$parity"
  sha256sum -c homolog/submitted.sha256
  python3 homolog/evaluate.py > homolog/results.txt
  python3 challenge/private/build.py
  python3 challenge/private/verify.py
  python3 hblind/private/verify.py
  python3 tests/check.py
fi
sha256sum -c --quiet artifacts.sha256
echo 'All checks passed.'
