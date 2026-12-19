#!/bin/bash
set -eu
cd "$(dirname "$0")"
python3 screen.py
python3 view.py 0 2490 1180 950 260 1
python3 view.py 1 2490 1180 950 260 1
python3 view.py 2 2190 987 950 241 1
python3 view.py 3 2190 987 950 241 1
