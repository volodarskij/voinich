#!/bin/bash
set -eu
cd "$(dirname "$0")"
export PYTHONPATH="/tmp/ms34libs${PYTHONPATH:+:${PYTHONPATH}}"
export PYTHONDONTWRITEBYTECODE=1
python3 measure.py > measure.log
python3 compare.py > compare.log
python3 matched.py > matched.log
python3 checks.py > checks.log
python3 verify.py > verify.log
