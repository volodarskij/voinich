# -*- coding: utf-8 -*-
"""
ОСТАТОЧНЫЙ РЕЕСТР (не сделано): РАЗРЕЖЕННЫЙ НУЛЬ-ШИФР. Гипотеза: осмысленное сообщение
несёт лишь РАЗРЕЖЕННЫЙ субпоток (напр. первое слово каждого абзаца/строки, или каждое
k-е слово), а основная масса текста — маскировка/заполнитель. Классический null cipher.
Если так, субпоток должен быть СТАТИСТИЧЕСКИ ИНЫМ (языкоподобнее / решаемее), чем фон.

Тесты по кандидат-субпотокам:
 - первые слова строк, первые слова абзацев, последние слова строк,
 - каждое k-е слово (k=2..6) в глобальном потоке,
 - «галлюс-инициальные» слова (со знаком-виселицей — маркер?).
Мера языкоподобия субпотока: h2 (условная энтропия), TT, доля повторов; сравнение
с равновеликими случайными выборками фона. Если субпоток РЕЗКО отличается (ниже h2,
структурнее) — это кандидат-канал, атаковать его подстановкой. Иначе — маскировки нет.
"""
import os, sys, json, math, random, collections, statistics
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
random.seed(2026)
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
CORPUS=os.path.join(BASE,"analysis","corpus.json")
EVA=set('oeaydiklrtnqshcpfmg')

def load():
    d=json.load(open(CORPUS,encoding='utf-8'))
    lines=[]
    for ln in d['lines']:
        ws=[w for w in ln['words'] if w and all(c in EVA for c in w)]
        if ws: lines.append((ln['folio'],ws))
    return lines

def h2(seq):
    bi=collections.Counter(zip(seq,seq[1:])); uni=collections.Counter(seq[:-1]); m=sum(bi.values())
    return -sum((c/m)*math.log2(c/uni[a]) for (a,b),c in bi.items()) if m else 0
def stats(seq):
    f=collections.Counter(seq)
    tt=len(f)/len(seq) if seq else 0
    return h2(seq), tt

def bg_null(allwords, n, reps=200):
    hs=[]; ts=[]
    for _ in range(reps):
        s=random.sample(allwords,n) if n<=len(allwords) else allwords
        h,t=stats(s); hs.append(h); ts.append(t)
    return statistics.mean(hs),statistics.pstdev(hs),statistics.mean(ts),statistics.pstdev(ts)

def main():
    lines=load()
    allwords=[w for _,ws in lines for w in ws]
    print(f"Всего слов: {len(allwords)}\n")
    print("Субпоток                     n     h2     (фон h2)       TT    (фон TT)   вердикт")
    subs={}
    subs["первые слова строк"]=[ws[0] for _,ws in lines]
    subs["последние слова строк"]=[ws[-1] for _,ws in lines]
    subs["вторые слова строк"]=[ws[1] for _,ws in lines if len(ws)>1]
    for k in (2,3,4,5):
        subs[f"каждое {k}-е слово"]=allwords[::k]
    for name,seq in subs.items():
        h,t=stats(seq)
        mh,sh,mt,st=bg_null(allwords,len(seq))
        zh=(h-mh)/sh if sh else 0; zt=(t-mt)/st if st else 0
        flag=""
        if zh<-4: flag=" <== РЕЗКО ниже h2 (структурнее фона!)"
        print(f"  {name:26s} {len(seq):5d}  {h:.3f}  ({mh:.3f}±{sh:.3f} z={zh:+.1f})  {t:.3f} (z={zt:+.1f}){flag}")
    print("\nВердикт: разреженный канал есть, если какой-то субпоток РЕЗКО структурнее фона (z_h2<-4)")
    print("сверх ожидаемого от LAAFU (первые/последние слова смещены позиционно — это не 'сообщение').")
    print("Если все субпотоки ≈ фон (или отличие только у первых/последних = LAAFU) — маскировки нет.")

if __name__=='__main__':
    main()
