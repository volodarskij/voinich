# -*- coding: utf-8 -*-
"""
ПОИСК КЛЮЧА, вариант 2: подстановка на глиф-ЕДИНИЦАХ, критерий = доля ПОЛНЫХ реальных слов
(не скелетов — их не подделать). Обучение подстановки на A (триграммы латыни),
судим по доле реальных латинских слов на held-out B. Калибровка случайными ключами.
Быстро: агрегируем триграммы, оценка real-word на выборке.
"""
import re, os, json, collections, random, math, unicodedata
random.seed(1)
REF=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\data\ref"
CORPUS=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\analysis\corpus.json"
MULTI=['cth','ckh','cph','cfh','ch','sh']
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
def latin_data(name='latin',n=3):
    raw=open(os.path.join(REF,name+'.txt'),encoding='utf-8',errors='ignore').read()
    t=unicodedata.normalize('NFKD',raw.lower()); t=re.sub(r'[^a-z]',' ',t); t=re.sub(r'\s+',' ',t)
    ctx=collections.Counter(); gram=collections.Counter()
    for i in range(len(t)-n+1): ctx[t[i:i+n-1]]+=1; gram[t[i:i+n]]+=1
    D=set(w for w in t.split() if len(w)>=2)
    return gram,ctx,D
def unit_words(tokens):
    seqs=[units(w) for w in tokens]
    fr=collections.Counter(u for s in seqs for u in s)
    keep=set(u for u,c in fr.items() if c>=15)
    return [[u for u in s if u in keep] for s in seqs if any(u in keep for u in s)], sorted(keep)
def decode(words,mp): return ' '.join(''.join(mp.get(u,'') for u in w) for w in words)
def realfrac(words,mp,D):
    dec=[''.join(mp.get(u,'') for u in w) for w in words]; dec=[w for w in dec if len(w)>=2]
    return sum(1 for w in dec if w in D)/len(dec) if dec else 0
def solve(trainwords,alpha,gram,ctx,restarts=6,iters=4000):
    """быстрый солвер: агрегируем unit-триграммы train, скорим маппинг по ним."""
    text_units=[]
    for w in trainwords[:6000]:
        text_units.extend(w); text_units.append(' ')
    ng=collections.Counter()
    for i in range(len(text_units)-2):
        ng[(text_units[i],text_units[i+1],text_units[i+2])]+=1
    def tlp(a,b,c):
        g=a+b+c; return math.log2((gram.get(g,0)+1)/(ctx.get(a+b,0)+27))
    def score(mp):
        tot=0;cnt=0
        for (a,b,c),n in ng.items():
            tot+=tlp(mp.get(a,a),mp.get(b,b),mp.get(c,c))*n; cnt+=n
        return tot/cnt if cnt else -99
    pool=list('abcdefghijklmnopqrstuvwxyz'); best=-1e9;bm=None
    for r in range(restarts):
        random.shuffle(pool); mp={u:pool[i%26] for i,u in enumerate(alpha)}; mp[' ']=' '
        s=score(mp)
        for _ in range(iters):
            a,b=random.sample(alpha,2); mp[a],mp[b]=mp[b],mp[a]
            n=score(mp)
            if n>s: s=n
            else: mp[a],mp[b]=mp[b],mp[a]
        if s>best: best=s;bm=dict(mp)
    return bm
def main():
    A,B=load_ab()
    Aw,Aa=unit_words(A); Bw,Ba=unit_words(B); alpha=sorted(set(Aa)|set(Ba))
    import statistics
    print(f"Единиц {len(alpha)}. Поиск ключа против разных языков (held-out B, доля реальных слов):\n")
    print(f"{'язык':10s} {'train(A)':>9s} {'HELDOUT(B)':>11s} {'случайн':>8s} вердикт")
    hit=False
    for name in ['latin','italian','german','english','finnish','czech','french','spanish']:
        gram,ctx,D=latin_data(name)
        mp=solve(Aw,alpha,gram,ctx,restarts=4,iters=3000)
        ho=realfrac(Bw[:6000],mp,D); tr=realfrac(Aw[:4000],mp,D)
        base=statistics.mean(realfrac(Bw[:2500],{u:random.choice('abcdefghijklmnopqrstuvwxyz') for u in alpha},D) for _ in range(12))
        sig = ho>0.30 and ho>base*3
        if sig: hit=True
        print(f"{name:10s} {tr:8.1%} {ho:10.1%} {base:7.1%}  {'>>> КЛЮЧ!' if sig else 'нет'}")
    print("\nКЛЮЧ = held-out доля реальных слов >30% и >>случайн. Иначе — не эта структура/язык.")
if __name__=='__main__':
    main()
