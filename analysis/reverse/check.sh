#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
py=${PY:-python3}
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
sha256sum --quiet -c ./*.sha256
for folder in neural latent free detect surprise feedback tempered; do
  (cd "$folder" && sha256sum --quiet -c ./*.sha256)
done
"$py" verify.py
"$py" engine/audit.py
"$py" detect/verify.py
"$py" surprise/verify.py
"$py" free/verify.py
if [[ "${1:-}" == '--deep' ]]; then
  (
    "$py" engine/audit.py --real
    "$py" neural/audit.py
    "$py" free/generate.py --check
    "$py" latent/verify.py
  ) & a=$!
  (
    "$py" neural/experiment.py --check
    "$py" surprise/run.py --check
  ) & b=$!
  jobs=("$a" "$b")
  for ed in ZL IT; do
    (
      "$py" feedback/run.py "$ed" --check
      "$py" tempered/run_weak.py "$ed" --check
    ) & jobs+=("$!")
  done
  status=0
  for job in "${jobs[@]}"; do wait "$job" || status=1; done
  if [[ $status != 0 ]]; then exit "$status"; fi
fi
echo 'Verification passed'
