"""Cross-check exact histograms by exhaustive enumeration of small components."""
import csv
from collections import Counter, defaultdict
from itertools import combinations
from joint import blocks, sample, iv, distribution, FAMILIES
from test_motor import D

def check(obs,group,pairs):
    def margins(subset):
        return Counter(obs[i][1] for i in subset),Counter(obs[i][4] for i in subset)
    ones = [i for i in group if obs[i][5]]
    fixed = margins(ones)
    h = Counter()
    flipped = set()
    for subset in combinations(group,len(ones)):
        if margins(subset) != fixed:
            continue
        flipped.update(set(subset)^set(ones))
        y = [t[5] for t in obs]
        for i in group:
            y[i] = int(i in subset)
        h[sum(y[i]==y[j] for line in {obs[z][1] for z in group} for i,j in pairs[line])] += 1
    assert flipped == set(group)
    assert distribution(obs,group,pairs) == [h[i] for i in range(max(h)+1)]

with (D/'joint.tsv').open() as f:
    summary = {(r['book'],r['family']):r for r in csv.DictReader(f,delimiter='\t')}
count=0
for book in ('ZL','IT'):
    rows = [r for r in iv.read(book) if r.kind.startswith('P')]
    for family in FAMILIES:
        obs,lines,_ = sample(rows,family)
        groups = blocks(obs)
        mobile = set().union(*groups)
        pairs = defaultdict(list)
        for i in range(len(obs)-1):
            a,b = obs[i:i+2]
            if a[1] == b[1] and a[2]+1 == b[2] and a[4]!=b[4] and (i in mobile or i+1 in mobile):
                pairs[a[1]].append((i,i+1))
        # Include ambiguous separators in this independent stress test.
        for group in groups:
            if len(group) <= 14:
                check(obs,group,pairs)
                count += 1
        record = summary[book,family]
        assert len(mobile) == int(record['movable'])
        with (D/'pairs.tsv').open() as f:
            lookup = {(obs[i][1],str(obs[i][2])) for i in mobile}
            scores = [int(r['match']) for r in csv.DictReader(f, delimiter='\t')
                      if (r['book'],r['family'],r['lag']) == (book,family,'1')
                      and any((r['line'],r[key]) in lookup for key in ('pos1','pos2'))]
        assert (len(scores),sum(scores)) == (int(record['pairs']),int(record['matched']))
print('Brute-force component checks:',count)
