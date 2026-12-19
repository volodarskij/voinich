# -*- coding: utf-8 -*-
"""
Выравнивание НАДЁЖНОГО сегмента: тетради Q1-Q3 (f1-24, Писец 1, Herbal A) — исходный порядок
сохранён (переплёт перемешал ТЕТРАДИ между собой, но внутри Q1-Q3 подряд). Каждая страница r/v =
отдельное растение → ~46 растений по порядку. Выравниваем с первыми ~46 алхимическими травами.
Ждёт analysis/alch_features.json = [{"name","flower_color","leaf_shape","root_type"}] от агента.
Метрика: доля совпадений признаков при выравнивании по порядку vs нуль (перестановка травника).
"""
import os, sys, json, collections, re, random, statistics
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
random.seed(2026)
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
FEAT=os.path.join(BASE,"analysis","herbal_features.json")
ALCH=os.path.join(BASE,"analysis","alch_features.json")
CORPUS=os.path.join(BASE,"analysis","corpus.json")
FIELDS=["flower_color","flower_shape","leaf_shape","root_type"]

def q13_pages():
    # страницы f1r..f24v по порядку (Q1-Q3), исключая отсутствующий f12
    order=[]
    for n in range(1,25):
        if n==12: continue
        for s in ('r','v'): order.append(f"f{n}{s}")
    return order

def ms(a,b):
    s=0;c=0
    for f in FIELDS:
        va=a.get(f); vb=b.get(f)
        if va and vb and va not in('none','none_visible','нет',None) and vb not in('none','none_visible','нет',None):
            c+=1; s+= 1 if va==vb else 0
    return s,c

def main():
    if not os.path.exists(ALCH):
        print(f"Ожидаю {ALCH} от агента (признаки травника). Каркас готов.")
        print(f"Надёжный сегмент Q1-Q3: {len(q13_pages())} страниц-растений: {q13_pages()[:10]}...")
        return
    feat=json.load(open(FEAT,encoding='utf-8'))
    alch=json.load(open(ALCH,encoding='utf-8'))
    pages=[p for p in q13_pages() if p in feat]
    m=min(len(pages),len(alch))
    def score(vfol, aseq):
        tot=0;cnt=0
        for i in range(min(len(vfol),len(aseq))):
            s,c=ms(feat[vfol[i]],aseq[i]); tot+=s;cnt+=c
        return tot/cnt if cnt else 0
    real=score(pages,alch)
    nulls=[]
    for _ in range(2000):
        a2=alch[:]; random.shuffle(a2); nulls.append(score(pages,a2))
    nm=statistics.mean(nulls); nsd=statistics.pstdev(nulls) or 1e-9
    p=sum(1 for v in nulls if v>=real)/len(nulls)
    print(f"Выравнивание Q1-Q3 ({m} растений) с травником по порядку:")
    print(f"  доля совпадений признаков: реал={real:.3f} нуль={nm:.3f}±{nsd:.3f} z={(real-nm)/nsd:+.2f} p={p:.3f}")
    if p<0.02: print("  ⭐ порядок подтверждается — травник = источник Herbal A, даёт якорь фолио↔растение")
    else: print("  -> не лучше случайного: порядок не подтверждается даже на надёжном сегменте")

if __name__=='__main__':
    main()
