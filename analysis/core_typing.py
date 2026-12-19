# -*- coding: utf-8 -*-
"""
ФУНДАМЕНТ метода «контекстная грид-пропагация» (Вентрис для Войнича).
Строим КОНСТРЕЙНТ-СКАФФОЛД: каждому частому ядро-коду приписываем
 (1) грамматический тип — по распределению СУФФИКСОВ (колесо = падеж/число/роль);
 (2) семантическое поле — по РАЗДЕЛУ, где код встречается (гербарий/бальнео/астро/рецепты...);
 (3) степень 'зажатости' — насколько код специфичен одному полю (низкая энтропия раздела).
Самые зажатые + грамматически типизированные коды = ЛУЧШИЕ МИШЕНИ для заземления crib'ом.
Через них потом пропагируется любая обоснованная догадка.
"""
import os, sys, json, collections, math, re
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paradigm import seg
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"

def sec(f):
    n=int(re.match(r'f(\d+)',f).group(1))
    return 'herbal' if n<=66 else 'astro' if n<=73 else 'balneo' if n<=84 else 'cosmo' if n<=86 else 'pharma' if n<=102 else 'recipe'

def load():
    d=json.load(open(os.path.join(BASE,'analysis','corpus.json'),encoding='utf-8'))
    # для каждого ядра: счётчик суффиксов и разделов
    suf=collections.defaultdict(collections.Counter); sect=collections.defaultdict(collections.Counter)
    freq=collections.Counter()
    for ln in d['lines']:
        s=sec(ln['folio'])
        for w in ln['words']:
            if '?' in w or '*' in w: continue
            p,st,sf=seg(w)
            if not st: continue
            freq[st]+=1; suf[st][sf or '∅']+=1; sect[st][s]+=1
    return freq, suf, sect

def entropy(c):
    n=sum(c.values()); return -sum((v/n)*math.log2(v/n) for v in c.values()) if n else 0

def gtype(sufc):
    """грубый грамматический тип по доминирующему суффиксу."""
    top=sufc.most_common(1)[0][0]
    # закрытый класс окончаний Войнича -> роли (эвристика)
    if top in ('y','dy','edy','eedy','eey'): return 'A(-y/dy: частотн.флексия)'
    if top in ('aiin','ain','iin','in'): return 'B(-aiin: класс "n")'
    if top in ('ol','or','al','ar','l','r'): return 'C(-ol/ar: класс "r/l")'
    if top in ('am','an','m','n','s'): return 'D(-m/n/s)'
    return 'E(прочее:'+top+')'

def main():
    freq, suf, sect = load()
    top=[c for c,n in freq.most_common(60)]
    print(f"Частых ядро-кодов: {len(top)} (мишени констрейнт-скаффолда)\n")
    print(f"{'ядро':6s} {'част':>5} {'грам.тип':>26} {'семант.поле (доминанта)':>28} {'зажат':>6}")
    print("-"*80)
    rows=[]
    for c in top:
        H=entropy(sect[c])                      # энтропия раздела: 0=зажат в один раздел
        dom=sect[c].most_common(1)[0]
        domshare=dom[1]/sum(sect[c].values())
        rows.append((H, c, freq[c], gtype(suf[c]), dom[0], domshare))
    # печатаем, сортируя по зажатости (растущая энтропия)
    for H,c,f,gt,field,sh in sorted(rows):
        print(f"{c:6s} {f:5d} {gt:>26} {field+f' {sh*100:.0f}%':>28} {H:6.2f}")
    print()
    print("ЧТЕНИЕ: коды вверху (низкая 'зажат'=энтропия) — специфичны ОДНОМУ разделу =")
    print("лучшие мишени для crib'а (их семант.поле известно). Грам.тип сужает часть речи.")
    print("Пример пропагации: заземлив 1 код класса C в гербарии как растение-свойство,")
    print("констрейним все коды класса C в гербарии в то же поле -> проверка на согласованность.")
    # самые зажато-специфичные коды по каждому разделу (кандидаты в 'ключевые термины поля')
    print("\nСАМЫЕ СПЕЦИФИЧНЫЕ коды по разделам (кандидаты-мишени для заземления):")
    byfield=collections.defaultdict(list)
    for H,c,f,gt,field,sh in rows:
        if sh>=0.6 and f>=25: byfield[field].append((c,f,sh,gt))
    for field,lst in byfield.items():
        lst.sort(key=lambda x:-x[2])
        print(f"  [{field}]: "+", ".join(f"{c}({sh*100:.0f}%,{gt[:1]})" for c,f,sh,gt in lst[:6]))

if __name__=='__main__':
    main()
