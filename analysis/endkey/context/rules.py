"""Exact conditional tails for exploratory neighbour rules."""
from predict import rows, D, BINS
from collections import Counter,defaultdict
import csv
from math import comb
import numpy as np

def pool(strict,s,keep_e):
    entries=[]
    for src,f,addr,j,p,y,l,r in rows:
        if s!=src or y>=4:continue
        if strict and {l,r}&{'^','$','?','@'}:continue
        ft=set()
        if l not in {'^','$','?','@'}:
            ft.update(('left',l[-n:]) for n in (1,2))
        if r not in {'^','$','?','@'}:
            ft.update(('right',r[:n]) for n in (1,2))
        entries.append(((f,p,BINS[s,addr,j],y//2 if keep_e else 0),y%2,ft))
    return entries

def exact(data,rule):
    totals=defaultdict(Counter)
    yes=total=0
    for g,d,ft in data:
        totals[g]['n']+=1
        totals[g]['d']+=d
        if rule in ft:
            totals[g]['m']+=1
            total+=1
            yes+=d
    dist=np.array([1.])
    for c in totals.values():
        n,d,m=c['n'],c['d'],c['m']
        if not m:continue
        pmf=[comb(d,k)*comb(n-d,m-k)/comb(n,m) for k in range(m+1)]
        dist=np.convolve(dist,pmf)
    assert np.isclose(sum(dist),1.)
    idx=np.arange(len(dist))
    expected=idx@dist
    p=dist[abs(idx-expected)>=abs(yes-expected)-1e-10].sum()
    return total,yes,round(expected,3),float(f'{p:.6g}')

with (D/'rules.tsv').open('w') as f:
    tab=csv.writer(f,delimiter='\t',lineterminator='\n')
    names='open56 ZL IT'.split()
    tab.writerow(['set','side','ending_or_start']+[s+'_'+a for s in names for a in ('n','d','expected','p')])
    for strict,keep_e in ((False,False),(True,False),(False,True),(True,True)):
        ds=[pool(strict,s,keep_e) for s in names]
        freq=Counter(z for g,d,ft in ds[0] for z in ft)
        records=[[('strict' if strict else 'all')+('_keep_e' if keep_e else ''),*z,*(t for data in ds for t in exact(data,z))] for z,n in sorted(freq.items()) if n>=20]
        for r in sorted(records,key=lambda r:r[6]):
            tab.writerow(r)
