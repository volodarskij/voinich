#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
sha256sum --quiet -c design.sha256
python3 experiment.py
python3 follow.py
python3 cross.py
(cd agree && python3 agree.py && sha256sum --quiet -c checks.sha256)
python3 length.py
(cd motor && python3 test_motor.py && python3 joint.py && python3 check.py && sha256sum --quiet -c results.sha256)
python3 space/space.py
python3 pixels/pixels.py
python3 ink/scan.py
python3 demo/demo.py --check
python3 demo/demo.py | cmp - demo/cards.txt
python3 view.py
python3 verify.py
