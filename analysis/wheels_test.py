# -*- coding: utf-8 -*-
"""
Тест трёх механик шифра (запрос пользователя):
  H-A. КОЛЁСА МОРФЕМ, вращающиеся в разные стороны (префикс +1/слово, суффикс -1/слово, любые периоды).
       Сигнатура: детерминированное колесо периода P делает класс морфемы функцией (i mod P)
       -> периодичность: chi2 по остаткам mod p и автокорреляция классов по лагу.
       Направление вращения на детектор не влияет (периодичность инвариантна к знаку).
  H-B. СДВИГ ТОЛЬКО СОГЛАСНЫХ (гласные не шифруются).
       Фиксированный сдвиг = частный случай моноподстановки (закрыт солвером, реестр #1).
       Вращающийся/накопительный сдвиг согласных -> униграммы и биграммы согласных ВЫРАВНИВАЮТСЯ
       (ротация усредняет распределение по кольцу). Сигнатура: flatness согласного скелета.
  H-C. НАКОПИТЕЛЬНЫЙ СДВИГ (Тритемий: сдвиг растёт по мере текста; шаг на слово/строку/медленный).
       Сигнатуры: (1) одинаковые слова открытого текста дают РАЗНЫЕ шифрослова -> TTR взлетает,
       топ-слово исчезает; (2) повторы одного шифрослова возможны только при совпадении фазы
       -> позиции повторов концентрируются в остатках mod P; (3) медленный сдвиг -> дрейф
       распределения глифов между блоками рукописи, растущий с расстоянием.

Каждый детектор сначала прогоняется на СИНТЕТИКЕ (латынь под соответствующим шифром) —
если детектор не ловит собственную синтетику, его молчание на Войниче ничего не значит.
"""
import json, math, random, collections, os, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from verify_lang import clean
import morph, sukhotin

CORPUS = r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\analysis\corpus.json"
LATIN  = r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\data\ref\latin.txt"
random.seed(7)

MULTI=['cth','ckh','cph','cfh','ch','sh']
def glyph_units(w):
    o=[];i=0
    while i<len(w):
        for m in MULTI:
            if w.startswith(m,i): o.append(m);i+=len(m);break
        else: o.append(w[i]);i+=1
    return o

# ---------------- данные ----------------
def load_voynich():
    d=json.load(open(CORPUS,encoding='utf-8'))
    toks=[]; line_id=[]; folio=[]
    for li,ln in enumerate(d['lines']):
        for w in ln['words']:
            if '?' in w or '*' in w: continue
            toks.append(w); line_id.append(li); folio.append(ln['folio'])
    return toks, line_id, folio

def load_latin(nwords=38000):
    raw=open(LATIN,encoding='utf-8',errors='ignore').read()
    ws=clean(raw).split()
    ws=[w for w in ws if w]
    return ws[:nwords]

# ---------------- симуляторы шифров на латыни ----------------
AZ='abcdefghijklmnopqrstuvwxyz'
VOW=set('aeiou')
CONS=[c for c in AZ if c not in VOW]

def sim_prog_word(words, step=1, mod=26):
    """Накопительный сдвиг: слово i сдвинуто на (i*step) mod 26 (Тритемий по словам)."""
    out=[]
    for i,w in enumerate(words):
        k=(i*step)%mod
        out.append(''.join(AZ[(AZ.index(c)+k)%26] for c in w))
    return out

def sim_prog_slow(words, every=300):
    """Медленный накопительный сдвиг: +1 к ключу каждые `every` слов (≈страница)."""
    out=[]
    for i,w in enumerate(words):
        k=(i//every)%26
        out.append(''.join(AZ[(AZ.index(c)+k)%26] for c in w))
    return out

def sim_cons_prog(words, step=1):
    """Сдвиг ТОЛЬКО согласных по кольцу согласных, ключ растёт на слово."""
    ring=CONS; L=len(ring); idx={c:i for i,c in enumerate(ring)}
    out=[]
    for i,w in enumerate(words):
        k=(i*step)%L
        out.append(''.join(ring[(idx[c]+k)%L] if c in idx else c for c in w))
    return out

def sim_wheels_morph(words, P=7, S=5):
    """Колёса морфем: префикс-колесо +1/слово (период 7), суффикс-колесо -1/слово (период 5)."""
    PRE=['qo','o','y','ch','sh','da','ol'][:P]
    SUF=['y','dy','aiin','ar','ol'][:S]
    return [PRE[i%P]+w+SUF[(-i)%S] for i,w in enumerate(words)]

# ---------------- статистики ----------------
def stat_repeats(tokens):
    c=collections.Counter(tokens); n=len(tokens)
    top=c.most_common(20)
    ttr=len(c)/n
    top1=top[0][1]/n; top20=sum(k for _,k in top)/n
    return ttr, top1, top20, top[0][0]

def stat_modp(tokens, pmax=40, minocc=30):
    """Средний z chi2-неравномерности остатков позиций mod p по частым типам."""
    pos=collections.defaultdict(list)
    for i,t in enumerate(tokens): pos[t].append(i)
    types=[t for t,ps in pos.items() if len(ps)>=minocc]
    res={}
    for p in range(2,pmax+1):
        zs=[]
        for t in types:
            ps=pos[t]; n=len(ps); e=n/p
            cnt=collections.Counter(x%p for x in ps)
            chi2=sum((cnt.get(r,0)-e)**2/e for r in range(p))
            df=p-1
            zs.append((chi2-df)/math.sqrt(2*df))
        res[p]=sum(zs)/len(zs) if zs else 0.0
    best=max(res.items(), key=lambda kv:kv[1])
    return res,best,len(types)

def stat_modp_lines(tokens, line_id, pmax=40, minocc=30):
    """То же, но фаза = номер СТРОКИ (ключ шагает на строку)."""
    pos=collections.defaultdict(list)
    for t,li in zip(tokens,line_id): pos[t].append(li)
    types=[t for t,ps in pos.items() if len(ps)>=minocc]
    res={}
    for p in range(2,pmax+1):
        zs=[]
        for t in types:
            ps=pos[t]; n=len(ps); e=n/p
            cnt=collections.Counter(x%p for x in ps)
            chi2=sum((cnt.get(r,0)-e)**2/e for r in range(p))
            df=p-1
            zs.append((chi2-df)/math.sqrt(2*df))
        res[p]=sum(zs)/len(zs) if zs else 0.0
    best=max(res.items(), key=lambda kv:kv[1])
    return res,best,len(types)

def mi_at_lag(seq, lag):
    n=len(seq)-lag
    j=collections.Counter(); a=collections.Counter(); b=collections.Counter()
    for i in range(n):
        x,y=seq[i],seq[i+lag]; j[(x,y)]+=1; a[x]+=1; b[y]+=1
    mi=0.0
    for (x,y),k in j.items():
        mi += (k/n)*math.log2(k*n/(a[x]*b[y]))
    return mi

def stat_autocorr(seq, maxlag=40, nshuf=12):
    """MI(class_i; class_{i+L}) по лагам, z относительно перемешанного базлайна."""
    base=[]
    sh=list(seq)
    for _ in range(nshuf):
        random.shuffle(sh); base.append(mi_at_lag(sh,1))
    mu=sum(base)/len(base)
    sd=math.sqrt(sum((x-mu)**2 for x in base)/len(base)) or 1e-9
    return {L:(mi_at_lag(seq,L)-mu)/sd for L in range(1,maxlag+1)}

def prefix_classes(tokens, topk=12):
    pres=[morph.segment(w)[0] for w in tokens]
    top=set(p for p,_ in collections.Counter(pres).most_common(topk))
    return [p if p in top else 'OTH' for p in pres]

def suffix_classes(tokens, topk=12):
    sufs=[morph.segment(w)[2] for w in tokens]
    top=set(s for s,_ in collections.Counter(sufs).most_common(topk))
    return [s if s in top else 'OTH' for s in sufs]

def cons_flatness(tokens, vowels, unit_fn):
    """flatness = H/Hmax униграмм и条 биграмм согласного скелета (1.0 = идеально ровно)."""
    uni=collections.Counter(); bi=collections.Counter(); ctx=collections.Counter()
    for w in tokens:
        sk=[u for u in unit_fn(w) if u not in vowels]
        uni.update(sk)
        for x,y in zip(sk,sk[1:]): bi[(x,y)]+=1; ctx[x]+=1
    K=len(uni); N=sum(uni.values())
    if K<2 or N==0: return 0,0,K
    h1=-sum(c/N*math.log2(c/N) for c in uni.values())
    NB=sum(bi.values())
    h2=-sum(c/NB*math.log2(c/ctx[x]) for (x,y),c in bi.items()) if NB else 0
    return h1/math.log2(K), h2/math.log2(K), K

def js_div(p,q):
    ks=set(p)|set(q); sp=sum(p.values()); sq=sum(q.values())
    d=0.0
    for k in ks:
        a=p.get(k,0)/sp; b=q.get(k,0)/sq; m=(a+b)/2
        if a: d+=0.5*a*math.log2(a/m)
        if b: d+=0.5*b*math.log2(b/m)
    return d

def stat_drift(tokens, unit_fn, nblocks=12):
    """JS-дивергенция униграмм глифов между блоками vs расстояние блоков + Спирмен."""
    N=len(tokens); bs=N//nblocks
    dists=[]
    blocks=[]
    for b in range(nblocks):
        c=collections.Counter()
        for w in tokens[b*bs:(b+1)*bs]: c.update(unit_fn(w))
        blocks.append(c)
    pairs=[]
    for i in range(nblocks):
        for j in range(i+1,nblocks):
            pairs.append((j-i, js_div(blocks[i],blocks[j])))
    # Спирмен(расстояние, JS)
    def rank(v):
        s=sorted(range(len(v)),key=lambda i:v[i]); r=[0]*len(v)
        for k,i in enumerate(s): r[i]=k
        return r
    xs=[d for d,_ in pairs]; ys=[j for _,j in pairs]
    rx,ry=rank(xs),rank(ys); n=len(xs)
    mx=sum(rx)/n; my=sum(ry)/n
    num=sum((a-mx)*(b-my) for a,b in zip(rx,ry))
    den=math.sqrt(sum((a-mx)**2 for a in rx)*sum((b-my)**2 for b in ry)) or 1e-9
    near=sum(j for d,j in pairs if d==1)/max(1,sum(1 for d,_ in pairs if d==1))
    far=sum(j for d,j in pairs if d>=nblocks//2)/max(1,sum(1 for d,_ in pairs if d>=nblocks//2))
    return near, far, num/den

def folio_spread(tokens, folio, topk=10):
    """Сколько разных фолио покрывает каждый топ-токен (накопит. пофолийный ключ душит разброс)."""
    c=collections.Counter(tokens)
    nf=len(set(folio))
    out=[]
    for t,_ in c.most_common(topk):
        fs=set(f for w,f in zip(tokens,folio) if w==t)
        out.append((t,len(fs)))
    return out, nf

def latin_units(w): return list(w)

# ---------------- прогон ----------------
def peaks(res, thr=4.0):
    return [(p,round(z,1)) for p,z in sorted(res.items(), key=lambda kv:-kv[1]) if z>thr][:6]

def main():
    print("="*78)
    print("ЗАГРУЗКА")
    vt, vline, vfolio = load_voynich()
    lat = load_latin()
    print(f"Войнич: {len(vt)} токенов, {len(set(vfolio))} фолио | Латынь: {len(lat)} слов")

    # ============ H-C: НАКОПИТЕЛЬНЫЙ СДВИГ ============
    print("\n"+"="*78)
    print("H-C. НАКОПИТЕЛЬНЫЙ СДВИГ — сигнатура 1: разрушение повторов (TTR/топ-слово)")
    for name,toks in [("латынь ОТКРЫТАЯ",lat),
                      ("латынь Тритемий/слово",sim_prog_word(lat)),
                      ("латынь Тритемий/медленный(300)",sim_prog_slow(lat)),
                      ("ВОЙНИЧ",vt)]:
        ttr,t1,t20,w1=stat_repeats(toks)
        print(f"  {name:32s} TTR={ttr:.3f} топ1={100*t1:.2f}% топ20={100*t20:.1f}% (топ-слово: {w1})")

    print("\nH-C сигнатура 2: фазовая концентрация повторов (chi2 остатков позиций mod p, средний z)")
    for name,toks in [("латынь ОТКРЫТАЯ",lat),
                      ("латынь Тритемий/слово mod26",sim_prog_word(lat)),
                      ("ВОЙНИЧ (фаза=слово)",vt)]:
        res,best,nt=stat_modp(toks)
        print(f"  {name:32s} типов≥30: {nt:3d} | max z: p={best[0]} z={best[1]:.1f} | пики>4σ: {peaks(res)}")
    res,best,nt=stat_modp_lines(vt,vline)
    print(f"  {'ВОЙНИЧ (фаза=строка)':32s} типов≥30: {nt:3d} | max z: p={best[0]} z={best[1]:.1f} | пики>4σ: {peaks(res)}")

    print("\nH-C сигнатура 3: дрейф распределения глифов между блоками (медленный ключ)")
    for name,toks,uf in [("латынь ОТКРЫТАЯ",lat,latin_units),
                         ("латынь Тритемий/медленный(300)",sim_prog_slow(lat),latin_units),
                         ("ВОЙНИЧ",vt,glyph_units)]:
        near,far,rho=stat_drift(toks,uf)
        print(f"  {name:32s} JS(сосед)={near:.4f} JS(далёкие)={far:.4f} Спирмен(dist,JS)={rho:+.2f}")

    sp,nf=folio_spread(vt,vfolio)
    print(f"\nH-C доп.: покрытие фолио топ-токенами (всего фолио {nf}):")
    print("  "+", ".join(f"{t}:{k}" for t,k in sp))

    # ============ H-B: СДВИГ ТОЛЬКО СОГЛАСНЫХ ============
    print("\n"+"="*78)
    print("H-B. СДВИГ ТОЛЬКО СОГЛАСНЫХ (вращающийся) — flatness согласного скелета (H/Hmax)")
    _,vow_v=sukhotin.sukhotin(sukhotin.load())
    print(f"  гласные Войнича по Сухотину: {sorted(vow_v)}")
    for name,toks,uf,vw in [("латынь ОТКРЫТАЯ",lat,latin_units,VOW),
                            ("латынь cons-Тритемий/слово",sim_cons_prog(lat),latin_units,VOW),
                            ("ВОЙНИЧ",vt,glyph_units,vow_v)]:
        f1,f2,K=cons_flatness(toks,vw,uf)
        print(f"  {name:32s} K={K:2d} flat_uni={f1:.3f} flat_bi={f2:.3f}")
    print("  (фиксированный сдвиг согласных ⊂ моноподстановка — уже закрыт солвером, реестр #1)")

    # повторы под cons-шифром тоже рушатся — покажем
    ttr,t1,_,_=stat_repeats(sim_cons_prog(lat))
    ttr0,t10,_,_=stat_repeats(lat)
    ttrv,t1v,_,_=stat_repeats(vt)
    print(f"  TTR: латынь {ttr0:.3f} -> cons-Тритемий {ttr:.3f} | Войнич {ttrv:.3f}")

    # ============ H-A: КОЛЁСА МОРФЕМ (разнонаправленные) ============
    print("\n"+"="*78)
    print("H-A. КОЛЁСА МОРФЕМ ±: периодичность классов префикса/суффикса")
    synth=sim_wheels_morph(lat)
    for name,toks in [("СИНТЕТИКА колёса P7/S5",synth),("ВОЙНИЧ",vt)]:
        pc=prefix_classes(toks); sc=suffix_classes(toks)
        rp,bp,_=stat_modp_classes(pc)
        rs,bs_,_=stat_modp_classes(sc)
        print(f"  {name}:")
        print(f"    префикс mod-p: max z p={bp[0]} z={bp[1]:.1f} | пики>4σ: {peaks(rp)}")
        print(f"    суффикс mod-p: max z p={bs_[0]} z={bs_[1]:.1f} | пики>4σ: {peaks(rs)}")
        ac=stat_autocorr(pc,maxlag=30,nshuf=8)
        acp=[(L,round(z,1)) for L,z in sorted(ac.items(),key=lambda kv:-kv[1]) if z>5][:6]
        print(f"    автокорр префикса (z>5): {acp if acp else 'нет'}")

    print("\nГотово. Интерпретация — в отчёте.")

def stat_modp_classes(classes, pmax=40):
    """chi2 фазовой зависимости КЛАССА (не типа слова): распределение класса по остаткам mod p."""
    n=len(classes)
    cats=sorted(set(classes))
    res={}
    for p in range(2,pmax+1):
        # таблица класс × остаток; chi2 независимости
        tab=collections.Counter((c,i%p) for i,c in enumerate(classes))
        rowt=collections.Counter(c for c in classes)
        colt=collections.Counter(i%p for i in range(n))
        chi2=0.0
        for c in cats:
            for r in range(p):
                e=rowt[c]*colt[r]/n
                if e>0:
                    o=tab.get((c,r),0)
                    chi2+=(o-e)**2/e
        df=(len(cats)-1)*(p-1)
        res[p]=(chi2-df)/math.sqrt(2*df)
    best=max(res.items(),key=lambda kv:kv[1])
    return res,best,len(cats)

if __name__=='__main__':
    main()
