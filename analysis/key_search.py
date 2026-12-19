# -*- coding: utf-8 -*-
"""
ПОИСК КЛЮЧА, вариант 1: абджад-скелет (правильно, с held-out и долей реальных скелетов).
Гипотеза: Войнич роняет гласные; ядро слова = согласный скелет латинского слова.
Ключ: глиф-согласная -> латинская согласная. Оптимизируем ДОЛЮ войничских скелетов,
попавших в множество реальных латинских консонантных скелетов. Обучение на A, тест на B.
Калибровка: случайные ключи (сколько попадёт скелетов случайно).
"""
import re, os, json, collections, random, unicodedata
random.seed(0)
REF=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\data\ref"
CORPUS=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\analysis\corpus.json"
MULTI=['cth','ckh','cph','cfh','ch','sh']
VOWGLYPH=set('oeay')  # 'гласные' по Сухотину
LATVOW=set('aeiou')

def units(w):
    o=[];i=0
    while i<len(w):
        for m in MULTI:
            if w.startswith(m,i): o.append(m);i+=len(m);break
        else: o.append(w[i]);i+=1
    return o

def latin_skeletons():
    raw=open(os.path.join(REF,'latin.txt'),encoding='utf-8',errors='ignore').read()
    t=unicodedata.normalize('NFKD',raw.lower())
    sk=collections.Counter()
    for w in re.findall(r'[a-z]+',t):
        w=w.replace('j','i').replace('v','u').replace('k','c').replace('z','s').replace('y','i').replace('w','u')
        s=''.join(c for c in w if c not in LATVOW)
        if 2<=len(s)<=6: sk[s]+=1
    return set(sk)

def voy_skeletons(tokens):
    """скелет войничского слова = его согласные глифы (units без гласных)."""
    out=[]
    for w in tokens:
        cons=[u for u in units(w) if u not in VOWGLYPH]
        if 2<=len(cons)<=6: out.append(tuple(cons))
    return out

def load_ab():
    d=json.load(open(CORPUS,encoding='utf-8')); A=[];B=[]
    for ln in d['lines']:
        for w in ln['words']:
            if '?' in w or '*' in w: continue
            (A if ln['lang']=='A' else B if ln['lang']=='B' else A).append(w)
    return A,B

LATCONS='bcdfghlmnprst'  # латинские согласные (узкий набор)
def score_map(skels, mapping, latskel):
    ok=0
    for sk in skels:
        s=''.join(mapping.get(u,'') for u in sk)
        if s in latskel: ok+=1
    return ok/len(skels) if skels else 0

def hillclimb(train_sk, latskel, alpha, restarts=6, iters=4000):
    best=-1; bestmap=None
    pool=list(LATCONS)
    for r in range(restarts):
        random.shuffle(pool)
        mp={u:pool[i%len(pool)] for i,u in enumerate(alpha)}
        sc=score_map(train_sk,mp,latskel)
        for _ in range(iters):
            a,b=random.sample(alpha,2); mp[a],mp[b]=mp[b],mp[a]
            n=score_map(train_sk,mp,latskel)
            if n>sc: sc=n
            else: mp[a],mp[b]=mp[b],mp[a]
        if sc>best: best=sc; bestmap=dict(mp)
    return best,bestmap

def main():
    A,B=load_ab()
    latskel=latin_skeletons()
    print(f"Латинских консонантных скелетов (типов): {len(latskel)}")
    Ask=voy_skeletons(A); Bsk=voy_skeletons(B)
    alpha=sorted({u for sk in Ask+Bsk for u in sk})
    print(f"Глифов-согласных: {len(alpha)} -> {alpha}")
    print(f"A-скелетов {len(Ask)}, B-скелетов {len(Bsk)}\n")
    sc,mp=hillclimb(Ask[:4000], latskel, alpha)
    train=score_map(Ask[:4000],mp,latskel)
    held=score_map(Bsk,mp,latskel)
    # калибровка: случайные ключи на held-out
    base=[]
    for _ in range(20):
        rm={u:random.choice(LATCONS) for u in alpha}
        base.append(score_map(Bsk[:3000],rm,latskel))
    import statistics
    bm=statistics.mean(base); bs=statistics.pstdev(base) or 1e-9
    z=(held-bm)/bs
    print(f"Обучение(A) доля попавших скелетов: {train:.1%}")
    print(f"HELD-OUT(B):                        {held:.1%}")
    print(f"Случайные ключи (B):                {bm:.1%} ± {bs:.1%}  (z={z:+.1f})")
    print(f"\nОтображение (глиф->лат.согласная): {mp}")
    print(f"\n{'>>> СИГНАЛ: скелеты реальны (z>5 и держится на held-out)' if z>5 and held>bm*1.5 else 'нет сигнала: попадания на уровне случайных'}")

if __name__=='__main__':
    main()
