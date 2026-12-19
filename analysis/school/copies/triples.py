"""Каков избыток троек после учёта всех примыкающих пар?"""
from collections import defaultdict
from itertools import combinations
from random import Random
from statistics import mean
from copies import read, exact, SEED, N, leaf_counts

for version in ('ZL','IT'):
    rng = Random(SEED)
    rows = list(read(version))
    freq = leaf_counts(rows)
    contexts = defaultdict(list)
    for r in rows:
        for a,b,c in exact(r.words,3):
            contexts[r.leaf, r.hand, b].append((a,c))
    blocks = []
    for (leaf,hand,mid),values in contexts.items():
        left, right = zip(*values)
        blocks.append((leaf,hand,mid,left,list(right)))

    def count(shuffle):
        pairs, rare = set(), set()
        index = defaultdict(set)
        for leaf,hand,mid,left,right in blocks:
            if shuffle:
                rng.shuffle(right)
            for a,c in zip(left,right):
                index[a,mid,c].add((leaf,hand))
        for key, locations in index.items():
            if len(locations)<2:
                continue
            for (f,h),(g,k) in combinations(locations,2):
                if f!=g and h!=k:
                    pair = tuple(sorted((f,g)))
                    pairs.add(pair)
                    if min(freq[w] for w in key)<=10:
                        rare.add(pair)
        return len(rare), len(pairs)

    obs = count(False)
    null = [count(True) for _ in range(N)]
    for x, values in zip(obs, zip(*null)):
        print(version, 'наблюдение',x,'фон при сохранении соседних пар',mean(values),
              sorted(values)[4],sorted(values)[194], 'p+', (1+sum(v>=x for v in values))/(N+1))
