set -eu
cd "$(dirname "$0")"
find . -type f \( -name '*.txt' -o -name '*.tsv' -o -name '*.json' -o -name '*.csv' -o -name '*.jpg' \) | LC_ALL=C sort | xargs sha256sum > artifacts.sha256
