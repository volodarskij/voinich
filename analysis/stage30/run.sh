#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0
sha256sum -c fixtures.sha256 design.sha256 exact.sha256 contrast.sha256 power.sha256 echo.sha256 recognition/design.sha256 edge/plan.sha256 edge/typo.sha256 variant/plan.sha256 synthetic/transfer.sha256
(cd scribe && sha256sum -c plan.sha256)
python3 material.py
python3 excerpts.py
python3 audit/audit.py
python3 frames/audit.py
python3 scribe/test_scribe.py
python3 test.py > result.txt
python3 framecheck.py > corrected.txt
python3 echo.py > echo.txt
python3 recognition/build.py
python3 recognition/score.py > recognition/results.txt
python3 edge/build.py
python3 follow/fetch.py
python3 follow/check.py > follow/results.txt
(cd pigment && python3 samples.py && python3 register.py && python3 corpus.py)
python3 variant/align.py > variant/results.txt
python3 synthetic/transfer.py > synthetic/transfer.txt
python3 edge/score.py > edge/results.txt
python3 synthetic/evaluate.py > synthetic/evaluation.txt
if [[ "${1:-}" == full ]]; then
  python3 lexical.py > lexical.txt &
  lex=$!
  python3 power.py > power.txt &
  power=$!
  (cd synthetic/reader && python3 solve.py && python3 verify.py)
  (cd synthetic/author && python3 generate.py)
  python3 synthetic/loose.py > synthetic/loose.txt
  wait "$power"
  wait "$lex"
fi
sha256sum -c fixtures.sha256
python3 verify.py
