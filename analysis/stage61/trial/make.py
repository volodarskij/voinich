"""Rebuild the blinded source-retrieval test and its separate answer key."""
import json
from pathlib import Path
import random
import re

HERE = Path(__file__).resolve().parent
REF = HERE.parents[2] / "data" / "ref"
LANGS = "latin italian german french english spanish".split()
R = random.Random(0x671FA6BBE791B094)
DATA = {lang: re.findall(r'[^\W\d_]+', (REF / (lang + ".txt")).read_text(encoding="utf-8").lower())
        for lang in LANGS}
MODES = ["simple"] * 4 + ["noise_10pct", "alternate_25pct", "collisions", "noise_18pct"]
SYLLABLES = [a + b + c for a in ("", "q", "ch", "k", "sh", "d", "t", "l", "s", "p")
             for b in ("o", "a", "eo", "ee", "ai") for c in ("y", "n", "r", "l", "m")]


def passage(words, size):
    start = R.randrange(len(words) // 10, 9 * len(words) // 10 - size)
    return start, words[start:start + size]


def control(words, size, index):
    if index % 2:
        return "iid", R.choices(words, k=size)
    _, sample = passage(words, size)
    R.shuffle(sample)
    return "shuffled", sample


def encode(words, mode):
    used = set()

    def fresh():
        while True:
            code = R.choice(SYLLABLES) + R.choice(SYLLABLES)
            if code not in used:
                used.add(code)
                return code

    mapping = {word: fresh() for word in dict.fromkeys(words)}
    if mode == "collisions":
        keys = R.sample(list(mapping), len(mapping))
        for i in range(0, len(keys) // 3, 2):
            mapping[keys[i]] = mapping[keys[i + 1]]
    tokens = [mapping[word] for word in words]
    if mode.startswith("noise"):
        rate = 0.10 if mode == "noise_10pct" else 0.18
        for i in R.sample(range(len(words)), round(rate * len(words))):
            tokens[i] = fresh()
    elif mode == "alternate_25pct":
        alt = {word: fresh() for word in mapping}
        for i in R.sample(range(len(words)), round(0.25 * len(words))):
            tokens[i] = alt[words[i]]
    else:
        assert mode in ("simple", "collisions")
    if mode == "simple":
        assert len(set(tokens)) == len(set(words))
        assert all(mapping[w] == t for w, t in zip(words, tokens))
    assert len(words) == len(tokens) and all(t.isalpha() for t in tokens)
    return tokens


def build():
    trials = []
    for positive in (True, False):
        languages = R.sample(LANGS, 6) + R.sample(LANGS, 2)
        for i, (lang, mode) in enumerate(zip(languages, MODES)):
            n = R.randint(70, 120)
            if positive:
                start, words = passage(DATA[lang], n)
                method = mode
            else:
                start = None
                kind, words = control(DATA[lang], n, i)
                method = kind + "+" + mode
            assert len(words) == n
            trials.append((encode(words, mode), lang if positive else None, start, method))
    R.shuffle(trials)
    blind, truth = [], []
    for index, (tokens, source, start, method) in enumerate(trials, 1):
        key = f"T{index:02d}"
        blind.append(dict(id=key, tokens=tokens))
        truth.append(dict(id=key, source=source, start=start, method=method))
    assert len(blind) == len(truth) == 16
    assert sum(t['source'] is None for t in truth) == 8
    for name, entries in [('blind', blind), ('truth', truth)]:
        output = json.dumps(entries, ensure_ascii=False, indent=2) + "\n"
        (HERE / (name + ".json")).write_text(output, encoding='utf-8')


if __name__ == "__main__":
    build()
