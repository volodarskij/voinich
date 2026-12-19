# -*- coding: utf-8 -*-
"""
ПАНЕЛЬ (лингвист Л2): ЯДРА как ЧИСЛА/календарные единицы, а не слова.
Числовой код в списках даёт РАВНОМЕРНОЕ распределение (все значения ~равновероятны),
а не ципфово. Плюс числа в рецептах/списках дают короткий закрытый набор.

Тесты:
 (1) распределение ядер в ПОЗИЦИЯХ-СПИСКАХ (метки labels.json: звёздные/аптечные/зодиак)
     против ядер в бегущем тексте. Мера равномерности: нормир. энтропия H/Hmax топ-набора.
     Числа -> H/Hmax ближе к 1 (плоско); слова -> ципф (H/Hmax ниже).
 (2) есть ли КРАТНОСТИ 12/24/28/30/36 в числе РАЗЛИЧНЫХ ядер меточных наборов.
 (3) ординальность: в звёздных абзацах (по одному «числу» на строку?) — монотонный ли
     дрейф ядра-значения? (грубо: растёт ли средний ранг ядра по ходу списка)
Нуль: случайная выборка ядер того же размера из бегущего текста.
Успех: меточные ядра ЗАМЕТНО равномернее бегущих -> подмножество-числительные -> частичный crib.
"""
import os, sys, json, math, random, collections
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paradigm import seg
random.seed(2026)
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
CORPUS=os.path.join(BASE,"analysis","corpus.json")
LABELS=os.path.join(BASE,"analysis","labels.json")
EVA=set('oeaydiklrtnqshcpfmg')

def norm_entropy(counter):
    n=sum(counter.values());
    if n<=1 or len(counter)<=1: return 0
    H=-sum((c/n)*math.log2(c/n) for c in counter.values())
    return H/math.log2(len(counter))

def running_cores():
    d=json.load(open(CORPUS,encoding='utf-8'))
    return [seg(w)[1] for ln in d['lines'] for w in ln['words']
            if w and all(c in EVA for c in w) and seg(w)[1]]

def main():
    labels=json.load(open(LABELS,encoding='utf-8'))
    run=running_cores()
    runC=collections.Counter(run)
    print(f"Бегущий текст: {len(run)} ядро-токенов, {len(runC)} типов, H/Hmax={norm_entropy(runC):.3f}\n")
    print("Метки по классам (L*=labels, R*=?): равномерность ядер vs случайная выборка из текста")
    print(f"{'класс':6s} {'n':>4s} {'типов':>6s} {'H/Hmax':>7s} {'нуль H/Hmax':>18s}")
    for cls,items in labels.items():
        cores=[seg(it['w'])[1] for it in items if all(c in EVA for c in it['w']) and seg(it['w'])[1]]
        if len(cores)<8: continue
        C=collections.Counter(cores); he=norm_entropy(C)
        # нуль: случайные выборки того же размера из бегущего текста
        nulls=[]
        for _ in range(300):
            samp=collections.Counter(random.sample(run, len(cores)) if len(cores)<=len(run) else run)
            nulls.append(norm_entropy(samp))
        import statistics
        nm=statistics.mean(nulls); nsd=statistics.pstdev(nulls) or 1e-9
        z=(he-nm)/nsd
        flag=" <== равномернее (числа?)" if z>3 else ""
        print(f"{cls:6s} {len(cores):4d} {len(C):6d} {he:7.3f}   {nm:.3f}±{nsd:.3f}  z={z:+.1f}{flag}")
    print("\nКратности циклов в числе РАЗЛИЧНЫХ ядер меточных наборов:")
    for cls,items in labels.items():
        cores=set(seg(it['w'])[1] for it in items if all(c in EVA for c in it['w']) and seg(it['w'])[1])
        k=len(cores)
        near=[c for c in (12,24,28,30,36) if abs(k-c)<=1]
        if near: print(f"  {cls}: {k} различных ядер — близко к циклу {near}")
    print("\nВердикт Л2: если какой-то меточный класс ЗАМЕТНО равномернее текста (z>3) и/или число")
    print("различных ядер кратно календарному циклу — кандидат в числительные (частичный crib).")
    print("Если все меточные наборы ципфовы как текст — ядра НЕ числа, это те же обобщённые термины.")

if __name__=='__main__':
    main()
