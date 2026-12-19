# -*- coding: utf-8 -*-
"""
Гипотеза De Balneis Puteolanis: балнеологический раздел (f75-84) = ПРОЦЕДУРНЫЙ/стадийный
текст (последовательность ванн/стадий лечения). Тогда метки нимф должны ПОВТОРЯТЬ термины-
стадии (меньше hapax, больше структуры), в отличие от labelese-меток (гербарий/звёзды: 80% hapax).

Тест: TT и hapax-доля меток балнео (Ln,Lt) vs зодиак (Lz) vs общий labelese. Плюс: есть ли
повторяющиеся термины у нимф (кандидаты в «стадии»). Нуль — ожидаемая доля hapax при том же n.
"""
import os, sys, json, collections
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
LABELS=os.path.join(BASE,"analysis","labels.json")
EVA=set('oeaydiklrtnqshcpfmg')
def stats(name, words):
    words=[w for w in words if all(c in EVA for c in w)]
    if not words: print(f"{name}: пусто"); return
    c=collections.Counter(words); n=len(words); v=len(c)
    hapax=sum(1 for x in c.values() if x==1)/v
    tt=v/n
    top=c.most_common(6)
    print(f"{name:14s} n={n:4d} типов={v:4d} TT={tt:.2f} hapax={hapax:.2f}  топ-повторы: {[(w,k) for w,k in top if k>1][:5]}")
def main():
    d=json.load(open(LABELS,encoding='utf-8'))
    print("Метки по разделам: повторяемость (процедурный текст => МЕНЬШЕ hapax, повторы-стадии)\n")
    balneo=[it['w'] for cls in ('Ln','Lt') for it in d.get(cls,[])]
    stats("балнео Ln+Lt", balneo)
    stats("зодиак Lz", [it['w'] for it in d.get('Lz',[])])
    stats("фарма Lf+Lc", [it['w'] for cls in ('Lf','Lc') for it in d.get(cls,[])])
    stats("круговой Cc", [it['w'] for it in d.get('Cc',[])])
    print("\nВердикт: если балнео-метки РЕЗКО менее hapax и имеют повторяющиеся термины-стадии,")
    print("совместимо с процедурным De-Balneis-текстом. Если hapax как везде (~0.7-0.9) — тот же labelese,")
    print("процедурной структуры нет, De-Balneis-якорь не подтверждается изнутри.")

if __name__=='__main__':
    main()
