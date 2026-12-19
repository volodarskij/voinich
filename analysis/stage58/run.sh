set -eu
cd "$(dirname "$0")"
python3 compress.py
python3 compare.py
python3 viewer.py
