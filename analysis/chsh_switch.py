# -*- coding: utf-8 -*-
"""
СВЕЖАЯ РАБОТА (Parisel 2026, arXiv 2604.25979): «дискретный boolean-switch, устанавливаемый
ОДИН РАЗ НА ФОЛИО, управляет ГЛАСНОЙ после диграфов ch и sh» — доминантная компонента A/B,
89% held-out. Проверяем ядро утверждения на НАШИХ данных (воспроизводимость + потенциальный
структурный ключ: если это 1 бит на страницу, его можно снять и нормализовать текст).

Тест: для каждого фолио — что идёт сразу после ch и sh (гласная-подобная единица: e/ee/o/a/y/иное).
Вопрос:
 (1) БИМОДАЛЬНО ли по фолио отношение (ch→e)/(ch→o) — т.е. страницы делятся на два режима?
 (2) совпадает ли режим с диалектом A/B (Currier)?
 (3) насколько «однобит»: доля доминирующей гласной на странице (чем ближе к 1, тем чётче switch).
Нуль: перемешать назначение символов после ch/sh глобально (убить страничную привязку).
"""
import os, sys, json, collections, statistics, random
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
random.seed(2026)
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
CORPUS=os.path.join(BASE,"analysis","corpus.json")
EVA=set('oeaydiklrtnqshcpfmg')
# после ch/sh идёт «гласная»: сгруппируем следующий символ
def next_after(w, di):
    out=[]; i=0
    while i<len(w):
        if w.startswith(di,i):
            j=i+len(di)
            nx=w[j] if j<len(w) else '#'  # '#' = конец слова
            out.append(nx); i=j
        else: i+=1
    return out

def main():
    d=json.load(open(CORPUS,encoding='utf-8'))
    per_folio=collections.defaultdict(lambda: collections.Counter())
    lang={}
    lv=collections.defaultdict(collections.Counter)
    glob=collections.Counter()
    for ln in d['lines']:
        fo=ln['folio']; lv[fo][ln.get('lang')]+=1
        for w in ln['words']:
            if w and all(c in EVA for c in w):
                for di in ('ch','sh'):
                    for nx in next_after(w,di):
                        per_folio[fo][nx]+=1; glob[nx]+=1
    for fo,c in lv.items(): lang[fo]=c.most_common(1)[0][0]
    print("Что следует за ch/sh (глобально):", glob.most_common(8))
    total=sum(glob.values())
    # ключевые гласные-кандидаты
    vowels=['e','o','a','y']
    # для каждого фолио: доля e vs o среди {e,o} (основная оппозиция)
    ratios=[]; doms=[]
    ab=collections.defaultdict(list)
    for fo,c in per_folio.items():
        eo=c['e']+c['o']
        if eo<15: continue
        r=c['e']/eo
        ratios.append(r);
        dom=max(c['e'],c['o'])/eo; doms.append(dom)
        ab[lang.get(fo)].append(r)
    print(f"\nФолио с >=15 наблюдений ch/sh+{{e,o}}: {len(ratios)}")
    print(f"Доля (ch/sh→e) среди {{e,o}} по фолио: медиана={statistics.median(ratios):.2f}")
    # бимодальность: доля фолио в крайних зонах vs середине
    extreme=sum(1 for r in ratios if r<0.25 or r>0.75)/len(ratios)
    mid=sum(1 for r in ratios if 0.4<=r<=0.6)/len(ratios)
    print(f"Фолио в КРАЙНИХ режимах (r<0.25 или >0.75): {extreme*100:.0f}%  |  в середине (0.4-0.6): {mid*100:.0f}%")
    print(f"Средняя 'чёткость switch' (доля доминирующей): {statistics.mean(doms):.2f}")
    print(f"\nПо диалекту (доля ch/sh→e среди e,o):")
    for l in ('A','B'):
        if ab[l]: print(f"  {l}: среднее r={statistics.mean(ab[l]):.2f} (n={len(ab[l])} фолио)")
    # нуль: если бы гласная была независима от фолио, разброс r был бы биномиальным вокруг общего p
    p=glob['e']/(glob['e']+glob['o'])
    # ожид. std биномиальной доли при ~среднем n
    ns=[per_folio[fo]['e']+per_folio[fo]['o'] for fo in per_folio if per_folio[fo]['e']+per_folio[fo]['o']>=15]
    exp_sd=statistics.mean(math.sqrt(p*(1-p)/n) for n in ns) if ns else 0
    obs_sd=statistics.pstdev(ratios)
    print(f"\nРазброс r по фолио: набл. sd={obs_sd:.3f} vs ожид.(биномиальн., если нет switch) sd={exp_sd:.3f}")
    print(f"  overdispersion = {obs_sd/exp_sd:.1f}x  (>>1 => страничный switch РЕАЛЕН, воспроизводим)")
    print("\nВердикт: если overdispersion>>1 и бимодальность высокая — Parisel-switch подтверждён на")
    print("наших данных как страничный бит. Тогда A/B — не языки, а состояние этого бита (+template).")

import math
if __name__=='__main__':
    main()
