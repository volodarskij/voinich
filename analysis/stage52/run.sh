set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1
python3 records.py
python3 binary.py
python3 predict.py
python3 hand.py
python3 dependence.py > mi.txt
python3 info.py ZL > zl.txt
python3 info.py IT > it.txt
cat compressionZL.tsv > compression.tsv
tail -n +2 compressionIT.tsv >> compression.tsv
cat zl.txt it.txt > compression.txt
