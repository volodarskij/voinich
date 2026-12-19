# -*- coding: utf-8 -*-
"""
ПОСЛЕДНИЙ ХВОСТ направления: воспроизводится ли LAAFU чисто механически?
Генератор с ПРАВИЛОМ ПОЗИЦИИ: слово в позиции (начало/середина/конец строки) берётся
из реального позиционного набора слов той же позиции, с локальным само-цитированием
внутри набора. Никакого смысла — только позиционная привычка писца + копирование.
Если LAAFU воспроизводится => последний остаток тоже НЕ про смысл.
"""
import json, collections, random, statistics
random.seed(9)
from gen_battery import load, compute, shuffle

def pos_class(i, n):
    if i==0: return 'first'
    if i==n-1: return 'last'
    return 'mid'

def generate_layout(lines, stay_p=0.5):
    # реальные наборы слов по позиции в строке
    bags={'first':[], 'mid':[], 'last':[]}
    for fo,lang,ws in lines:
        n=len(ws)
        for i,w in enumerate(ws):
            bags[pos_class(i,n)].append(w)
    cur={'first':random.choice(bags['first']),'mid':random.choice(bags['mid']),
         'last':random.choice(bags['last'])}
    out=[]
    for fo,lang,ws in lines:
        n=len(ws); gws=[]
        for i in range(n):
            pc=pos_class(i,n)
            if random.random()<stay_p:
                w=cur[pc]                      # само-повтор в этой позиции
            else:
                w=random.choice(bags[pc]); cur[pc]=w   # новый из позиционного набора
            gws.append(w)
        out.append((fo,lang,gws))
    return out

def main():
    lines=load()
    real=compute(lines)
    gens=[compute(generate_layout(lines)) for _ in range(5)]
    shufs=[compute(shuffle(lines)) for _ in range(4)]
    print("ГЕНЕРАТОР С ПРАВИЛОМ ПОЗИЦИИ (позиционные наборы + само-цитирование)")
    print("Признак      |   REAL  | GEN(layout) | SHUF   | вывод")
    print("-"*66)
    for k in ['TT','hapax','meanlen','h2','secJS','burstiness','longrange','laafu']:
        rv=real[k]; g=[x[k] for x in gens]; s=[x[k] for x in shufs]
        gm=statistics.mean(g); gs=statistics.pstdev(g) or 1e-9; sm=statistics.mean(s)
        zg=(rv-gm)/gs
        verd="≈GEN → механически объяснено" if abs(zg)<3 else (f"ОСТАТОК z={zg:+.0f}" if rv>gm and rv>sm else f"расх z={zg:+.0f}")
        star=" <<< LAAFU" if k=='laafu' else ""
        print(f"  {k:10s} | {rv:7.3f} | {gm:7.3f} | {sm:6.3f} | {verd}{star}")
    print("\nЕсли laafu теперь ≈GEN — последний остаток воспроизведён механически,")
    print("и НИ ОДНА структурная черта Войнича не требует смысла. Направление исчерпано.")

if __name__=='__main__':
    main()
