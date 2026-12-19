#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c plan.sha256 control.sha256 transfer.sha256
(cd extra && sha256sum -c verify.sha256)
JRS_ENGINE=$(mktemp "${TMPDIR:-/tmp}/jrs.XXXXXXXX")
export JRS_ENGINE
trap 'rm -f -- "$JRS_ENGINE"' EXIT
python3 -B joint.py
sha256sum -c frozen.sha256
python3 -B check_blind.py
python3 -B smoke.py
python3 -B manuscript.py
python3 -B validate.py
python3 -B neighbors.py
python3 -B check_neighbors.py
sha256sum --quiet -c results.sha256
