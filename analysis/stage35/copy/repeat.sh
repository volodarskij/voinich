#!/usr/bin/env bash
# Run with bash repeat.sh from any directory. No network or third party packages beyond numpy.
set -eu -o pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
sha256sum --check REGISTER.sha256 PREDICT.sha256
python3 confirm.py
python3 -u confirm.py --test | tee counts.txt
python3 predict.py
python3 sensitivity.py
python3 diagnostics.py
python3 isolated.py
