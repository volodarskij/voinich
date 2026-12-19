# -*- coding: utf-8 -*-
"""Гибкое NW-выравнивание Q1-Q3 (признаки) с травником 1-30, допускает сдвиги/пропуски.
Нуль = перестановка травника (2000). Робастнее жёсткого 1:1."""
import os, sys, json, collections, re, random, statistics
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
random.seed(2026)
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
feat=json.load(open(os.path.join(BASE,"analysis","herbal_features.json"),encoding='utf-8'))
alch=json.load(open(os.path.join(BASE,"analysis","alch_features.json"),encoding='utf-8'))
FIELDS=["flower_color","leaf_shape","root_type"]
def pages():
    o=[]
    for n in range(1,25):
        if n==12: continue
        for s in ('r','v'):
            fo=f"f{n}{s}"
            if fo in feat: o.append(fo)
    return o
def ms(a,b):
    s=0
    for f in FIELDS:
        va=a.get(f); vb=b.get(f)
        if va and vb and va not in('none','none_visible',None) and vb not in('none','none_visible',None):
            s+= 1 if va==vb else -0.5
    return s
def nw(A,B,gap=-0.3):
    n,m=len(A),len(B); D=[[0]*(m+1) for _ in range(n+1)]
    for i in range(1,n+1): D[i][0]=i*gap
    for j in range(1,m+1): D[0][j]=j*gap
    for i in range(1,n+1):
        for j in range(1,m+1):
            D[i][j]=max(D[i-1][j-1]+ms(A[i-1],B[j-1]),D[i-1][j]+gap,D[i][j-1]+gap)
    return D[n][m]
def main():
    P=[feat[p] for p in pages()]
    real=nw(P,alch)
    nulls=[]
    for _ in range(2000):
        a=alch[:]; random.shuffle(a); nulls.append(nw(P,a))
    nm=statistics.mean(nulls); nsd=statistics.pstdev(nulls) or 1e-9
    p=sum(1 for v in nulls if v>=real)/len(nulls)
    print(f"NW-выравнивание Q1-Q3 ({len(P)} стр.) с травником ({len(alch)}):")
    print(f"  скор реал={real:.2f} нуль={nm:.2f}±{nsd:.2f} z={(real-nm)/nsd:+.2f} p={p:.3f}")
    print("  ⭐порядок подтверждается" if p<0.02 else "  -> не лучше случайного (порядок/признаки не якорят)")
if __name__=='__main__':
    main()
