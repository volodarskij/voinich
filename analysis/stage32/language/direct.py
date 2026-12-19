"""Exploratory after opening test. Compare word two of physical lines with word two after gaps."""
from collections import defaultdict
import re
import numpy as np
from test import iv,features,infer,DEV

def compare(rows,mode):
    groups=defaultdict(lambda:[[],[]])
    for r in rows:
        if r.kind!='P0' or r.start:continue
        for j in range(1,len(r.words)-1):
            if r.cuts[j-1:j+1]!=['.','.']:continue
            v,w=r.words[j-1:j+1]
            if not v or not w:continue
            if j>1 and r.cuts[j-2]!='<->':continue
            dist=next((k-j for k in range(j+1,len(r.words)-1) if r.cuts[k]=='<->'),len(r.words)-1-j)
            end='y' if v.endswith('y') else 'nrl' if v[-1] in 'nrl' else '?'
            key={'row':(r.name,), 'page':(r.p,), 'exact':(r.p,dist),
                 'dist':(r.p,min(dist,4)), 'adj':(r.p,min(dist,2),end)}[mode]
            groups[key][int(j>1)].append(features(w)[1])
    totals=np.zeros(2)
    counts=np.zeros(2,dtype=int)
    by_leaf=defaultdict(list)
    for key,(line,cut) in groups.items():
        if not line or not cut:continue
        n=len(cut)
        pair=np.array([np.mean(line),np.mean(cut)])
        counts+=[len(line),n]
        totals+=pair*n
        leaf=re.match('f[0-9]+',key[0]).group()
        by_leaf[leaf].append(np.array([n,n*(pair[0]-pair[1])]))
    if not by_leaf:return
    means=totals/counts[1]
    d=np.array([sum(x) for x in by_leaf.values()])
    print(f'{mode:5} leaves={len(d):2d} n_line={counts[0]:4d} n_cut={counts[1]:3d} L_line={means[0]:+.4f} L_cut={means[1]:+.4f} line-cut {infer(d,0)}')

if __name__=='__main__':
    for book,join in [('ZL',True),('IT',True),('ZL',False)]:
        rows=iv.read(book,join=join)
        for split in ('both','pilot','holdout'):
            print(book,join,split)
            sub=[r for r in rows if split=='both' or (r.q in DEV)==(split=='pilot')]
            for mode in ['page','dist','exact','adj','row']:
                compare(sub,mode)
