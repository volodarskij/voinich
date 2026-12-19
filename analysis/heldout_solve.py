# -*- coding: utf-8 -*-
"""
КУЛЬМИНАЦИЯ исправленной методологии:
 - единицы: склейка глифов (ch/sh/виселицы) — ближе к писцовому знаку, не EVA-символы;
 - обучение подстановки на Currier A, ПРОВЕРКА на held-out Currier B (и наоборот);
 - оценка по ДОЛЕ РЕАЛЬНЫХ СЛОВ (не триграммы).
Если held-out доля реальных слов >> базовой хоть для одного языка — настоящий хит.
"""
import re, os, json, collections, math, random, unicodedata
random.seed(0)
REF=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\data\ref"
CORPUS=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\analysis\corpus.json"
MULTI=['cth','ckh','cph','cfh','ch','sh']
SYM="abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"

def units(w):
    o=[];i=0
    while i<len(w):
        for m in MULTI:
            if w.startswith(m,i): o.append(m);i+=len(m);break
        else: o.append(w[i]);i+=1
    return o

def load_ab():
    d=json.load(open(CORPUS,encoding='utf-8')); A=[];B=[]
    for ln in d['lines']:
        for w in ln['words']:
            if '?' in w or '*' in w: continue
            (A if ln['lang']=='A' else B if ln['lang']=='B' else A).append(w)
    return A,B

def to_units_string(tokens):
    """строка единиц, слова через пробел; редкие единицы отбрасываем."""
    seqs=[units(w) for w in tokens]
    fr=collections.Counter(u for s in seqs for u in s)
    keep=set(u for u,c in fr.items() if c>=20)
    words=[]
    for s in seqs:
        s2=[u for u in s if u in keep]
        if s2: words.append(s2)
    return words, sorted(keep)

def lang_model(name,n=3):
    raw=open(os.path.join(REF,name+'.txt'),encoding='utf-8',errors='ignore').read()
    t=unicodedata.normalize('NFKD',raw.lower()); t=''.join(c for c in t if not unicodedata.combining(c))
    t=re.sub(r'[^a-z]',' ',t); t=re.sub(r'\s+',' ',t)
    ctx=collections.Counter(); gram=collections.Counter()
    for i in range(len(t)-n+1): ctx[t[i:i+n-1]]+=1; gram[t[i:i+n]]+=1
    V=27
    D=set(w for w in t.split() if len(w)>=2)
    def lp(s):
        tot=0;c=0
        for i in range(len(s)-n+1):
            g=s[i:i+n]; tot+=math.log2((gram.get(g,0)+1)/(ctx.get(g[:-1],0)+V)); c+=1
        return tot/c if c else -99
    return lp,D

def decode(words, mapping, sep=' '):
    return sep.join(''.join(mapping.get(u,'') for u in w) for w in words)

def solve_on(trainwords, alpha, lp, restarts=4, iters=3000):
    # оптимизируем триграммный скор на TRAIN (по строке с пробелами)
    pool=list('abcdefghijklmnopqrstuvwxyz')
    best=-1e9; bestmap=None
    # агрегируем триграммы train по единицам? проще: строка train
    for r in range(restarts):
        random.shuffle(pool)
        mp={u:pool[i%26] for i,u in enumerate(alpha)}
        s=lp(decode(trainwords,mp))
        for _ in range(iters):
            a,b=random.sample(alpha,2); mp[a],mp[b]=mp[b],mp[a]
            n=lp(decode(trainwords,mp))
            if n>s: s=n
            else: mp[a],mp[b]=mp[b],mp[a]
        if s>best: best=s; bestmap=dict(mp)
    return bestmap

def realfrac(words, mapping, D):
    dec=[''.join(mapping.get(u,'') for u in w) for w in words]
    dec=[w for w in dec if len(w)>=2]
    if not dec: return 0
    return sum(1 for w in dec if w in D)/len(dec)

def main():
    A,B=load_ab()
    Aw,Aalpha=to_units_string(A); Bw,Balpha=to_units_string(B)
    alpha=sorted(set(Aalpha)|set(Balpha))
    print(f"Единиц-символов: {len(alpha)} | A-слов {len(Aw)} B-слов {len(Bw)}")
    print("Обучение на A -> проверка на held-out B, оценка по доле реальных слов:\n")
    print(f"{'язык':10s} {'train_rf(A)':>12s} {'HELDOUT_rf(B)':>14s} {'baseline':>9s}")
    for name in ['latin','italian','german','english','finnish']:
        lp,D=lang_model(name)
        mp=solve_on(Aw[:6000],alpha,lp,restarts=3,iters=2500)
        tr=realfrac(Aw[:6000],mp,D)
        ho=realfrac(Bw[:6000],mp,D)
        # baseline: доля реальных слов при СЛУЧАЙНОМ отображении
        base=[]
        for _ in range(5):
            rm={u:random.choice('abcdefghijklmnopqrstuvwxyz') for u in alpha}
            base.append(realfrac(Bw[:3000],rm,D))
        bl=sum(base)/len(base)
        flag='  <<< ХИТ!' if ho>0.30 and ho>bl*3 else ''
        print(f"{name:10s} {tr:11.1%} {ho:13.1%} {bl:8.1%}{flag}")
    print("\nХит = held-out доля реальных слов >30% и >>baseline. Иначе — снова не язык-подстановка.")

if __name__=='__main__':
    main()
