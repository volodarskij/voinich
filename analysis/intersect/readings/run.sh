#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
g++ -std=c++17 -O3 -Wall -Wextra engine.cpp -o engine
g++ -std=c++17 -O3 -Wall -Wextra check.cpp -o check
python3 -B search.py
python3 -B nulls.py
python3 -B report.py
python3 -B broad.py
python3 -B verify.py
python3 -B blind.py
python3 -B witness.py
