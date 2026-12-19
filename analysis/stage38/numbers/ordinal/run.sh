#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
sha256sum -c plan.sha256 scores.sha256
python3 cards.py
sha256sum -c scans.sha256
python3 ordinal.py
python3 check.py
