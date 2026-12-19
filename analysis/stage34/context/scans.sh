#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
while read -r name id region; do
  curl -fsSL --max-time 40 --retry 2 "https://collections.library.yale.edu/iiif/2/$id/$region/full/0/default.jpg" -o "$name.jpg"
done <<'PAIRS'
f104r 1006256 100,1830,2400,380
f114v 1006273 200,1360,2340,380
f66r 1006192 115,2970,1090,650
f116v 1006277 300,200,2150,510
PAIRS
