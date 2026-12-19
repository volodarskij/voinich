# CantusCorpus v1.0

Dataset by Digital Analysis of Chant Transmission (DACT). [Release v1.0, 8 December 2025](https://github.com/dact-chant/CantusCorpus/releases/tag/v1.0). [Release metadata with checksums](data/latest.json). The dataset and the reduced transcription table in this directory are distributed under [Creative Commons Attribution–NonCommercial–ShareAlike 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). The original creators have not endorsed this experiment.

[corpus.py](corpus.py) reads the published CSV. Each nonempty full_text or incipit is normalized to lowercase ASCII, with j folded into i, v into u, marks and spaces removed, and sequences shorter than twelve letters excluded. Only the first instance of each resulting letter sequence is kept. The compressed table records source line (1-based data row with a for full text and b for incipit), Cantus ID when present, chant link, field and reduced text. A row is a sequence identifier, not a count of independent musical works. No audio, notation or melody field is used. Generated research tables refer to those identifiers with prefix chant.

To reconstruct the reduced input from scratch, run these commands from analysis/delta63/chant.

~~~sh
curl --fail --location https://github.com/dact-chant/CantusCorpus/releases/download/v1.0/chants.csv --output data/chants.csv
echo '9c34b2de342cbb668fbc8883fe56e7a598f18e0b4f6637358421e47f888a19de  data/chants.csv' | sha256sum --check
python3 -B corpus.py
~~~

Individual concordances consulted for interpretation include [Cantus 004796](https://cantusdatabase.org/chant/199128/), [Cantus 509504.1](https://cantusdatabase.org/chant/702201/) and [Cantus 003592](https://cantusdatabase.org/chant/705726/).
