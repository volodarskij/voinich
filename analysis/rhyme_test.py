# -*- coding: utf-8 -*-
"""
ИДЕЯ ПАНЕЛИ (лингвист, Л4): ФОРМУЛЬНОСТЬ/МЕТРИКА вместо грамматики.
Жанр (заговоры/литании, ср. f116v) предсказывает РИФМОВКУ: последние слова соседних
строк должны совпадать суффиксом чаще случайного. Если да — LAAFU/hapax/слабый порядок
слов объясняются МЕТРИЧЕСКИМ текстом, и приоритет атаки меняется.

Тест: P(совпадение суффикса | последние слова соседних строк ОДНОЙ страницы)
 vs нуль = перестановка порядка строк внутри страницы (сохраняет страничный лексикон).
Дополнительно: рифма через одну строку (схема abab), и контроль — ПЕРВЫЕ слова строк
(там LAAFU, но рифмы быть не должно).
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

def load():
    d=json.load(open(CORPUS,encoding='utf-8'))
    pages=collections.OrderedDict()
    for ln in d['lines']:
        ws=[w for w in ln['words'] if w and all(c in EVA for c in w)]
        if ws: pages.setdefault(ln['folio'],[]).append(ws)
    return pages

def suf(w):
    s=seg(w)[2]
    return s if s else (w[-2:] if len(w)>=2 else w)

def rhyme_rate(pages, pos, lag):
    """pos: -1 последние слова, 0 первые; lag: 1 соседние, 2 через одну"""
    hits=0; tot=0
    for fo,lines in pages.items():
        col=[ws[pos] for ws in lines]
        for i in range(len(col)-lag):
            tot+=1
            if suf(col[i])==suf(col[i+lag]): hits+=1
    return hits/tot if tot else 0

def null_rate(pages, pos, lag, n=300):
    rates=[]
    rng=random.Random(7)
    for _ in range(n):
        hits=0; tot=0
        for fo,lines in pages.items():
            col=[ws[pos] for ws in lines]
            rng.shuffle(col)
            for i in range(len(col)-lag):
                tot+=1
                if suf(col[i])==suf(col[i+lag]): hits+=1
        rates.append(hits/tot if tot else 0)
    return statistics.mean(rates), statistics.pstdev(rates)

def main():
    pages=load()
    print("Рифмовка (совпадение суффикса) в столбцах строк, нуль=перестановка строк страницы:\n")
    for name,pos in (("ПОСЛЕДНИЕ слова строк",-1),("ПЕРВЫЕ слова строк (контроль)",0)):
        for lag,lab in ((1,"соседние (aa)"),(2,"через одну (abab)")):
            r=rhyme_rate(pages,pos,lag)
            nm,nsd=null_rate(pages,pos,lag)
            z=(r-nm)/nsd if nsd else 0
            print(f"  {name:30s} {lab:18s} реал={r:.4f} нуль={nm:.4f}±{nsd:.4f} z={z:+.2f}")
    print("\nВердикт Л4: рифмовка есть, если z(последние,lag1 или lag2) > 4 и КОНТРАСТ с первыми.")

if __name__=='__main__':
    main()
