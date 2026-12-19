"""Enumerate every compatible set of label-to-word assignments, one word per ID."""
from collections import Counter
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from data31 import links, ms, strong

IDS = [int(item["id"]) for item in links]
FIXED = [IDS[i] for i in strong]
assert len(set(IDS)) == len(IDS) == 17 and FIXED == [54, 212, 213, 225, 240]


def extend(key, source, target):
    """Return a new partial bijection, or None for any inconsistency."""
    if len(source) != len(target):
        return None
    new = key.copy()
    for x, y in zip(source, target):
        if x in new:
            if new[x] != y:
                return None
        elif y in new.values():
            return None
        else:
            new[x] = y
    return new


def enumerate_sets(rows, labels, candidates, key, chosen):
    """Take each possible next row in order, skipping any intervening rows."""
    yield chosen, key
    for pos, i in enumerate(rows):
        for word in candidates[i]:
            extended = extend(key, labels[i], word)
            if extended is not None:
                yield from enumerate_sets(rows[pos + 1:], labels, candidates,
                                          extended, {**chosen, i: word})


def solve(book, join):
    labels, articles, _ = ms(book=book, join=join, two=False)
    labels = dict(zip(IDS, labels))
    same_length = {i: sorted({w for w in article if len(w) == len(labels[i])})
                   for i, article in zip(IDS, articles)}
    candidates = {i: [w for w in same_length[i] if extend({}, labels[i], w) is not None]
                  for i in IDS}
    solutions = list(enumerate_sets(IDS, labels, candidates, {}, {}))

    def summarize(rows):
        valid = [(s, k) for s, k in solutions if s.keys() <= set(rows)]
        counts = Counter(len(s) for s, k in valid)
        best = max(counts)
        return {"maximum": best, "counts_by_size": dict(sorted(counts.items())),
                "maximizers": [{"words": s, "partial_key": k}
                               for s, k in valid if len(s) == best]}

    return {"book": book, "join": join, "labels": labels,
            "strong_same_length": {i: same_length[i] for i in FIXED},
            "candidates": candidates,
            "compatible_pairs": [s for s, k in solutions if len(s) == 2],
            "all": summarize(IDS), "strong": summarize(FIXED)}


if __name__ == "__main__":
    results = [solve(b, j) for b, j in [("ZL", True), ("IT", True), ("ZL", False)]]
    print(json.dumps(results, ensure_ascii=False, indent=2))
