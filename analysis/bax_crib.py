# -*- coding: utf-8 -*-
"""
ВНЕШНИЕ crib-кандидаты (Bax 2014 + звёздные метки): конкретные пары слово↔значение по образу.
Проверяем held-out консистентность. Логика: если слово = ИМЯ СОБСТВЕННОЕ (растения/звезды),
оно обязано быть РЕДКИМ и ЛОКАЛИЗОВАННЫМ (на «своём» фолио/разделе), а не частым служебным.

Пары Bax: oror=juniper(f15v/16r), doary=Taurus/Плеяды(f68r3), kantaron≈Centaurea(f2r),
kooratu=coriander(f41v), kooton=cotton(f31r), kaur=hellebore(f3v).
Два НЕЗАВИСИМЫХ совпадения Bax↔Sherwood: f2r=Centaurea, f41v=Coriander.

Тесты:
 (1) где в рукописи реально встречается каждое слово (все вхождения с фолио)?
 (2) частота и «локализованность» (burstiness): имя должно быть редким/сгруппированным;
 (3) есть ли слово на СВОЁМ фолио вообще (иначе привязка ложна).
"""
import os, sys, json, collections, re
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
CORPUS=os.path.join(BASE,"analysis","corpus.json")
LABELS=os.path.join(BASE,"analysis","labels.json")
EVA=set('oeaydiklrtnqshcpfmg')

# слово (EVA как в реестре Bax) : (ожидаемое фолио, значение)
BAX={
 'oror':('f15v/f16r','juniper'),
 'doary':('f68r3','Taurus/Pleiades'),
 'kydain':('f2r','Centaurea?'),   # kantaron — вариативно; проверим и родственные
 'keeredal':('f41v','coriander'),  # kooratu ~ keeredal (метка f41v!)
 'kooton':('f31r','cotton'),
 'kaur':('f3v','hellebore'),
}

def load():
    d=json.load(open(CORPUS,encoding='utf-8'))
    occ=collections.defaultdict(list); freq=collections.Counter()
    byfolio=collections.defaultdict(list)
    for ln in d['lines']:
        for w in ln['words']:
            if w and all(c in EVA for c in w):
                freq[w]+=1; occ[w].append(ln['folio']); byfolio[ln['folio']].append(w)
    return occ, freq, byfolio

def main():
    occ, freq, byfolio = load()
    labels=json.load(open(LABELS,encoding='utf-8'))
    # словарь метка->фолио
    labmap=collections.defaultdict(list)
    for cls,items in labels.items():
        for it in items:
            labmap[it['w']].append((cls,it['folio']))
    N=sum(freq.values())
    print(f"Всего слов-токенов: {N}, типов: {len(freq)}\n")
    print("Проверка crib-кандидатов Bax/звёзды (имя собственное => редкое+локализованное):\n")
    for w,(exp,mean) in BAX.items():
        f=freq.get(w,0)
        folios=sorted(set(occ.get(w,[])))
        inlab=labmap.get(w,[])
        onexp = any(e.strip() in ''.join(folios) for e in exp.split('/'))
        print(f"'{w}' (Bax: {mean}, ожид. фолио {exp}):")
        print(f"   частота={f}, встречается на {len(folios)} фолио: {folios[:8]}{'...' if len(folios)>8 else ''}")
        if inlab: print(f"   как МЕТКА: {inlab}")
        # локализованность
        if f==0:
            print(f"   ❌ слова НЕТ в тексте вообще")
        elif f==1:
            print(f"   ✓ hapax (1 раз) — максимально локализовано; на фолио {folios}")
        else:
            print(f"   частотность {f}; {'ЛОКАЛИЗОВАНО' if len(folios)<=3 else 'РАЗМАЗАНО по '+str(len(folios))+' фолио (не имя собств.)'}")
        # на своём ли фолио
        hit=[e for e in exp.replace('/',' ').split() if any(e in fo for fo in folios+[c[1] for c in inlab])]
        print(f"   на ожидаемом фолио {exp}: {'ДА' if hit else 'НЕТ'}")
        print()
    # проверка ot/ok = 'Al-' : доля звёздных меток с этим префиксом
    star=[it['w'] for it in labels.get('Cc',[])]+[it['w'] for it in labels.get('Lz',[])]
    star=[w for w in star if all(c in EVA for c in w)]
    otok=sum(1 for w in star if w.startswith('ot') or w.startswith('ok'))
    txt=[w for fo in byfolio for w in byfolio[fo]]
    otok_txt=sum(1 for w in txt if w.startswith('ot') or w.startswith('ok'))
    print(f"Гипотеза ot/ok='Al-': звёздные метки с ot/ok = {otok/len(star)*100:.0f}% ({otok}/{len(star)}); "
          f"в тексте {otok_txt/len(txt)*100:.0f}%")
    print("(если у звёздных меток ot/ok РЕЗКО чаще, чем в тексте — совместимо с артиклем-префиксом имён)")

if __name__=='__main__':
    main()
