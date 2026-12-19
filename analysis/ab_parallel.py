# -*- coding: utf-8 -*-
"""
A<->B ПАРАЛЛЕЛЬ (встроенная 'розетта'): A и B — одно содержание в двух кодировках/
регистрах, или две разные системы?
Тесты:
 1) Перекрытие инвентаря ОСНОВ A vs B (против нуля: случайное деление корпуса пополам).
 2) Перекрытие инвентаря АФФИКСОВ (префикс/суффикс) A vs B.
 3) B = A + систематический аффикс? (доля B-слов, равных A-слову + фикс. префикс/суффикс).
Если A/B делят основы и аффиксы близко к случайному делению — один язык, два регистра.
Если основы делят, а аффиксы РАЗНЫЕ — один язык, два грамм. регистра (=> смысл).
Если ничего не делят — две системы/шум.
"""
import json, collections, random, statistics
random.seed(2)
from paradigm import seg
CORPUS=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\analysis\corpus.json"

def load():
    d=json.load(open(CORPUS,encoding='utf-8'))
    A=[];B=[]
    for ln in d['lines']:
        for w in ln['words']:
            if '?' in w or '*' in w: continue
            if ln['lang']=='A': A.append(w)
            elif ln['lang']=='B': B.append(w)
    return A,B

def inv(tokens):
    stems=collections.Counter(); pres=collections.Counter(); sufs=collections.Counter()
    for w in tokens:
        p,st,s=seg(w)
        if st: stems[st]+=1
        pres[p]+=1; sufs[s]+=1
    return stems,pres,sufs

def jac(a,b,minc=2):
    sa={x for x,c in a.items() if c>=minc}; sb={x for x,c in b.items() if c>=minc}
    u=len(sa|sb); return len(sa&sb)/u if u else 0

def main():
    A,B=load()
    print(f"A: {len(A)} токенов | B: {len(B)}")
    sA,pA,fA=inv(A); sB,pB,fB=inv(B)
    print(f"\n1) Перекрытие ОСНОВ A/B (Jaccard): {jac(sA,sB):.3f}")
    print(f"2) Перекрытие ПРЕФИКСОВ: {jac(pA,pB):.3f} | СУФФИКСОВ: {jac(fA,fB):.3f}")
    # нуль: случайно поделить весь корпус на две части такого же размера
    allt=A+B; random.shuffle(allt); h=len(A)
    nulls_stem=[]; nulls_suf=[]
    for _ in range(10):
        random.shuffle(allt); X=allt[:h]; Y=allt[h:h+len(B)]
        sX,pX,fX=inv(X); sY,pY,fY=inv(Y)
        nulls_stem.append(jac(sX,sY)); nulls_suf.append(jac(fX,fY))
    nsm=statistics.mean(nulls_stem); nss=statistics.mean(nulls_suf)
    print(f"\nНУЛЬ (случайное деление корпуса пополам):")
    print(f"  основы Jaccard={nsm:.3f} | суффиксы Jaccard={nss:.3f}")
    print(f"\nИнтерпретация:")
    print(f"  основы A/B {jac(sA,sB):.3f} vs нуль {nsm:.3f} — "
          f"{'делят как один язык' if jac(sA,sB)>nsm*0.7 else 'ОСНОВЫ РАЗНЫЕ (не один лексикон)'}")
    print(f"  суффиксы A/B {jac(fA,fB):.3f} vs нуль {nss:.3f} — "
          f"{'общая грамматика' if jac(fA,fB)>nss*0.7 else 'разные аффикс-системы'}")

    # 3) B = A + систематический аффикс?
    Aset=set(A)
    hits=collections.Counter(); nB=0
    for w in set(B):
        nB+=1
        # снять частые B-префиксы/суффиксы, проверить остаток в A
        for pre in ['qok','qot','qo','ok','ot','q']:
            if w.startswith(pre) and w[len(pre):] in Aset: hits[f'−{pre}']+=1; break
        for suf in ['edy','eedy','dy','y']:
            if w.endswith(suf) and w[:len(w)-len(suf)] in Aset: hits[f'−{suf}']+=1
    print(f"\n3) B-типы, сводимые к A-слову снятием фикс. аффикса (из {nB} B-типов):")
    print("  ", dict(hits.most_common(8)))

if __name__=='__main__':
    main()
