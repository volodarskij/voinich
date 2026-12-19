"""Иллюстративная проверка на независимых группах с теми же длинами."""
from solve import queries, freq, decide
from collections import defaultdict, Counter
import random

rng = random.Random(331)
by_size = defaultdict(list)
for word, n in freq.items():
    by_size[len(word)].extend([word]*n)
totals = Counter()
for _ in range(500):
    for _, a, b in queries:
        x = rng.choice(by_size[len(a)])
        y = rng.choice(by_size[len(b)])
        code, reason = decide(x, y)
        if code != '-':
            totals[reason] += 1
print(sum(totals.values())/500, totals)
