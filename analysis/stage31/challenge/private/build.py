"""One fixed blind benchmark, standard Python. See README.md for the design."""
from __future__ import annotations

import collections
import hashlib
import hmac
import json
from pathlib import Path
import random
import re
import resource
import string
import sys
import time
import unicodedata

HERE = Path(__file__).resolve().parent
SEED = bytes.fromhex((HERE / "seed.txt").read_text().strip())
START, CPU = time.perf_counter(), time.process_time()
ABC = string.ascii_lowercase
K = 80
N = 17
TRAIN = 12
TEST = N - TRAIN
SPLIT = 19
POS = ("shared", "separate", "oblique", "lexicon", "homophones")
NULL = ("positions", "model")


def rng(tag):
    return random.Random(hmac.digest(SEED, tag.encode(), "sha256"))


def dump(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":"))+"\n", encoding="utf-8")


def latin(s):
    return re.findall("[a-z]+", unicodedata.normalize("NFD", s.casefold())
                      .encode("ascii", "ignore").decode("ascii"))


def oblique(w):
    # Synthetic genitive for eligible regular Latin spellings only.
    if w not in {"thus", "cinnama"}:
        if w.endswith("a"):
            return w + "e"
        if w.endswith(("um", "us")):
            return w[:-2] + "i"
    return None


def corpus():
    out = {}
    for entry in json.loads((HERE / "macer.json").read_text(encoding="utf-8")):
        title, text = latin(entry["label"]), latin(entry["text"])
        if len(title) == 1 and len(text) >= K:
            out[entry["id"]] = (title[0], text[:K])
    assert len(out) == 66 and len({w for w, body in out.values()}) == 66
    return out


DATA = corpus()
refs = list(DATA)
rng("permanent-partition").shuffle(refs)
seen, held = refs[SPLIT:], refs[:SPLIT]
assert set(seen).isdisjoint(held)
training_words = [w for k in seen for w in DATA[k][1]]
lex = list(dict.fromkeys(training_words))
grams = collections.defaultdict(list)
for word in lex:
    prefix = "^^"
    for ch in word + "$":
        grams[prefix].append(ch)
        prefix = prefix[1] + ch


def make_pseudowords(r, count):
    # Sample new types from an empirical character-chain language model.
    blocked = set()
    out = []
    while len(out) < count:
        prefix, word = "^^", ""
        while len(word) <= 16:
            nxt = r.choice(grams[prefix])
            if nxt == "$":
                break
            word += nxt
            prefix = prefix[1] + nxt
        if 2 <= len(word) <= 16 and word not in blocked:
            out.append(word)
            blocked.add(word)
    return out


def imitate(r):
    # A lexicon with empirical token frequencies but no source sequence.
    codes = make_pseudowords(r, len(lex))
    r.shuffle(codes)
    freq = list(collections.Counter(training_words).values())
    pool = [code for code, f in zip(codes, freq) for _ in range(f)]
    labels = r.sample([w for w, f in zip(codes, freq) if f == 1 and 4 <= len(w) <= 12], N)
    articles = []
    for _ in range(N):
        body = []
        for j in range(K):
            if j and r.random() < 0.045:
                body.append(r.choice(body[-24:]))
            else:
                body.append(r.choice(pool))
        articles.append(body)
    return labels, articles


def mono(r):
    return dict(zip(ABC, r.sample(ABC, len(ABC))))


def render(labels, bodies, family, r):
    # Operations are independent of any answer permutation.
    if family == "lexicon":
        words = sorted(set(labels).union(*(set(row) for row in bodies)))
        codes = make_pseudowords(r, len(words))
        r.shuffle(codes)
        cipher = dict(zip(words, codes))
        labels = [cipher[w] for w in labels]
        bodies = [[cipher[w] for w in row] for row in bodies]
    if family == "homophones":
        # 18 one-symbol codewords, the other eight symbols start two-symbol
        # codewords. Two distinct prefix-free representations per input letter.
        alpha = r.sample(ABC, len(ABC))
        digits = [x+y for x in alpha[18:] for y in ABC]
        freq = collections.Counter("".join(training_words))
        order = sorted(ABC, key=lambda x: -freq[x])
        codes = alpha[:18] + r.sample(digits, 2*len(ABC)-18)
        table = {ch: [codes[i], codes[i+len(ABC)]] for i, ch in enumerate(order)}
        def enc(word):
            return "".join(r.choice(table[c]) for c in word)
        return [enc(w) for w in labels], [[enc(w) for w in row] for row in bodies]
    body_table = label_table = mono(r)
    if family == "separate":
        while any(label_table[c] == body_table[c] for c in ABC):
            label_table = mono(r)
    return ([w.translate(str.maketrans(label_table)) for w in labels],
            [[w.translate(str.maketrans(body_table)) for w in row] for row in bodies])


def position_plan(design):
    # Balance the 5x5 position table globally. Hide block membership, shuffle
    # both the row names and the symbols of each cyclic Latin square.
    r = rng("balanced-order")
    result = {}
    for groups in (POS, NULL):
        ids = [i for i, family in enumerate(design, 1) if family in groups]
        r.shuffle(ids)
        assert len(ids) % TEST == 0
        while ids:
            rows = r.sample(range(TEST), TEST)
            symbols = r.sample(range(TEST), TEST)
            for offset in range(TEST):
                result[ids.pop()] = [symbols[(j + offset) % TEST] for j in rows]
    return result


def trial(i, family, perm):
    draw, noise, cipher = [rng(f"{i}/{name}") for name in ("draw", "noise", "cipher")]
    picked = []
    if family == "model":
        labels, bodies = imitate(noise)
    else:
        for group, n in [(seen, TRAIN), (held, TEST)]:
            candidates = [k for k in group if family != "oblique" or oblique(DATA[k][0])]
            picked.extend(draw.sample(candidates, n))
        labels = [DATA[k][0] for k in picked]
        bodies = [DATA[k][1] for k in picked]
        if family == "oblique":
            labels = [oblique(w) for w in labels]
        if family == "positions":
            # Make all rows independently from a position-specific empirical
            # distribution. No hidden shuffle can restore source pairings.
            bodies = [[DATA[noise.choice(seen)][1][j] for j in range(K)] for _ in range(N)]
    labels, bodies = render(labels, bodies, family, cipher)
    final = bodies[:TRAIN] + [bodies[TRAIN+j] for j in perm]
    answer = [perm.index(j) for j in range(TEST)] if family in POS else None
    if answer is not None:
        assert all(final[TRAIN+answer[j]] == bodies[TRAIN+j] for j in range(TEST))
        assert set(picked[:TRAIN]) <= set(seen) and set(picked[TRAIN:]) <= set(held)
    assert len(labels) == len(set(labels)) == len({tuple(row) for row in final}) == N
    assert all(len(row) == K for row in final)
    assert all(re.fullmatch("[a-z]+", w) for row in [labels, *final] for w in row)
    entry = dict(id=i, labels=labels, articles=final)
    key = dict(id=i, family=family, answer=answer)
    log = dict(id=i, label_source=picked, body_source=None)
    if family in POS:
        log["body_source"] = picked[:TRAIN] + [picked[TRAIN+j] for j in perm]
    return entry, key, log


def main():
    design = list(POS)*8 + list(NULL)*10
    rng("family-permutation").shuffle(design)
    plans = position_plan(design)
    entries, keys, logs = [], [], []
    times = collections.Counter()
    for i, family in enumerate(design, 1):
        start = time.perf_counter()
        entry, key, log = trial(i, family, plans[i])
        times[family] += time.perf_counter() - start
        entries.append(entry)
        keys.append(key)
        logs.append(log)
    assert len(entries) == 60
    dump(HERE / "key.json", keys)
    dump(HERE / "audit.json", dict(training=seen, testing=held, trials=logs))
    dump(HERE / "trials.tmp", entries)
    (HERE / "trials.tmp").replace(HERE.parent / "trials.json")
    costs = dict(python=sys.version.split()[0], trials=len(entries), title_tokens=N*len(entries),
                 body_tokens=N*K*len(entries), trial_counts=collections.Counter(design),
                 wall_seconds_by_family=times, wall_seconds=time.perf_counter()-START,
                 cpu_seconds=time.process_time()-CPU,
                 maxrss_KiB_linux=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                 paid_api_calls_in_generator=0)
    # Keep the initial timing record immutable when verifying reproducibility.
    if not (HERE / "costs.json").exists():
        dump(HERE / "costs.json", costs)


if __name__ == "__main__":
    main()
