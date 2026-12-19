#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
sha256sum --quiet -c before.sha256
for v in "$@"; do
  echo "start $v" >&2
  OMP_NUM_THREADS="${OMP_NUM_THREADS:-3}" ./project ../corpus/book.txt "../corpus/$v.txt" "../out/$v.raw.tsv" > "../out/$v.stats"
  echo "$v $(cat "../out/$v.stats")" >&2
done
