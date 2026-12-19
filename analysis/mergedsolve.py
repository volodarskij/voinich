# -*- coding: utf-8 -*-
"""
КРИТИКА #1: барьер оказался артефактом EVA -> перерешать подстановку на СКЛЕЕННЫХ единицах
(писцовый знак = один символ), оценивая по ДОЛЕ РЕАЛЬНЫХ СЛОВ (триграммы геймятся).
Вопрос: если решать на верных единицах, поднимается ли доля реальных слов выше пола (~10%)?
Если НЕТ даже на склейке — Войнич != простая (моно)подстановка ни на каких единицах.
Контроль честности: та же проверка на НАСТОЯЩЕЙ латыни даёт ~100%.
"""
import re, os, sys, json, math, random, collections, unicodedata
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
random.seed(2025)
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
CORPUS=os.path.join(BASE,"analysis","corpus.json")
REF=os.path.join(BASE,"data","ref")

# ---- склейка EVA в писцовые знаки (+минимы, схема h2=2.28) ----
MULTI=sorted(['cth','ckh','cph','cfh','ch','sh','aiin','aiir','ain','air','iin','iir','in','eee','ee'],
             key=len,reverse=True)
def tok(w):
    out=[];i=0
    while i<len(w):
        for m in MULTI:
            if w.startswith(m,i): out.append(m);i+=len(m);break
        else: out.append(w[i]);i+=1
    return out

def voy_words(lang=None):
    d=json.load(open(CORPUS,encoding='utf-8'))
    ws=[]
    for ln in d['lines']:
        if lang and ln['lang']!=lang: continue
        for w in ln['words']:
            if '?' in w or '*' in w: continue
            ws.append(w)
    return ws

# ---- языковые ресурсы: словарь слов + триграм-модель символов ----
def clean(raw):
    t=unicodedata.normalize('NFKD',raw.lower()); t=''.join(c for c in t if not unicodedata.combining(c))
    return re.sub(r'[^a-z ]',' ',t)
def load_lang(name):
    raw=open(os.path.join(REF,name+'.txt'),encoding='utf-8',errors='ignore').read()
    c=clean(raw); words=[w for w in c.split() if w]
    wset=set(words)
    # абджад-словарь: скелеты без гласных (для гипотезы опущенных гласных)
    skel=set(re.sub(r'[aeiou]','',w) for w in words if w)
    # триграм-модель
    s=' '.join(words[:60000]); gram=collections.Counter(); ctx=collections.Counter()
    for i in range(len(s)-2):
        ctx[s[i:i+2]]+=1; gram[s[i:i+3]]+=1
    V=len(set(s))
    return wset, skel, (gram,ctx,V), words

def tri(model,g):
    gram,ctx,V=model
    return math.log2((gram.get(g,0)+1)/(ctx.get(g[:2],0)+V))

# ---- солвер: единица -> буква, hill-climb по триграмме, оценка real-word ----
def unit_alpha(voywords, top=42):
    c=collections.Counter(u for w in voywords for u in tok(w))
    return [u for u,_ in c.most_common(top)]

def decode_toks(vtoks, mp):
    return [''.join(mp.get(u,'') for u in ut) for ut in vtoks]

def tri_score(decwords, model):
    s=' '.join(decwords); tot=0;cnt=0
    for i in range(len(s)-2): tot+=tri(model,s[i:i+3]); cnt+=1
    return tot/cnt if cnt else -99

def realword_frac(decwords, wset, skel):
    hit=0; hs=0
    for d in decwords:
        if not d: continue
        if d in wset: hit+=1
        if re.sub(r'[aeiou]','',d) in skel or d in skel: hs+=1
    n=sum(1 for d in decwords if d)
    return hit/n, hs/n

def solve(vtoks, alpha, model, restarts=4, iters=1500):
    pool=list('abcdefghijklmnopqrstuvwxyz')
    best=(-1e9,None)
    for r in range(restarts):
        random.shuffle(pool)
        mp={u:pool[i%26] for i,u in enumerate(alpha)}
        sc=tri_score(decode_toks(vtoks,mp),model)
        for it in range(iters):
            u1,u2=random.sample(alpha,2)
            mp[u1],mp[u2]=mp[u2],mp[u1]
            nsc=tri_score(decode_toks(vtoks,mp),model)
            if nsc>=sc: sc=nsc
            else: mp[u1],mp[u2]=mp[u2],mp[u1]
        if sc>best[0]: best=(sc,dict(mp))
    return best

def main():
    langs=['latin','italian','german']
    voy=voy_words('B')[:2500]   # язык B, ограниченно для скорости
    alpha=unit_alpha(voy)
    vtoks=[tok(w) for w in voy]   # предвычисленная токенизация
    print(f"Войнич-B: {len(voy)} слов, склеено в {len(alpha)} писцовых единиц")
    print(f"единицы: {' '.join(alpha[:25])}...\n")

    # КОНТРОЛЬ честности критерия: доля реальных слов в самой латыни
    for name in langs:
        wset,skel,model,words=load_lang(name)
        ctrl=sum(1 for w in words[:2000] if w in wset)/2000
        print(f"[{name}] контроль: доля реальных слов в самом {name} = {ctrl*100:.0f}% (эталон 100%)")
    print()

    print(f"{'язык':8s} | {'три-скор':>9} | {'РЕАЛ.СЛОВ':>9} | {'НУЛЬ-слов':>9} | {'скелет':>7} | {'НУЛЬ-скел':>9}")
    print("-"*66)
    pool=list('abcdefghijklmnopqrstuvwxyz')
    for name in langs:
        wset,skel,model,words=load_lang(name)
        sc,mp=solve(vtoks,alpha,model)
        dec=decode_toks(vtoks,mp)
        rw,rs=realword_frac(dec,wset,skel)
        # НУЛЬ: 15 случайных отображений — чего стоят проценты «сами по себе»
        nrw=[];nrs=[]
        for _ in range(15):
            random.shuffle(pool); rmp={u:pool[i%26] for i,u in enumerate(alpha)}
            d=decode_toks(vtoks,rmp); a,b=realword_frac(d,wset,skel); nrw.append(a);nrs.append(b)
        import statistics as st
        print(f"{name:8s} | {sc:9.3f} | {rw*100:8.1f}% | {st.mean(nrw)*100:8.1f}% | {rs*100:6.1f}% | {st.mean(nrs)*100:8.1f}%")
        print(f"         примеры декода: {' '.join(dec[:10])}")
    print("\nЧтение: если РЕАЛ.СЛОВ << контроля (≈100%) и на уровне ~10% — даже на склеенных")
    print("единицах Войнич НЕ вскрывается моноподстановкой -> он не 1:1 шифр (verbose/номенклатор).")

    # ---- РЕШАЮЩИЙ falsifiable-тест абджада: топ-частотные слова -> частотные функционалы? ----
    print("\n=== ФИНАЛ: декод ТОП-частотных слов Войнича (если абджад真, тут функционалы) ===")
    topv=[w for w,_ in collections.Counter(voy).most_common(20)]
    for name in ['italian','latin']:
        wset,skel,model,words=load_lang(name)
        sc,mp=solve(vtoks,alpha,model)
        # частотные функционалы языка и их скелеты
        topL=[w for w,_ in collections.Counter(words).most_common(40)]
        topLskel=set(re.sub(r'[aeiou]','',w) for w in topL)
        dec=[''.join(mp.get(u,'') for u in tok(w)) for w in topv]
        hit=sum(1 for d in dec if d in wset); hitf=sum(1 for d in dec if d in set(topL))
        hsk=sum(1 for d in dec if re.sub(r'[aeiou]','',d) in topLskel)
        print(f"[{name}] топ-20 слов Войнича -> {' '.join(f'{v}:{d}' for v,d in list(zip(topv,dec))[:8])}")
        print(f"         реальных слов: {hit}/20 | из них ТОП-40 функционалов: {hitf}/20 | скелет∈топ-функц: {hsk}/20")
    print("Вывод: если топ-слова НЕ ложатся в частотные функционалы — абджад-скелет 66–84%")
    print("был артефактом плотного пространства (само­обман), а не сигналом. Дверь абджада закрыта.")

if __name__=='__main__':
    main()
