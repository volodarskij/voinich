# -*- coding: utf-8 -*-
"""Робастность выравнивания Войнич↔Pseudo-Apuleius: (1) без шумного цвета (только лист+корень),
(2) локальное Smith-Waterman (частичное совпадение блока), (3) реверс эталона, (4) все 4 признака.
Нуль во всех — 1000 перестановок эталона."""
import os, sys, json, random, statistics
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
random.seed(2026)
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
feat=json.load(open(os.path.join(BASE,"analysis","herbal_features.json"),encoding='utf-8'))
ref=json.load(open(os.path.join(BASE,"analysis","ref_herbal.json"),encoding='utf-8'))
seqA=[feat[f] for f in feat]

def ms(a,b,fields):
    s=0
    for f in fields:
        va=a.get(f); vb=b.get(f)
        if va and vb and va not in('none','none_visible') and vb not in('none','none_visible'):
            s+= 1 if va==vb else -0.3
    return s
def nw(A,B,fields,gap=-0.5):
    n,m=len(A),len(B); D=[[0]*(m+1) for _ in range(n+1)]
    for i in range(1,n+1): D[i][0]=i*gap
    for j in range(1,m+1): D[0][j]=j*gap
    for i in range(1,n+1):
        Ai=A[i-1]
        for j in range(1,m+1):
            D[i][j]=max(D[i-1][j-1]+ms(Ai,B[j-1],fields),D[i-1][j]+gap,D[i][j-1]+gap)
    return D[n][m]
def sw(A,B,fields,gap=-0.5):
    n,m=len(A),len(B); best=0; D=[[0]*(m+1) for _ in range(n+1)]
    for i in range(1,n+1):
        Ai=A[i-1]
        for j in range(1,m+1):
            v=max(0,D[i-1][j-1]+ms(Ai,B[j-1],fields),D[i-1][j]+gap,D[i][j-1]+gap)
            D[i][j]=v; best=max(best,v)
    return best

def test(name, fn, fields, B):
    real=fn(seqA,B,fields)
    nulls=[]
    for _ in range(1000):
        rb=B[:]; random.shuffle(rb); nulls.append(fn(seqA,rb,fields))
    nm=statistics.mean(nulls); nsd=statistics.pstdev(nulls) or 1e-9
    p=sum(1 for v in nulls if v>=real)/len(nulls)
    print(f"  {name:38s} реал={real:6.1f} нуль={nm:5.1f}±{nsd:4.1f} z={(real-nm)/nsd:+5.2f} p={p:.3f}")

def main():
    print("Выравнивание Войнич↔Pseudo-Apuleius, разные признаки/методы (нуль=1000 перест.):")
    test("NW, все 4 признака", nw, ["flower_color","flower_shape","leaf_shape","root_type"], ref)
    test("NW, только лист+корень (без цвета)", nw, ["leaf_shape","root_type"], ref)
    test("NW, только корень", nw, ["root_type"], ref)
    test("SW локальное, лист+корень", sw, ["leaf_shape","root_type"], ref)
    test("NW реверс эталона, лист+корень", nw, ["leaf_shape","root_type"], ref[::-1])
    print("\nЕсли ВСЕ p>0.05 — порядок Войнича не следует Pseudo-Apuleius ни в каком варианте.")

if __name__=='__main__':
    main()
