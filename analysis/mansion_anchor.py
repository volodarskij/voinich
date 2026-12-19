# -*- coding: utf-8 -*-
"""
СТРОГИЙ ТЕСТ ЯКОРЯ: f68r1 метки = 28 лунных стоянок?
Позиционно-замкнутый (метка_i <-> стоянка_i) => нельзя черри-пикнуть.
Если это шифр, глиф должен КОНСИСТЕНТНО отображаться в одну согласную по всем парам.
Меряем консистентность глиф->согласная; сравниваем со случайным порядком стоянок (baseline).
Перебираем сдвиг (какая метка = стоянка 1) и направление.
"""
import re, collections, random, statistics
random.seed(0)
# 28 стоянок -> консонантный скелет (без 'al'/'sad', без гласных)
MANSIONS=['sharatain','butain','thurayya','dabaran','haqa','hana','dhira','nathrah',
 'tarf','jabhah','zubrah','sarfah','awwa','simak','ghafr','zubana','iklil','qalb',
 'shaulah','naaim','baldah','dhabih','bula','suud','akhbiyah','farghmukdim','farghthani','batnhut']
VOW=set('aeiou')
def skel(w): return ''.join(c for c in w if c not in VOW)
MSK=[skel(m) for m in MANSIONS]

# f68r1 метки (порядок чтения), консонантный скелет (без o/e/a/y глифов)
LABELS="okodaly odchecthy otcheody okoaly chocfhy octhey otshey otydy okear cphocthy ytchody otys olor ockhy ofcheor otchdy otykchs otol otor oiinar okoldy ykchdy ocphy okeeodal okshor osdaiin otochedy dolchedy".split()
MULTI=['cth','ckh','cph','cfh','ch','sh']
VG=set('oeay')
def units(w):
    o=[];i=0
    while i<len(w):
        for m in MULTI:
            if w.startswith(m,i):o.append(m);i+=len(m);break
        else:o.append(w[i]);i+=1
    return o
def lskel(w): return [u for u in units(w) if u not in VG]
LSK=[lskel(w) for w in LABELS]

def consistency(labs, mans):
    """выравниваем метка_i<->стоянка_i позиционно; голоса глиф->согласная; консистентность."""
    votes=collections.defaultdict(collections.Counter)
    npairs=0
    for lg, ms in zip(labs, mans):
        n=min(len(lg),len(ms))
        for k in range(n):
            votes[lg[k]][ms[k]]+=1
        npairs+=n
    if not votes: return 0
    # консистентность = сумма топ-голосов / всего голосов (взвеш.)
    cons=sum(v.most_common(1)[0][1] for v in votes.values())
    tot=sum(sum(v.values()) for v in votes.values())
    return cons/tot

def main():
    print(f"Меток f68r1: {len(LSK)} | стоянок: {len(MSK)}")
    best=(0,None)
    for direction,mans in [('fwd',MSK),('rev',MSK[::-1])]:
        for off in range(28):
            m2=mans[off:]+mans[:off]
            c=consistency(LSK, m2[:len(LSK)])
            if c>best[0]: best=(c,f"{direction} off={off}")
    print(f"Лучшая консистентность (реальные стоянки): {best[0]:.3f} [{best[1]}]")
    # baseline: случайный порядок 'стоянок' той же формы
    base=[]
    for _ in range(300):
        sh=MSK[:]; random.shuffle(sh)
        b=max(consistency(LSK, (sh[off:]+sh[:off])[:len(LSK)]) for off in range(0,28,4))
        base.append(b)
    bm=statistics.mean(base); bs=statistics.pstdev(base)
    z=(best[0]-bm)/bs if bs else 0
    print(f"Baseline (случайный порядок стоянок): {bm:.3f} ± {bs:.3f}")
    print(f"z-score: {z:+.2f}")
    print(f"{'>>> ЯКОРЬ РАБОТАЕТ: метки шифруют стоянки консистентно!' if z>4 else 'нет: консистентность на уровне случайного => метки НЕ стоянки под шифром'}")

if __name__=='__main__':
    main()
