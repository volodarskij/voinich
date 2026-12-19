set -eu
cd "$(dirname "$0")"
python3 cycles.py
for i in 0 1 2; do python3 generate.py "$i"; done
python3 aggregate.py
python3 check.py
