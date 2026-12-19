# -*- coding: utf-8 -*-
"""ДОЖИМ #6: крак номенклатора на ДЕШУМОВЛЕННОМ тексте (ED1-варианты схлопнуты в канон).
Если самоцитирование — шум поверх языка, то на дешумовке held-out крак должен ожить."""
import json,collections,math,random,sys,os,re,unicodedata
sys.path.insert(0,'.')
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
random.seed(2025)
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
SCR=r"C:\Users\vover\AppData\Local\Temp\claude\C--Users-vover-OneDrive-----------antigravity-voinich\07ae6b70-4379-4e66-aacc-569de3081bd5\scratchpad"

d=json.load(open(os.path.join(BASE,'analysis','corpus.json'),encoding='utf-8'))
words=[w for ln in d['lines'] for w in ln['words'] if '?' not in w and '*' not in w and all(c in 'oeaydiklrtnqshcpfmg' for c in w)]
freq=collections.Counter(words)
def ed1(a,b):
    if abs(len(a)-len(b))>1: return False
    if len(a)==len(b): return sum(x!=y for x,y in zip(a,b))==1
    s,l=(a,b) if len(a)<len(b) else (b,a);i=j=k=0
    while i<len(s) and j<len(l):
        if s[i]==l[j]:i+=1;j+=1
        else:k+=1;j+=1
        if k>1:return False
    return True
top=[w for w,_ in freq.most_common(400)]; canon={}
for w in set(words):
    best=w;bf=freq[w]
    for t in top:
        if freq[t]>bf and ed1(w,t): best=t;bf=freq[t]
    canon[w]=best
den=[canon[w] for w in words]   # дешумовленный поток

def lang(name):
    if name=='occitan': return open(os.path.join(SCR,'occitan_clean.txt'),encoding='utf-8').read().split()
    raw=open(os.path.join(BASE,'data','ref',name+'.txt'),encoding='utf-8',errors='ignore').read()
    t=unicodedata.normalize('NFKD',raw.lower());t=''.join(c for c in t if not unicodedata.combining(c))
    return [w for w in re.findall(r'[a-z]+',t) if w]
def lm(lw):
    uni=collections.Counter(lw);bi=collections.Counter(zip(lw,lw[1:]));V=len(uni)
    return (lambda a,b: math.log((bi.get((a,b),0)+1)/(uni.get(a,0)+V))),uni,V

fr=collections.Counter(den); tgt=[w for w,n in fr.most_common(120) if n>=20]
split=int(len(den)*0.7)
print(f"Дешумовлено. Мишень-кодов: {len(tgt)}. Крак с held-out:\n")
print(f"{'язык':10s} | {'self':>7} | {'случайн':>8} | {'train':>7} | {'HELD-OUT':>8}")
print("-"*52)
for name in ['occitan','latin','italian']:
    lw=lang(name); lp,uni,V=lm(lw)
    self_sc=sum(lp(a,b) for a,b in zip(lw[2000:5000],lw[2001:5001]))/3000
    topw=[w for w,_ in collections.Counter(lw).most_common(len(tgt))]
    mp={c:topw[i] for i,c in enumerate(tgt)}; S=set(tgt)
    def score(a,b):
        dec=[mp[c] for c in den[a:b] if c in S];s=0;n=0
        for x,y in zip(dec,dec[1:]):
            if x and y:s+=lp(x,y);n+=1
        return s/n if n else -99
    rnd=score(0,split);cur=rnd;pool=list(mp)
    rng=random.Random(1)
    for it in range(4000):
        a,b=rng.sample(pool,2);mp[a],mp[b]=mp[b],mp[a]
        ns=score(0,split)
        if ns>cur:cur=ns
        else:mp[a],mp[b]=mp[b],mp[a]
    held=score(split,len(den))
    print(f"{name:10s} | {self_sc:7.2f} | {rnd:8.2f} | {cur:7.2f} | {held:8.2f}")
print("\nЧТЕНИЕ: held-out близко к self языка = дешумовка вскрыла язык. held-out ≈ случайн = нет.")
