#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONPATH=".${PYTHONPATH:+:$PYTHONPATH}"
sha256sum --check stem/plan.sha256
python3 stem/measure.py --get
python3 stem/measure.py --view
python3 stem/measure.py > stem/report.txt
python3 stem/extended.py --view
python3 stem/extended.py
python3 stem/caps.py --get --score
python3 stem/check.py > stem/check.txt
