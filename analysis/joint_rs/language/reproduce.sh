#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c inputs.sha256 plan.sha256
python3 -B run.py
python3 -B score.py
python3 -B test.py
python3 -B cross.py
sha256sum -c outputs.sha256
