#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1
python3 -B setup.py
python3 -B make.py
g++ -O3 -std=c++17 screen.cpp -o tmp/screen
g++ -O3 -std=c++17 joint.cpp -o tmp/joint
python3 -B run.py
python3 -B joint.py
python3 -B summary.py
