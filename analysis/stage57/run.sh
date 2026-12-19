set -eu
cd "$(dirname "$0")"
python3 automata.py
python3 validate.py
python3 viewer.py
