#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python3 sources.py
sha256sum -c protocol.sha256 register2.sha256 register3.sha256 register4.sha256 registry5.sha256
(cd rings && sha256sum -c input.sha256 boxes.sha256 && sed "s/ /  /" freeze.sha256 | sha256sum -c -)
(cd transfer && sha256sum -c PLAN.sha256)
(cd direction && sha256sum -c plan.sha256)
(cd blind/recovery && sha256sum -c freeze.sha256 && python3 recover.py)
(cd blind/truth && python3 make.py && python3 check.py)
python3 blind/score.py
python3 paths.py
python3 geometry.py
python3 threshold.py
python3 calendar_check.py
python3 rare.py
python3 stars.py
python3 prepare.py
python3 transfer/trial/read_rule.py
python3 transfer.py | tee transfer/log.txt
python3 headroom.py
python3 new_order.py
python3 direction/blind/*.py
python3 assess.py | tee direction/log.txt
(cd direction && sha256sum -c plan.sha256)
(cd transfer && sha256sum -c PLAN.sha256)
(cd rings && python3 rings.py > results.txt && python3 page_control.py > control.txt && python3 boxes.py > boxes_results.txt && python3 boxes_diagram.py)
if [[ "${1:-}" == full ]]; then
  (cd structure && sha256sum -c prereg.sha256 && python3 check.py && python3 study.py && python3 power.py && python3 palette.py && sha256sum -c power.sha256)
  bash payload/run.sh
  (cd blind/recovery && python3 core.py > core.log && python3 partition.py > part.log && python3 additional.py > additional.log && python3 lagged.py > lagged.log && python3 controls.py > controls.log)
fi
sha256sum -c permutation/plan.sha256
python3 permutation/build.py
python3 permutation/public/solve.py
python3 delete.py
python3 robustness.py | tee robustness.log
python3 checks.py | tee check.log

sha256sum -c pleiades/plan.sha256
python3 sector.py | tee pleiades/results.txt
