# -*- coding: utf-8 -*-
"""
К1-финал: канал длин пережил оба контроля (сред.+без ED1: z=+18.3 >> латынь +11).
РЕШАЮЩИЙ вопрос: это ОТДЕЛЬНЫЙ скрытый канал или просто грамматика (колёса), выраженная
через длину? Два теста:

A) ПРЕДСКАЗУЕМОСТЬ длины из видимых колёс. Если длина слова однозначно задаётся его
   (префикс,суффикс) — «канал длин» = проекция грамматики, не новая информация.
   Мера: H(len) vs H(len | prefix,suffix). Условная доля объяснённой энтропии.
   Плюс: остаётся ли MI(len_i;len_{i+1}) ПОСЛЕ регрессии длины на колёса? (остаток длины)

B) СИНТАКСИС длины vs ЛЕКСИКА длины. Если длины несут отдельный код, поток
   ОСТАТКОВ длины (факт − предсказание по колёсам) должен сам иметь MI между соседями.
   Нуль — шафл остатков внутри строки.

Итог:
 - если len почти детерминирована колёсами И остаток длины не автокоррелирует => канал
   длин = грамматика, отдельного смысла нет (закрывает К1);
 - если остаток длины несёт MI сверх нуля => есть слой поверх грамматики (открывает атаку).
"""
import os, sys, json, math, random, collections, statistics
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paradigm import seg
random.seed(2026)
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
CORPUS=os.path.join(BASE,"analysis","corpus.json")
EVA=set('oeaydiklrtnqshcpfmg')
MULTI=sorted(['cth','ckh','cph','cfh','ch','sh','aiin','aiir','ain','air','iin','iir','in','eee','ee'],key=len,reverse=True)
def utok(w):
    out=[];i=0
    while i<len(w):
        for m in MULTI:
            if w.startswith(m,i): out.append(m);i+=len(m);break
        else: out.append(w[i]);i+=1
    return out

def load():
    d=json.load(open(CORPUS,encoding='utf-8'))
    return [[w for w in ln['words'] if w and all(c in EVA for c in w)]
            for ln in d['lines'] if len(ln['words'])>=4]

def H(counter):
    n=sum(counter.values())
    return -sum((c/n)*math.log2(c/n) for c in counter.values()) if n else 0

def cond_H(pairs):
    """H(y|x) по списку (x,y)"""
    byx=collections.defaultdict(collections.Counter)
    for x,y in pairs: byx[x][y]+=1
    n=len(pairs); h=0
    for x,cnt in byx.items():
        nx=sum(cnt.values()); h+=(nx/n)*H(cnt)
    return h

def mi_pairs(pairs):
    n=len(pairs)
    if n<50: return float('nan')
    px=collections.Counter(a for a,b in pairs); py=collections.Counter(b for a,b in pairs)
    pxy=collections.Counter(pairs)
    return sum((c/n)*math.log2((c/n)/((px[a]/n)*(py[b]/n))) for (a,b),c in pxy.items())

def main():
    lines=load()
    words=[w for ln in lines for w in ln]
    L=[len(utok(w)) for w in words]
    wheels=[]
    for w in words:
        p,st,s=seg(w); wheels.append((p,s))
    Hlen=H(collections.Counter(L))
    Hlen_g=cond_H(list(zip(wheels,L)))
    print("A) Предсказуемость длины из колёс (префикс,суффикс):")
    print(f"   H(len)={Hlen:.3f} бит,  H(len | колёса)={Hlen_g:.3f} бит")
    print(f"   объяснено колёсами: {(1-Hlen_g/Hlen)*100:.1f}% энтропии длины")
    # ядро тоже (полная сегментация)
    core=[seg(w)[1] for w in words]
    Hlen_core=cond_H(list(zip(core,L)))
    print(f"   H(len | ЯДРО)={Hlen_core:.3f} => ядро объясняет {(1-Hlen_core/Hlen)*100:.1f}% (ядро ~ длина ядра, ожид. высоко)")

    print("\nB) Автокорреляция ОСТАТКА длины (длина минус ожидание по колёсам):")
    exp=collections.defaultdict(list)
    for wl,l in zip(wheels,L): exp[wl].append(l)
    expmean={k:statistics.mean(v) for k,v in exp.items()}
    # поток остатков по строкам (округлён до целого для дискретной MI)
    res_lines=[]
    idx=0
    for ln in lines:
        row=[]
        for w in ln:
            r=round(len(utok(w))-expmean[seg(w)[0],seg(w)[2]])
            row.append(max(-3,min(3,r)))
        res_lines.append(row);
    respairs=[(a,b) for row in res_lines for a,b in zip(row,row[1:])]
    mi_res=mi_pairs(respairs)
    nulls=[]
    for _ in range(30):
        sh=[]
        for row in res_lines:
            r2=list(row); random.shuffle(r2); sh.append(r2)
        nulls.append(mi_pairs([(a,b) for row in sh for a,b in zip(row,row[1:])]))
    nm=statistics.mean(nulls); nsd=statistics.pstdev(nulls) or 1e-9
    print(f"   MI(остаток_i;остаток_i+1)={mi_res:.4f}  нуль={nm:.4f}±{nsd:.4f}  z={(mi_res-nm)/nsd:+.1f}")
    print("\nВердикт:")
    print(" - если колёса объясняют ~всю H(len) И z(остаток)~0 => канал длин = грамматика (К1 закрыт).")
    print(" - если z(остаток) заметно >0 => последовательный слой поверх грамматики (лид жив).")

if __name__=='__main__':
    main()
