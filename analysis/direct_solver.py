# -*- coding: utf-8 -*-
"""
НОВЫЙ ПОДХОД: прямая оптимизация доли реальных ДЛИННЫХ слов (не триграмм).
Все прошлые ложные хиты фабриковали короткие слова, оптимизируя триграммы.
Здесь целевая функция = число реальных слов длины>=5 в декоде -> оптимизируем ИМЕННО это.
Если максимум близок к 0 на длинных — шифр этой структуры невозможен; если высок — ключ.
Прогон по многим языкам, единицы = склейка глифов.
"""
import re, os, json, collections, random, unicodedata
random.seed(0)
REF=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\data\ref"
CORPUS=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\analysis\corpus.json"
MULTI=['cth','ckh','cph','cfh','ch','sh']
def units(w):
    o=[];i=0
    while i<len(w):
        for m in MULTI:
            if w.startswith(m,i):o.append(m);i+=len(m);break
        else:o.append(w[i]);i+=1
    return o
def load_types():
    d=json.load(open(CORPUS,encoding='utf-8'))
    c=collections.Counter(w for ln in d['lines'] for w in ln['words'] if '?' not in w and '*' not in w)
    return c
def dict_by_len(name):
    t=unicodedata.normalize('NFKD',open(os.path.join(REF,name+'.txt'),encoding='utf-8',errors='ignore').read().lower())
    D=set(w for w in re.findall(r'[a-z]+',t) if len(w)>=2)
    return D
def main():
    freq=load_types()
    types=[(w,units(w),c) for w,c in freq.items()]
    alpha=sorted({u for _,us,_ in types for u in us})
    # длинные типы (декод-длина = число единиц; берём слова с >=5 единиц)
    longtypes=[(w,us,c) for w,us,c in types if len(us)>=5]
    print(f"Единиц {len(alpha)} | длинных типов (>=5 единиц) {len(longtypes)}")
    # индекс: единица -> индексы длинных типов, где она есть (для инкрементального скоринга)
    LT=[us for _,us,_ in longtypes]
    unit2t=collections.defaultdict(set)
    for i,us in enumerate(LT):
        for u in set(us): unit2t[u].add(i)
    for name in ['latin','italian','german','finnish','english','czech']:
        D=dict_by_len(name)
        def isreal(us,mp):
            dec=''.join(mp.get(u,'') for u in us); return len(dec)>=5 and dec in D
        pool=list('abcdefghijklmnopqrstuvwxyz'); best=-1;bm=None
        for r in range(3):
            random.shuffle(pool); mp={u:pool[i%26] for i,u in enumerate(alpha)}
            status=[isreal(us,mp) for us in LT]; s=sum(status)
            for _ in range(6000):
                a,b=random.sample(alpha,2); mp[a],mp[b]=mp[b],mp[a]
                aff=unit2t[a]|unit2t[b]
                ns=[isreal(LT[i],mp) for i in aff]
                delta=sum(ns)-sum(status[i] for i in aff)
                if delta>=0:
                    s+=delta
                    for i,v in zip(aff,ns): status[i]=v
                else:
                    mp[a],mp[b]=mp[b],mp[a]
            if s>best: best=s;bm=dict(mp)
        frac=best/len(LT)
        ex=[''.join(bm.get(u,'') for u in us) for us in LT]
        exreal=[x for x in ex if len(x)>=5 and x in D]
        import collections as _c
        endc=_c.Counter(x[-3:] for x in exreal)
        print(f"  {name:9s}: реальных длинных типов {best}/{len(LT)} = {frac:.1%} | уникальных {len(set(exreal))} | топ-концовки {dict(endc.most_common(4))}")
        print(f"            примеры: {list(set(exreal))[:8]}")
    print("\nКлюч => заметная доля РАЗНЫХ длинных слов реальны (и разнообразны).")
    print("Артефакт => почти 0 или все из одной семьи (как -tatem).")

if __name__=='__main__':
    main()
