# -*- coding: utf-8 -*-
"""
Количественная проверка гипотез.
H_auto: САМОЦИТИРОВАНИЕ (Timm & Schinner). Доля слов, отстоящих на edit-distance<=1
        от одного из K предыдущих слов. Сравнить с перемешанным порядком.
        Высокая доля + чувствительность к порядку => текст порождён само-копированием
        (соседние слова — вариации друг друга), что типично для алгоритма/мистификации,
        но также описывает реальную структуру Войнича.
H_len:  распределение длин против биномиального (генеративный признак).
H_adj:  как часто идут подряд near-повторы (qokedy qokedy qokeedy).
"""
import json, collections, random, math
random.seed(1)
CORPUS = r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\analysis\corpus.json"

def load_seq(lang=None):
    with open(CORPUS,encoding='utf-8') as f: d=json.load(f)
    seq=[]
    for ln in d['lines']:
        if lang and ln['lang']!=lang: continue
        for w in ln['words']:
            if '?' in w or '*' in w: continue
            seq.append(w)
    return seq

def ed1(a,b):
    """True если расстояние Левенштейна между a,b <= 1 (быстрая проверка)."""
    if a==b: return True
    la,lb=len(a),len(b)
    if abs(la-lb)>1: return False
    if la==lb:  # одна замена
        diff=sum(1 for x,y in zip(a,b) if x!=y)
        return diff==1
    # одна вставка/удаление
    if la>lb: a,b=b,a; la,lb=lb,la
    i=j=0; skipped=False
    while i<la and j<lb:
        if a[i]==b[j]: i+=1; j+=1
        else:
            if skipped: return False
            skipped=True; j+=1
    return True

def auto_cite(seq, K=25):
    """Доля слов на ED<=1 от какого-то из K предыдущих."""
    hit=0
    from collections import deque
    win=deque(maxlen=K)
    for w in seq:
        if any(ed1(w,p) for p in win): hit+=1
        win.append(w)
    return hit/len(seq)

def adj_near(seq):
    """Доля соседних пар (i,i+1) с ED<=1 (не считая полного равенства отдельно)."""
    eq=near=0
    for a,b in zip(seq,seq[1:]):
        if a==b: eq+=1
        elif ed1(a,b): near+=1
    n=len(seq)-1
    return eq/n, near/n

def binom_fit(seq):
    lens=[len(w) for w in seq]
    n=len(lens); mean=sum(lens)/n
    var=sum((l-mean)**2 for l in lens)/n
    # для биномиального Bin(N,p): var/mean = 1-p < 1 ; для Пуассона var/mean=1
    return mean,var,var/mean

def main():
    for lang in [None,'B']:
        seq=load_seq(lang)
        # baseline: тот же мультимножество слов, случайный порядок
        shuf=seq[:]; random.shuffle(shuf)
        print("="*60)
        print("ЯЗЫК:", lang or "ВЕСЬ", f"| слов {len(seq)}")
        ac_real=auto_cite(seq); ac_shuf=auto_cite(shuf)
        print(f"  Самоцитирование (ED<=1 к 25 предыдущим): реальный порядок {100*ac_real:.1f}%"
              f"  | перемешанный {100*ac_shuf:.1f}%")
        eq,near=adj_near(seq); eqs,nears=adj_near(shuf)
        print(f"  Соседи-повторы: точный повтор {100*eq:.2f}% (перемеш {100*eqs:.2f}%);"
              f" ED<=1 {100*near:.2f}% (перемеш {100*nears:.2f}%)")
        mean,var,ratio=binom_fit(seq)
        print(f"  Длина слова: mean={mean:.2f} var={var:.2f} var/mean={ratio:.2f}"
              f"  (Пуассон=1.0; <1 => 'слишком ровное', генеративное)")
    print("\nИнтерпретация:")
    print("  - Разрыв real>>shuf по самоцитированию => слова НЕ независимы:")
    print("    соседние слова систематически являются мелкими вариациями друг друга.")
    print("  - var/mean<1 => длины слишком регулярны для естественного текста.")

if __name__=='__main__':
    main()
