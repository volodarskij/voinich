#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c protocol.sha256
test -s RF1b-e.txt || curl -fsSL https://www.voynich.nu/data/RF1b-e.txt -o RF1b-e.txt
python3 inventory.py > inventory.txt
python3 fetch.py
python3 zones.py
python3 extra.py
python3 candidates.py --fetch
python3 measure.py > measured.txt
python3 audit.py > audit.txt
cat audit.txt
