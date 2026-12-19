"""Recount observed statistics with plain sets and sums, then check every example."""
import csv
from collections import Counter, defaultdict
from itertools import combinations
from test_slots import HERE, read_paras


def table(name):
    with (HERE/(name+'.tsv')).open() as f:
        return list(csv.DictReader(f, delimiter='\t'))


def recount(groups):
    by_folio = defaultdict(lambda: {k: set() for k in [2,3]})
    incl = defaultdict(lambda: {k: Counter() for k in ['early_1', 'early_2', 'across']})
    for (f, _, _), para in groups.items():
        lines = [line['words'] for line in para]
        for words in lines:
            mid = words[1:-1]
            for k in [2,3]:
                for chain in zip(*(mid[i:] for i in range(k))):
                    if '' not in chain and len(set(chain)) == k:
                        by_folio[f][k].add(chain)
        pairs = [(i,j) for i,j in combinations(range(len(lines)),2)
                 if len(lines[i]) == len(lines[j]) >= 5 and '' not in lines[i]+lines[j]]
        if not pairs:
            continue
        i,j = max(pairs, key=lambda pair: pair[1]-pair[0])
        x,y = lines[i][1:-1], lines[j][1:-1]
        for mid, sign in ((x, 1), (y, -1)):
            for word in set(mid):
                incl[f]['early_1'][word] += sign
            for a,b in set(zip(mid,mid[1:])):
                if a != b:
                    incl[f]['early_2'][a,b] += sign
        for a in set(x)-set(y):
            for b in set(y)-set(x):
                incl[f]['across'][min(a,b), max(a,b)] += 1 if a < b else -1
    totals = Counter()
    for f,g in combinations(by_folio, 2):
        for k in [2,3]:
            a,b = by_folio[f][k], by_folio[g][k]
            totals[f'adj_{k}'] += len(a & b)
            totals[f'order_{k}'] += len(a & b)-len(a & {x[::-1] for x in b})
        for name in ['early_1','early_2','across']:
            a,b = incl[f][name],incl[g][name]
            for word in a.keys() & b.keys():
                v = a[word]*b[word]
                totals[name] += (v>0)-(v<0)
    return totals


for ed in ['ZL','IT']:
    groups, _, _ = read_paras(ed)
    stats = recount(groups)
    assert stats == {r['test']:int(r['observed']) for r in table('tests') if r['ed']==ed}
    loc = {line['id']:(line['words'],n) for (_,_,n),para in groups.items() for line in para}
    for r in table('examples'):
        for address in r[ed.lower()].split():
            line, q = address.split('@')
            para, slot = map(int, q.split('/'))
            words, n = loc[line]
            k = int(r['k'])
            assert para == n and slot > 1 and slot+k-1 < len(words)
            assert words[slot-1:slot+k-1] == r['words'].split()
    for r in table('words'):
        if r['ed']==ed:
            for address in (r['early']+' '+r['late']).split():
                line,slot = address.split('/')
                assert loc[line][0][int(slot)-1] == r['word']
    print(ed, dict(stats), 'OK')
