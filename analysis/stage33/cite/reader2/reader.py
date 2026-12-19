"""Поиск адресов по двум соседним словам или одному длинному слову."""
from collections import Counter, defaultdict
from pathlib import Path
import re

base = Path(__file__).resolve().parent

def table(name):
    with (base.parent / 'packet' / name).open(encoding='utf-8') as f:
        next(f)
        for row in f:
            yield row.rstrip('\n').split('\t')

freq = Counter()
index = defaultdict(set)
for code, text in table('book.tsv'):
    for fragment in text.split('#'):
        words = re.split(r'[.,]', fragment)
        freq.update(words)
        for i, word in enumerate(words):
            if word:
                index[(word, 0)].add(code)
                if i+1 < len(words) and words[i+1]:
                    index[(word + words[i+1], len(word))].add(code)

swaps = {}
for a, b in ['ao', 'tk', 'ly', 'de', 'pf', 'rs', 'in']:
    swaps[a], swaps[b] = b, a

def resolve(a, b):
    s = a + b
    def locate(x):
        return index.get((x, 0), set()) | index.get((x, len(a)), set())
    matches = locate(s)
    exact = bool(matches)
    if not exact:
        for i, char in enumerate(s):
            if char in swaps:
                matches.update(locate(s[:i] + swaps[char] + s[i+1:]))
    if len(matches) != 1:
        return '-', 'ambiguous' if matches else 'missing'
    if freq[a] * freq[b] > (18000 if exact else 1800):
        return '-', 'frequent'
    return next(iter(matches)), 'exact' if exact else 'changed'

queries = list(table('query.tsv'))
out = ['id\tcode']
stats = Counter()
for q, a, b in queries:
    addr, kind = resolve(a, b)
    out.append(q + '\t' + addr)
    stats[kind] += 1
(base / 'answers.tsv').write_text('\n'.join(out) + '\n', encoding='utf-8')
print(stats)
controls = Counter()
for q, a, b in queries:
    for r, c, d in queries:
        if q != r and b != d and 8 <= len(a+d) <= 11:
            controls[resolve(a,d)[1]] += 1
print(controls)
