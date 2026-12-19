from check import *
import csv
a,b,p,k,o,d=init()
z={name(w):w for w in a}
groups=[set(z[w] for w in x['words'].split()) for x in csv.DictReader(open('groups.tsv'),delimiter='\t')]
assert all(not x&y for x,y in it.combinations(groups[1:5],2))
left=[ws for ws in it.product(*(sorted(g) for g in groups[1:5]))
      if all(set(ws)&g for g in groups)]
print(len(left),flush=True)
fail=0
for omit in left:
    result,n=solve([w for w in a if w not in omit],200000)
    assert result is None
    fail+=1
print('Full coverage impossible after dropping four types',fail)
mins=[min(a[w] for w in g) for g in groups[1:5]]
print('Necessary costs',mins,'additional type',min(a.values()))
print('Five or more exclusions cost at least',sum(mins)+min(a.values()))
