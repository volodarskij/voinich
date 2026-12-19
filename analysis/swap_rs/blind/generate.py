"""Rebuild the blinded packet. Run with python3 -B generate.py."""
import json
from pathlib import Path
import random
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "sha_meaning"))
from reading import west

ALPHABET = 'abcdefghiklmnopqrstuxyz'
SEED = 26061987493


def shift(ch, n):
    return ALPHABET[(ALPHABET.index(ch) + n) % len(ALPHABET)]


def events(lines):
    marks = [0] * sum(map(len, lines))
    start = len(lines[0])
    for prev, cur in zip(lines, lines[1:]):
        pairs = set(zip(prev, prev[1:]))
        for j, (y, x) in enumerate(zip(cur, cur[1:]), start):
            if y != x and (x, y) in pairs:
                if marks[j]:
                    return None
                marks[j:j+2] = [1, -3]
        start += len(cur)
    return marks


def encode(text, active, rng):
    cuts = [0]
    for _ in range(2):
        sizes = [7, 8, 8, 9]
        rng.shuffle(sizes)
        for n in sizes:
            cuts.append(cuts[-1] + n)
    base = list(text)
    forced = {}
    starts = []
    for lo in (0, 4):
        pairs = []
        for h in range(lo + 1, lo + 4):
            for i in range(cuts[h-1], cuts[h]-1):
                x, y = text[i:i+2]
                if x == y:
                    continue
                need = shift(y, 1) + shift(x, -3) if active else y + x
                for j in range(cuts[h], cuts[h+1]-1):
                    if text[j:j+2] == need:
                        pairs.append((i, j))
        if not pairs:
            return
        i, j = rng.choice(pairs)
        base[j:j+2] = [base[i+1], base[i]]
        forced[j], forced[j+1] = i+1, i
        starts.append(j)
    # Homophones are drawn independently for each symbol except for the planned pairs.
    codes = rng.sample(range(100, 1000), 3 * len(ALPHABET))
    for _ in range(12):
        ids = {c: codes[i*3:i*3+rng.choice([1, 2, 2, 3])] for i, c in enumerate(ALPHABET)}
        tokens = [f'w{rng.choice(ids[c])}' for c in base]
        for j, i in forced.items():
            tokens[j] = tokens[i]
        lines = [tokens[i:j] for i, j in zip(cuts, cuts[1:])]
        marks = events(lines)
        if marks is None or [i for i, m in enumerate(marks) if m == 1] != starts:
            continue
        if max(len(set(tokens[:32])), len(set(tokens[32:]))) > 24:
            continue
        if sum(t in tokens[:32] for t in tokens[32:]) < 8:
            continue
        mapping = dict(sorted(dict(zip(tokens, base)).items()))
        assert ''.join(shift(mapping[t], m if active else 0) for t, m in zip(tokens, marks)) == text
        return lines, mapping, starts


def verify(lines, corpus, correct):
    """Check all allowed offsets in both modes, irrespective of how a packet was made."""
    text = np.frombuffer(('#'.join(corpus.values())).encode('ascii'), dtype='u1')
    index = np.full(256, -1, dtype=np.int16)
    index[list(ALPHABET.encode('ascii'))] = np.arange(len(ALPHABET))
    arr = index[text]
    valid = np.cumsum(np.r_[0, arr < 0])
    windows = valid[64:] == valid[:-64]
    tokens = sum(lines, [])
    marks = events(lines)
    first = {}
    constraints = [(first.setdefault(t, i), i) for i, t in enumerate(tokens)]
    for mode in (False, True):
        matches = windows.copy()
        for a, b in constraints:
            if a != b:
                delta = (marks[b] - marks[a]) * mode
                x, y = arr[a:a+len(windows)], arr[b:b+len(windows)]
                if not delta:
                    matches &= x == y
                else:
                    matches &= (y - x - delta) % len(ALPHABET) == 0
            if not matches.any():
                break
        found = np.flatnonzero(matches).tolist()
        assert found == ([correct[1]] if correct and mode == correct[0] else [])


def main():
    rng = random.Random(SEED)
    corpus = {k: ''.join(v) for k, v in sorted(west().items()) if k.startswith('pliny_')}
    absolute = {}
    pos = 0
    for book, text in corpus.items():
        absolute[book] = pos
        pos += len(text) + 1

    def segment(n):
        while True:
            book = rng.choice(list(corpus))
            start = rng.randrange(len(corpus[book]) - n + 1)
            text = corpus[book][start:start+n]
            if set(text) <= set(ALPHABET):
                return text, {'book': book, 'offset0': start, 'length': n}

    samples, answers = {}, {}
    trials = [(kind, active) for active in (True, False) for kind in ['source']*4 + ['splice', 'shuffle']]
    rng.shuffle(trials)
    for num, (kind, active) in enumerate(trials, 1):
        for _ in range(20000):
            if kind == 'splice':
                left, a = segment(32)
                right, b = segment(32)
                if a['book'] == b['book']:
                    continue
                text, pieces = left + right, [a, b]
            else:
                text, a = segment(64)
                pieces = [a]
                if kind == 'shuffle':
                    text = ''.join(rng.sample(text, 64))
            result = encode(text, active, rng)
            if result:
                break
        else:
            raise RuntimeError('Sampling exhausted')
        lines, mapping, starts = result
        target = (active, absolute[a['book']] + a['offset0']) if kind == 'source' else None
        verify(lines, corpus, target)
        key = f'B{num:02d}'
        samples[key] = lines
        answers[key] = dict(kind=kind, shifted=active, source=a if target else None, pieces=pieces,
                            text=text, mapping=mapping, reversal_starts0=starts)
    for name, obj in [('answers', answers), ('samples', samples)]:
        (HERE / (name + '.json')).write_text(json.dumps(obj, indent=2) + '\n')
    print(f'Validated {len(samples)} records')


if __name__ == '__main__':
    main()
