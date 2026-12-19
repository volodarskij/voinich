# -*- coding: utf-8 -*-
"""
ИДЕЯ ПАНЕЛИ (криптоаналитик, К2): СТРАНИЧНЫЙ/ТЕТРАДНЫЙ КЛЮЧ.
Если шифр-таблица (Naibbe-типа) менялась по тетрадям/бифолио, частотный профиль
ядро-кодов должен ДРЕЙФОВАТЬ СКАЧКАМИ на физических границах тетрадей, а не плавно/
по темам. Это объяснило бы, почему единый солвер всегда падал (он усреднял разные
таблицы). И дало бы стратегию: решать тетрадь за тетрадью.

Метод:
 - последовательность страниц в порядке рукописи; на каждой — вектор частот топ-K ядер;
 - косинус-расстояние между соседними страницами; всплеск = смена профиля;
 - сравнить средний скачок НА границах тетрадей (Q) против границ ВНУТРИ тетради,
   и против границ СЕКЦИЙ (тема: гербарий/баня/астро/фарма/рецепты);
 - нуль: случайные разбиения того же числа границ (перестановка порядка страниц).
Успех К2: скачок на границах Q >> внутри Q и >> нуль, и НЕ объясняется темой.
"""
import os, sys, re, json, math, random, collections, statistics
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paradigm import seg
random.seed(2026)
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
ZL=os.path.join(BASE,"data","ZL3b-n.txt")
CORPUS=os.path.join(BASE,"analysis","corpus.json")
EVA=set('oeaydiklrtnqshcpfmg')

def page_meta():
    """folio -> (quire, illustration_section)"""
    meta={}
    hdr=re.compile(r'^<(f[0-9]+[rv][0-9]?)>\s*<!\s*(.*?)>')
    for line in open(ZL,encoding='utf-8'):
        m=hdr.match(line)
        if not m: continue
        attrs=dict(re.findall(r'\$([A-Z])=([A-Za-z0-9])', m.group(2)))
        meta[m.group(1)]=(attrs.get('Q'), attrs.get('I'), attrs.get('B'))
    return meta

def page_cores():
    """folio -> Counter ядер (по corpus.json, в порядке файла); + folio->lang"""
    d=json.load(open(CORPUS,encoding='utf-8'))
    pg=collections.OrderedDict(); lang={}
    langvote=collections.defaultdict(collections.Counter)
    for ln in d['lines']:
        fo=ln['folio']
        pg.setdefault(fo, collections.Counter())
        langvote[fo][ln.get('lang')]+=1
        for w in ln['words']:
            if w and all(c in EVA for c in w):
                st=seg(w)[1]
                if st: pg[fo][st]+=1
    for fo,c in langvote.items(): lang[fo]=c.most_common(1)[0][0]
    return pg, lang

def cos(a,b,keys):
    va=[a.get(k,0) for k in keys]; vb=[b.get(k,0) for k in keys]
    na=math.sqrt(sum(x*x for x in va)); nb=math.sqrt(sum(x*x for x in vb))
    if na==0 or nb==0: return 0.0
    return sum(x*y for x,y in zip(va,vb))/(na*nb)

def main():
    meta=page_meta()
    pg, lang=page_cores()
    folios=[f for f in pg if sum(pg[f].values())>=30]
    # общий словарь топ-ядер
    tot=collections.Counter()
    for f in folios: tot.update(pg[f])
    keys=[k for k,_ in tot.most_common(150)]
    # расстояния между соседними страницами в порядке рукописи
    dists=[]
    for i in range(len(folios)-1):
        f1,f2=folios[i],folios[i+1]
        d=1-cos(pg[f1],pg[f2],keys)
        q1=meta.get(f1,(None,))[0]; q2=meta.get(f2,(None,))[0]
        s1=meta.get(f1,(None,None,None))[1]; s2=meta.get(f2,(None,None,None))[1]
        boundary_q = (q1!=q2)
        boundary_s = (s1!=s2)
        dists.append((d, boundary_q, boundary_s, f1, f2))
    alld=[d for d,_,_,_,_ in dists]
    dq=[d for d,bq,bs,_,_ in dists if bq]
    din=[d for d,bq,bs,_,_ in dists if not bq]
    ds=[d for d,bq,bs,_,_ in dists if bs]
    dns=[d for d,bq,bs,_,_ in dists if not bs]
    print(f"Страниц: {len(folios)}, соседних переходов: {len(dists)}")
    print(f"Тетрадей (Q): {len(set(m[0] for m in meta.values() if m[0]))}, границ Q: {len(dq)}")
    print(f"\nКосинус-расстояние профиля ядер между соседними страницами:")
    print(f"  все переходы:        {statistics.mean(alld):.3f} ± {statistics.pstdev(alld):.3f}")
    print(f"  граница ТЕТРАДИ (Q): {statistics.mean(dq):.3f} (n={len(dq)})")
    print(f"  внутри тетради:      {statistics.mean(din):.3f} (n={len(din)})")
    print(f"  граница СЕКЦИИ:      {statistics.mean(ds):.3f} (n={len(ds)})")
    print(f"  внутри секции:       {statistics.mean(dns):.3f} (n={len(dns)})")
    # нуль-перестановка: перемешать порядок страниц, границы Q на тех же позициях
    obs=statistics.mean(dq)-statistics.mean(din)
    qflags=[bq for _,bq,_,_,_ in dists]
    nulls=[]
    for _ in range(2000):
        perm=folios[:]; random.shuffle(perm)
        dd=[1-cos(pg[perm[i]],pg[perm[i+1]],keys) for i in range(len(perm)-1)]
        a=[dd[i] for i in range(len(dd)) if qflags[i]]; b=[dd[i] for i in range(len(dd)) if not qflags[i]]
        nulls.append(statistics.mean(a)-statistics.mean(b))
    nm=statistics.mean(nulls); nsd=statistics.pstdev(nulls) or 1e-9
    p=sum(1 for v in nulls if v>=obs)/len(nulls)
    print(f"\nТетрадный скачок (Q − внутри): наблюд {obs:+.4f} | нуль {nm:+.4f}±{nsd:.4f} | z={(obs-nm)/nsd:+.2f} | p={p:.3f}")
    obs_s=statistics.mean(ds)-statistics.mean(dns)
    print(f"Секционный скачок (тема): {obs_s:+.4f}  (для сравнения — сколько объясняет ТЕМА)")

    # РЕШАЮЩИЙ контроль: скачок Q внутри ОДНОГО языка (A/B) — снимаем конфаунд смены регистра/писца
    same=[(i,d) for i,(d,bq,bs,f1,f2) in enumerate(dists) if lang.get(f1)==lang.get(f2)]
    sq=[d for i,d in same if dists[i][1]]
    sin_=[d for i,d in same if not dists[i][1]]
    if len(sq)>=5:
        obs2=statistics.mean(sq)-statistics.mean(sin_)
        # нуль: перемешать страницы ВНУТРИ каждого языка (языковая последовательность сохранена)
        byl=collections.defaultdict(list)
        for f in folios: byl[lang.get(f)].append(f)
        nulls2=[]
        for _ in range(2000):
            pl={l:random.sample(fs,len(fs)) for l,fs in byl.items()}
            ptr={l:0 for l in byl}
            perm=[]
            for f in folios:
                l=lang.get(f); perm.append(pl[l][ptr[l]]); ptr[l]+=1
            a=[];b=[]
            for i,(d,bq,bs,f1,f2) in enumerate(dists):
                if lang.get(f1)!=lang.get(f2): continue
                dd=1-cos(pg[perm[i]],pg[perm[i+1]],keys)
                (a if bq else b).append(dd)
            if a and b: nulls2.append(statistics.mean(a)-statistics.mean(b))
        nm2=statistics.mean(nulls2); nsd2=statistics.pstdev(nulls2) or 1e-9
        p2=sum(1 for v in nulls2 if v>=obs2)/len(nulls2)
        print(f"\nСТРАТИФИЦИРОВАННО (только переходы внутри одного языка A/B):")
        print(f"  граница Q: {statistics.mean(sq):.3f} (n={len(sq)}) vs внутри: {statistics.mean(sin_):.3f} (n={len(sin_)})")
        print(f"  скачок {obs2:+.4f} | нуль {nm2:+.4f}±{nsd2:.4f} | z={(obs2-nm2)/nsd2:+.2f} | p={p2:.3f}")
    else:
        print(f"\nСТРАТИФИЦИРОВАННО: слишком мало одноязычных границ Q (n={len(sq)})")
    print("\nВердикт К2: тетрадный ключ реален, если z(Q)>3 и p<0.01 И скачок Q сопоставим/выше секционного.")
    print("Если скачок объясняется только СЕКЦИЕЙ (тема), а Q≈внутри — ключ по тетрадям не подтверждён.")

if __name__=='__main__':
    main()
