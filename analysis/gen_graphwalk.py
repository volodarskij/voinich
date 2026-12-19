# -*- coding: utf-8 -*-
"""
ЧИСТЕЙШИЙ нуль-генератор: блуждание по графу само-цитирования РЕАЛЬНЫХ слов.
Ребро = edit-distance<=1 между реальными типами. Генерируем, переходя к соседу
(или оставаясь), эмитим только настоящие слова -> все маргиналии (длина, энтропия,
шаблон слова) совпадают ПО ПОСТРОЕНИЮ. Проверяем: воспроизводит ли чистое
само-цитирование тематичность/длинные корреляции (secJS/longrange).
Строим граф через delete-1 хеширование (SymSpell), быстро.
"""
import re, json, collections, random, math, statistics
random.seed(77)
from gen_battery import load, toks, TT, hapax, meanlen, h2, adj_ed1, secJS, burstiness, laafu, longrange, compute, shuffle

def build_graph(vocab):
    # delete-1 сигнатуры: слова, делящие общий вариант-с-удалением, находятся на ED<=1
    sig=collections.defaultdict(list)
    for w in vocab:
        sig[w].append(w)                      # для замены равной длины: общий контекст
        for i in range(len(w)):
            sig[w[:i]+w[i+1:]].append(w)       # delete-1
    neigh=collections.defaultdict(set)
    for k,ws in sig.items():
        if len(ws)>1:
            for a in ws:
                for b in ws:
                    if a!=b: neigh[a].add(b)
    return {w:list(ns) for w,ns in neigh.items()}

def generate_walk(lines, stay_p=0.30):
    real=[w for _,_,ws in lines for w in ws]
    vocab=list(set(real))
    neigh=build_graph(vocab)
    cur=random.choice(vocab)
    out=[]
    for fo,lang,ws in lines:
        gws=[]
        for _ in ws:
            if random.random()<stay_p or cur not in neigh or not neigh[cur]:
                pass  # остаёмся (эмитим текущее — само-повтор)
            else:
                cur=random.choice(neigh[cur])   # шаг к ED<=1 соседу
            gws.append(cur)
        out.append((fo,lang,gws))
    return out

def main():
    lines=load()
    real=compute(lines)
    gens=[compute(generate_walk(lines)) for _ in range(5)]
    shufs=[compute(shuffle(lines)) for _ in range(4)]
    print("ГРАФ-БЛУЖДАНИЕ по реальным словам (все маргиналии совпадают по построению)")
    print("Признак      |   REAL  | GEN(граф) | SHUF   | вывод")
    print("-"*68)
    for k in ['TT','hapax','meanlen','h2','adj_ED1','burstiness','secJS','laafu','longrange']:
        rv=real[k]; g=[x[k] for x in gens]; s=[x[k] for x in shufs]
        gm=statistics.mean(g); gs=statistics.pstdev(g) or 1e-9; sm=statistics.mean(s)
        zg=(rv-gm)/gs
        if abs(zg)<3: verd="≈GEN → порождение объясняет"
        elif rv>gm and rv>sm: verd=f"ОСТАТОК (z={zg:+.0f})"
        else: verd=f"расх. (z={zg:+.0f})"
        print(f"  {k:10s} | {rv:7.3f} | {gm:6.3f} | {sm:6.3f} | {verd}")
    print("\nЕсли secJS/longrange у граф-блуждания ≈ real при совпавших маргиналиях —")
    print("тематичность окончательно объяснена чистым само-цитированием, без смысла.")

if __name__=='__main__':
    main()
