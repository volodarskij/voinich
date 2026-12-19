"""Brute-force checks on small examples, including windows on the same page."""
from itertools import combinations
from random import Random
from collections import Counter
import csv
from scan import HERE, indexed_hits, chain, triples, local, blocks
from inject import index, tail_hit


def brute(pts, same, reverse):
    for k in (3,2,1):
        for row in combinations(sorted(pts), k):
            x,y = row[0]
            i,j = row[-1]
            if i-x>69 or j-y>69:
                continue
            if same and i+3>(reverse-j-3 if reverse else y):
                continue
            if all(a+3<=c and b+3<=d for (a,b),(c,d) in zip(row,row[1:])):
                return k
    return 0


rng = Random(371214)
for _ in range(500):
    pts = [(rng.randrange(110),rng.randrange(110)) for _ in range(rng.randrange(18))]
    for r in (0,113):
        for same in (True,False):
            assert len(local(pts,same,r)) == brute(pts,same,r)
    w = tuple(rng.choice('aab') for _ in range(45))
    v = tuple(rng.choice('aab') for _ in range(38))
    if rng.random()<0.5:
        v = tuple(rng.choice('abccdde') for _ in range(27))
    pair = indexed_hits({1:w[12:],2:v[12:]}).get((1,2),[])
    assert tail_hit(index(w),list(triples(v[12:])),Counter(),Counter()) == (len(chain(pair))>=3)

for tag in ('ZL','ZL+','IT'):
    p, pages = blocks(tag)
    docs = {k[0]:w for k,w in p.items()}
    for line in csv.DictReader((HERE/'matches.tsv').read_text().splitlines(),delimiter='\t'):
        if line['text']!=tag:
            continue
        coords = [tuple(map(int,c.split(','))) for c in line['coords'].split()]
        for n,key in enumerate(('a','b')):
            words = (pages if line['test']=='local' else docs)[line[key]]
            got = [' '.join(words[c[n]-1:c[n]+2]) for c in coords]
            assert ' | '.join(got) == line['triples']
print('Passed 500 synthetic tests and checked reported anchor coordinates.')
