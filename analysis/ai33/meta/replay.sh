#!/bin/bash
# Keep the signed originals intact. Recompute in a private temporary directory.
set -euo pipefail
cd "$(dirname "$0")"
PY=${PYTHON:-"$HOME/.cache/voinich-torch/bin/python"}
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
for f in design inputs frozen_code fitted public submitted; do sha256sum --check "$f.sha256"; done
orig=$PWD
root=$(mktemp -d "$orig/.replay.XXXXXX")
trap 'rm -rf -- "$root"' EXIT
target="$root/analysis/ai33/meta"
mkdir -p "$target" "$root/analysis/ai33/blind/public"
ln -s "$(realpath ../../../data)" "$root/data"
ln -s "$(realpath ../../stage31)" "$root/analysis/stage31"
cp ../blind/public/books.jsonl "$root/analysis/ai33/blind/public"
cp make.py samples.py features.py check.py model.py evaluate.py "$target"
cd "$target"
"$PY" make.py > pilot.txt
"$PY" check.py
"$PY" samples.py
"$PY" model.py
for which in internal blind real; do "$PY" evaluate.py "$which"; done
for file in scores.json new_spans.tsv spanish.tsv predictions.tsv no_space.tsv linear.tsv distance.tsv voynich.tsv loci.tsv pilot.txt; do
    cmp "$orig/$file" "$file"
done
echo 'All ten reports match byte for byte.'
