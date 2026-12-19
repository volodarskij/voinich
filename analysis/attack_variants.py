# -*- coding: utf-8 -*-
"""Свежие варианты атаки: #6 консенсус-дешумовка, #1 A/B инвариантность ядра."""
import json,collections,math,random,sys
sys.path.insert(0,'.')
from paradigm import seg
random.seed(1)
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
d=json.load(open('corpus.json',encoding='utf-8'))
lines=[[w for w in ln['words'] if '?' not in w and '*' not in w and all(c in 'oeaydiklrtnqshcpfmg' for c in w)] for ln in d['lines']]
lines=[l for l in lines if l]
allw=[w for l in lines for w in l]; freq=collections.Counter(allw)

def ed1(a,b):
    if a==b: return True
    if abs(len(a)-len(b))>1: return False
    if len(a)==len(b): return sum(x!=y for x,y in zip(a,b))==1
    s,l=(a,b) if len(a)<len(b) else (b,a); i=j=k=0
    while i<len(s) and j<len(l):
        if s[i]==l[j]: i+=1;j+=1
        else: k+=1;j+=1
        if k>1: return False
    return True

# #6 дешумовка: слово -> самый частый ED1-сосед среди топ-частых
top=[w for w,_ in freq.most_common(400)]
canon={}
for w in set(allw):
    best=w;bf=freq[w]
    for t in top:
        if freq[t]>bf and ed1(w,t): best=t;bf=freq[t]
    canon[w]=best
den=[[canon[w] for w in l] for l in lines]
def dMI(seq):
    def H2(s):
        bi=collections.Counter(zip(s,s[1:]));uni=collections.Counter(s[:-1]);m=sum(bi.values())
        return -sum((c/m)*math.log2(c/uni[a]) for (a,b),c in bi.items()) if m else 0
    fl=[w for l in seq for w in l];base=H2(fl);sh=fl[:];random.shuffle(sh);return H2(sh)-base
o=[w for l in lines for w in l];dn=[w for l in den for w in l]
print("#6 ДЕШУМОВКА (ED1-варианты -> канон):")
print(f"   типов: {len(set(o))} -> {len(set(dn))} | сколько слов изменено: {sum(1 for a,b in zip(o,dn) if a!=b)/len(o)*100:.0f}%")
print(f"   ΔMI порядка слов: {dMI(lines):.3f} -> {dMI(den):.3f}  (язык 0.2-0.44)")
print("   -> если ΔMI резко вырос, под 'шумом' самоцитирования прячется более языкоподобный текст.")

# #1 A/B инвариантность ядра
A=[];B=[]
for ln in d['lines']:
    for w in ln['words']:
        if '?' in w or '*' in w: continue
        p,st,sf=seg(w)
        if not st: continue
        (A if ln['lang']=='A' else B).append(st)
def jac(x,y): return len(x&y)/len(x|y) if x|y else 0
sa=set(x for x,c in collections.Counter(A).items() if c>=3); sb=set(x for x,c in collections.Counter(B).items() if c>=3)
allst=A+B; random.shuffle(allst)
X=set(x for x,c in collections.Counter(allst[:len(A)]).items() if c>=3); Y=set(x for x,c in collections.Counter(allst[len(A):]).items() if c>=3)
print("\n#1 A/B ЯДРО-инвариантность:")
print(f"   Jaccard(ядра A, ядра B) = {jac(sa,sb):.3f} vs нуль(случ.деление) = {jac(X,Y):.3f}")
print(f"   ядер только-A={len(sa-sb)}, только-B={len(sb-sa)}, общих={len(sa&sb)}")
print("   -> если ядра общие как при случайном делении, содержание A и B из одного набора кодов")
print("      (различие A/B чисто грамматическое = колёса) -> A/B можно выравнивать как один язык.")
