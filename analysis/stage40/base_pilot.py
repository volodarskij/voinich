"""Common corpus functions. All indices into words are 0-based except in printed addresses."""
from pathlib import Path
import sys, re, math, itertools, collections
from collections import Counter, defaultdict
from dataclasses import dataclass
import numpy as np
B = Path(__file__).resolve().parent
A = B.parent
ROOT = A.parent
sys.path.insert(0,str(A/'stage35'))
from iv import read
def rows(book='ZL',join=False):
    return [r for r in read(book,join) if r.kind in ('P0','P1')]
def edges(rr,strict=False):
    for r in rr:
        for i,cut in enumerate(r.cuts):
            x,y=r.words[i:i+2]
            if cut!='.' or not x or not y:continue
            if strict and (i and r.cuts[i-1]!='.' or i+1<len(r.cuts) and r.cuts[i+1]!='.'):continue
            yield r,i,x,y
def addr(r,i):return f'{r.name}.{i+1}'
def matrix(pairs, n=15, m=15):
    pairs=list(pairs)
    l=Counter(x for x,y in pairs)
    r=Counter(y for x,y in pairs)
    c=Counter(pairs)
    print('left',len(l),'right',len(r),'n',len(pairs))
    print('%10s'%(''),*(f'{y:>5}' for y,k in r.most_common(m)))
    for x,k in l.most_common(n):print(f'{x:>7} {k:4}',*(f'{c[x,y]:5}' for y,k in r.most_common(m)))
def glyphs(x):
    return re.findall('c[ktpf]h|[cs]h|.',x)
def onset(x):
    return re.match('qo|ch|sh|c[ktpf]h|.',x)[0]
if __name__=='__main__':
    rr=[r for r in rows() if r.q!='T']
    for b in ['M','A','B']:
        E=[(x,y) for r,i,x,y in edges(rr,True) if (r.q==b or (r.lang==b and r.q!='M'))] if b!='A' else [(x,y) for r,i,x,y in edges(rr,True) if r.lang=='A']
        print(b)
        matrix([(x[-1],onset(y)) for x,y in E],10)
        matrix([(x[-2:],y[:2]) for x,y in E],14,14)
