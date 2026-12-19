# -*- coding: utf-8 -*-
"""
ПОИСК КЛЮЧА на единицах v101 (правка красной команды: v101 = один знак/символ, h2=2.57).
Каждый v101-знак -> буква (много-к-одному, т.к. ~70 знаков > 26). Гомофонный декод.
Обучение на первой половине, held-out на второй; оценка = доля реальных слов.
"""
import re, os, collections, random, math, unicodedata
random.seed(0)
SRC=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\data\voyn_101.txt"
REF=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\data\ref"

def load_v101():
    toks=[]
    for line in open(SRC,encoding='latin-1'):
        m=re.match(r'<[^>]+>(.*)',line)
        if not m: continue
        body=m.group(1)
        body=re.sub(r'[-=]$','',body.strip())
        for w in re.split(r'[.,]',body):
            w=w.strip()
            # выкинуть спецмаркеры кроме глифов; оставить как есть (каждый символ=знак)
            w=re.sub(r'[<>!?%*\[\]{}+@]','',w)
            if w and '�' not in w: toks.append(w)
    return toks

def lang_data(name,n=3):
    raw=open(os.path.join(REF,name+'.txt'),encoding='utf-8',errors='ignore').read()
    t=unicodedata.normalize('NFKD',raw.lower()); t=re.sub(r'[^a-z]',' ',t); t=re.sub(r'\s+',' ',t)
    ctx=collections.Counter(); gram=collections.Counter()
    for i in range(len(t)-n+1): ctx[t[i:i+n-1]]+=1; gram[t[i:i+n]]+=1
    D=set(w for w in t.split() if len(w)>=2)
    return gram,ctx,D

def decode(words,mp): return ' '.join(''.join(mp.get(c,'') for c in w) for w in words)
def realfrac(words,mp,D):
    dec=[''.join(mp.get(c,'') for c in w) for w in words]; dec=[w for w in dec if len(w)>=2]
    return sum(1 for w in dec if w in D)/len(dec) if dec else 0

def solve(words,alpha,gram,ctx,restarts=5,iters=4000):
    tu=[]
    for w in words[:6000]: tu.extend(w); tu.append(' ')
    ng=collections.Counter()
    for i in range(len(tu)-2): ng[(tu[i],tu[i+1],tu[i+2])]+=1
    def tlp(a,b,c): g=a+b+c; return math.log2((gram.get(g,0)+1)/(ctx.get(a+b,0)+27))
    def score(mp):
        t=0;n=0
        for (a,b,c),k in ng.items(): t+=tlp(mp.get(a,'x'),mp.get(b,'x'),mp.get(c,'x'))*k; n+=k
        return t/n if n else -99
    letters='abcdefghijklmnopqrstuvwxyz'; best=-1e9;bm=None
    for r in range(restarts):
        mp={c:random.choice(letters) for c in alpha}; mp[' ']=' '
        s=score(mp)
        for _ in range(iters):
            c=random.choice(alpha); old=mp[c]; mp[c]=random.choice(letters)
            n=score(mp)
            if n>s: s=n
            else: mp[c]=old
        if s>best: best=s;bm=dict(mp)
    return bm

def main():
    toks=load_v101()
    fr=collections.Counter(c for w in toks for c in w)
    alpha=[c for c,n in fr.items() if n>=40]
    toks=[''.join(c for c in w if c in alpha) for w in toks]; toks=[w for w in toks if len(w)>=2]
    H=len(toks)//2; train=toks[:H]; test=toks[H:]
    print(f"v101: {len(toks)} слов, {len(alpha)} знаков (freq>=40)")
    import statistics
    print(f"\n{'язык':9s} {'train':>7s} {'HELDOUT':>8s} {'случайн':>8s}")
    for name in ['latin','italian','german','finnish','czech']:
        gram,ctx,D=lang_data(name)
        mp=solve(train,alpha,gram,ctx,restarts=3,iters=2500)
        tr=realfrac(train[:4000],mp,D); ho=realfrac(test[:5000],mp,D)
        base=statistics.mean(realfrac(test[:2000],{c:random.choice('abcdefghijklmnopqrstuvwxyz') for c in alpha},D) for _ in range(8))
        ex=decode(test[:12],mp) if name=='latin' else ''
        print(f"{name:9s} {tr:6.1%} {ho:7.1%} {base:7.1%}  {'>>> КЛЮЧ' if ho>0.30 and ho>base*3 else ''}  {ex}")

if __name__=='__main__':
    main()
