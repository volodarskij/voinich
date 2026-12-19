"""Controlled injection on real ordinary words. No fitting and no source edits."""
from collections import defaultdict
import re
import numpy as np
from scribe import prepare, TEST, by_key, summarize, row, read
from merged import canonical

def check(book):
    names = [r.name for r in read(book) if r.kind == "P0"]
    assert len(set(names)) == len(names)
    rng = np.random.default_rng(20261212)
    rows = defaultdict(list)
    for r, i, w, gap in prepare(book, True, TEST):
        if "<->" not in r.cuts and i < len(r.words) - 1:
            rows[r.name].append((r, i, w))
    before = []
    after = []
    for line in rows.values():
        if len(line) < 2:
            continue
        picked = rng.integers(len(line))
        for j, (r, i, w) in enumerate(line):
            x = j == picked
            edited = w
            if x:
                if re.match("[kt]", w):
                    edited = "y" + w
                elif re.match("qo[kt]", w):
                    edited = w[1:]
            before.append((r, i, w, x))
            after.append((r, i, edited, x))
            assert canonical(w) == canonical(edited)
    print(book, "pseudo-gaps", sum(t[-1] for t in before),
          "changed", sum(a[2] != b[2] for a, b in zip(before, after)))
    for pattern in [r"y[kt]", r"o[kt]", r"(?:qo|[oy]?)[kt]", r"(?:qo|[oy]?)[kt]a"]:
        f = re.compile(pattern).match
        first = by_key(before, row, f)
        second = by_key(after, row, f)
        if pattern.startswith("(?:"):
            assert first == second
        print(pattern, "original", summarize(first)[0])
        print(pattern, "injected", summarize(second)[0])

if __name__ == "__main__":
    check("ZL")
    check("IT")
