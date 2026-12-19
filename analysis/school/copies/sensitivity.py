"""Без границ строк внутри страницы. Разведочный анализ чувствительности."""
from collections import Counter
import csv
from itertools import groupby
from copies import read, exact, leaf_counts, matches, BASE

joint = []
for ver in ('ZL','IT'):
    with (BASE / (ver+'_longest.tsv')).open() as f:
        hits = list(csv.DictReader(f, delimiter='\t'))
    joint.append({(h['locus1'],h['locus2'],h['chain']) for h in hits})
    print(ver, 'тройки', Counter(''.join(sorted((h['hand1'], h['hand2']))) for h in hits))
    rows = list(read(ver))
    freq = leaf_counts(rows)
    pages = []
    for _, group in groupby(rows, lambda r:r.locus.split('.')[0]):
        g = list(group)
        pages.append(g[0]._replace(words=tuple(w for row in g for w in row.words)))
    print(ver, 'без границ строк, пары листов (редкие, все)')
    for kind in ('четыре подряд', 'пять из семи'):
        log = []
        args = [lambda w:exact(w,4)] if kind.startswith('ч') else []
        print(kind, matches(pages, freq, *args, log=log))
        for a,b,_,_,df,seq,*_ in log:
            print(a.split('.')[0], b.split('.')[0], df, seq)
print('тройки, повторённые в обеих при тех же локусах',len(set.intersection(*joint)))

# После первичной проверки. Достаточен ли фон для числа троек?
from copies import shuffle, SEED, N
import random, statistics
rng = random.Random(SEED)
rows = list(read('ZL'))
freq = leaf_counts(rows)
def triples(data):
    return matches(data, freq, lambda w:exact(w,3))
null = [triples([shuffle(r,rng) for r in rows]) for _ in range(N)]
for obs, values in zip(triples(rows), zip(*null)):
    print('Тройки ZL, наблюдение',obs,'фон',statistics.mean(values),
          sorted(values)[4],sorted(values)[194], 'p+', (1+sum(v>=obs for v in values))/(N+1))
