# -*- coding: utf-8 -*-
"""
ВЗЛОМ ядра-номенклатора. Модель: слово = префикс·ЯДРО·суффикс; внешние слоты = грамматика/
позиция (уже 'вскрыты' как не-контент), ЯДРО = кодовая книга ~167 значений = содержание.
Атака: поток ЯДЕР (по одному на слово) — это последовательность контент-единиц. Ищем
отображение ядро-код -> СЛОВО языка, максимизируя word-биграммную правдоподобность.
ЗАЩИТА ОТ ЛОЖНОГО ХИТА: held-out. Настоящий ключ обобщается (held-out скор ~ self языка);
переобучение (10.9%-ловушка) — рушится на held-out. Языки: окситанский, латынь, итальянский.
"""
import os, sys, json, math, random, collections, re, unicodedata
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paradigm import seg
random.seed(2025)
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
SCR=r"C:\Users\vover\AppData\Local\Temp\claude\C--Users-vover-OneDrive-----------antigravity-voinich\07ae6b70-4379-4e66-aacc-569de3081bd5\scratchpad"

def core_stream():
    d=json.load(open(os.path.join(BASE,'analysis','corpus.json'),encoding='utf-8'))
    cores=[]
    for ln in d['lines']:
        for w in ln['words']:
            if '?' in w or '*' in w: continue
            p,st,sf=seg(w)
            cores.append(st if st else '_'+p+sf)  # пустое ядро -> метка по обёртке
    return cores

def lang_words(name):
    if name=='occitan':
        t=open(os.path.join(SCR,'occitan_clean.txt'),encoding='utf-8').read()
        return t.split()
    raw=open(os.path.join(BASE,'data','ref',name+'.txt'),encoding='utf-8',errors='ignore').read()
    t=unicodedata.normalize('NFKD',raw.lower()); t=''.join(c for c in t if not unicodedata.combining(c))
    return [w for w in re.findall(r'[a-z]+',t) if w]

def bigram_lm(words):
    uni=collections.Counter(words); bi=collections.Counter(zip(words,words[1:]))
    V=len(uni); N=len(words)
    def lp(a,b):  # log P(b|a) add-1
        return math.log((bi.get((a,b),0)+1)/(uni.get(a,0)+V))
    return lp, uni, V

def main():
    cores=core_stream()
    # частые ядро-коды (мишень номенклатора)
    fr=collections.Counter(cores)
    top=[c for c,n in fr.most_common(120) if n>=20]
    print(f"Ядро-потока: {len(cores)} | частых ядро-кодов (мишень): {len(top)}")
    # позиции каждого частого кода
    idx=[i for i,c in enumerate(cores) if c in set(top)]
    # train/held-out по позициям
    split=int(len(cores)*0.7)
    print("Языки: окситанский, латынь, итальянский. Скор = ср. log P(b|a) биграмм декода.\n")
    print(f"{'язык':10s} | {'self(язык)':>10} | {'СЛУЧАЙН.карта':>13} | {'train':>8} | {'HELD-OUT':>9} | вывод")
    print("-"*74)
    for name in ['occitan','latin','italian']:
        lw=lang_words(name)
        lp,uni,V=bigram_lm(lw)
        self_sc=sum(lp(a,b) for a,b in zip(lw[2000:5000],lw[2001:5001]))/3000
        topw=[w for w,_ in collections.Counter(lw).most_common(len(top))]
        # инициализация: по рангу частоты
        mp={c:topw[i] for i,c in enumerate(top)}
        rng=random.Random(1)
        def decode(seq): return [mp.get(c) for c in seq if c in mp]
        def score(a,b_seq):
            dec=decode(cores[a:b_seq]); s=0;n=0
            for x,y in zip(dec,dec[1:]):
                if x and y: s+=lp(x,y);n+=1
            return s/n if n else -99
        rand_sc=score(0,split)
        # hill-climb на train (перестановки значений карты)
        cur=score(0,split); pool=list(mp.keys())
        for it in range(4000):
            a,b=rng.sample(pool,2)
            mp[a],mp[b]=mp[b],mp[a]
            ns=score(0,split)
            if ns>cur: cur=ns
            else: mp[a],mp[b]=mp[b],mp[a]
        held=score(split,len(cores))
        verdict="ВЗЛОМ?" if held>self_sc-0.7 else ("переобуч." if cur>held+0.4 else "нет сигнала")
        print(f"{name:10s} | {self_sc:10.2f} | {rand_sc:13.2f} | {cur:8.2f} | {held:9.2f} | {verdict}")
    print("\nЧТЕНИЕ: если HELD-OUT подходит к self языка (в 0.7) — ключ обобщается = ВЗЛОМ.")
    print("Если train >> held-out — переобучение (ложный хит, как 10.9%-ловушка). Если всё ~случайно —")
    print("ядро не отображается на язык словами (номенклатор произволен / не тот язык).")

if __name__=='__main__':
    main()
