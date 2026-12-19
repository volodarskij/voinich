#!/usr/bin/env python3
"""Check row alignment, no cross-group prior, held-out frequencies and aggregate scores."""
from experiment import collect,save,K,SEED,np,defaultdict,D,MODELS,csv,iv
from collections import Counter
import math

def rows(name):
    with open(D/(name+'.tsv')) as fp:
        return list(csv.DictReader(fp,delimiter='\t'))

a=collect('ZL',False)
r=rows('heldout')
raw={line.name:line.words for line in iv.read('ZL') if line.kind=='P0'}
assert len(a)==len(r)==len({(x.line,x.index) for x in a})
for i,x in enumerate(a):
    assert raw[x.line][x.index]==x.stem+'a'+'i'*x.k+'n'
    assert int(r[i]['token1'])==x.index+1 and r[i]['line']==x.line
    if x.prev>=0:
        assert x.prev==i-1 and x.index>a[i-1].index and a[i-1].line==x.line
        assert x.q==a[i-1].q and x.side==a[i-1].side
for q in sorted(set(x.q for x in a)):
    training=[x for x in a if x.q!=q]
    freq=Counter(x.k for x in training)
    known={x.stem for x in training}
    for rr in r:
        if rr['quire']!=q: continue
        assert int(rr['new'])==int(rr['stem'] not in known)
        for k in range(K):
            assert abs(float(rr[f'frequency_{k}'])-(freq[k]+.5)/(len(training)+K*.5))<1e-8
for z in rows('scores'):
    if z['sample']!='all' or z['variant']!='ZL': continue
    P=np.array([[float(rr[f"{z['model']}_{k}"]) for k in range(K)] for rr in r])
    y=np.array([x.k for x in a])
    assert abs(-np.log2(P[np.arange(len(y)),y]).mean()-float(z['bits']))<1e-6
    assert abs((y!=P.argmax(1)).mean()-float(z['error']))<1e-6
assert len(rows('pairs'))==sum(x.prev>=0 and x.stem!=a[x.prev].stem for x in a)
assert sum(int(z['N']) for z in rows('sides'))==int(rows('side_null')[0]['pairs'])
assert all(float(z['max_gradient'])<=.00002 for z in rows('audit'))
print('All checks passed')
