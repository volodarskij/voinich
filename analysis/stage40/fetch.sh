#!/bin/bash
set -eu
while read -r name page crop; do
    img="ink/$name.jpg"
    if ! test -s "$img"; then
        curl -fsSL --retry 2 --max-time 40 "https://collections.library.yale.edu/iiif/2/$page/$crop/full/0/default.jpg" -o "$img"
    fi
done <ink/sources.tsv
