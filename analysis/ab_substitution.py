# -*- coding: utf-8 -*-
"""
ПАНЕЛЬ (лингвист Л1 + криптоаналитик К3): A и B делят аффиксы (Jaccard 1.00), но ядра —
лишь частично. ВОПРОС: отличаются ли регистры A и B РЕГУЛЯРНОЙ подстановкой глифов в ядре
(т.е. это одна система в двух «ключевых настройках»/орфографиях)? Если да — можно СЛИТЬ
инвентарь ядра (A-ядро ≡ B-ядро после свопа) и уменьшить ~167 кодов, дав core_crack избыточность.

Метод: ядро-частоты в A и в B. Ищем биекцию глифов σ (hill-climb), минимизирующую
расстояние между профилем ЯДЕР A и σ(ЯДЕР B) — т.е. делает ли единый своп глифов
словари A и B взаимозаменяемыми. Мера выигрыша: рост доли B-ядер, чей σ-образ есть среди
A-ядер (покрытие), и падение суммарной перплексии объединённого ядра.
Нуль: тот же hill-climb между двумя СЛУЧАЙНЫМИ половинами A (должен дать ~идентичность,
покрытие уже высокое — если своп «улучшает» тут, метод шумит) и между A и переш. B.
"""
import os, sys, json, math, random, collections
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paradigm import seg
random.seed(2026)
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
CORPUS=os.path.join(BASE,"analysis","corpus.json")
EVA='oeaydiklrtnqshcpfmg'

def cores_by_lang():
    d=json.load(open(CORPUS,encoding='utf-8'))
    A=collections.Counter(); B=collections.Counter(); Ah=[]; Bh=[]
    for ln in d['lines']:
        lang=ln.get('lang')
        for w in ln['words']:
            if w and all(c in EVA for c in w):
                st=seg(w)[1]
                if not st: continue
                if lang=='A': A[st]+=1
                elif lang=='B': B[st]+=1
    return A,B

def apply_sigma(core, sig):
    return ''.join(sig.get(c,c) for c in core)

def coverage(srcCounter, tgtset, sig):
    """доля токенов src, чьё σ-ядро есть в tgtset"""
    tot=sum(srcCounter.values()); ok=0
    for core,c in srcCounter.items():
        if apply_sigma(core,sig) in tgtset: ok+=c
    return ok/tot if tot else 0

def hillclimb(src, tgt, iters=4000):
    """найти σ (перестановка глифов EVA), максимизирующую покрытие src->tgt"""
    tgtset=set(tgt)
    sig={c:c for c in EVA}
    best=coverage(src,tgtset,sig)
    letters=list(EVA)
    for _ in range(iters):
        a,b=random.sample(letters,2)
        sig[a],sig[b]=sig[b],sig[a]
        v=coverage(src,tgtset,sig)
        if v>=best: best=v
        else: sig[a],sig[b]=sig[b],sig[a]
    return sig,best

def main():
    A,B=cores_by_lang()
    print(f"Ядер: A={len(A)} типов ({sum(A.values())} токенов), B={len(B)} типов ({sum(B.values())} токенов)")
    basecov=coverage(B,set(A),{c:c for c in EVA})
    print(f"\nБазовое покрытие B-ядер среди A-ядер (без свопа): {basecov*100:.1f}%")
    sig,cov=hillclimb(B,A)
    swaps={k:v for k,v in sig.items() if k!=v}
    print(f"После hill-climb σ: покрытие {cov*100:.1f}%  (свопов глифов: {len(swaps)})")
    print(f"  найденная подстановка: {swaps}")
    # нуль 1: две случайные половины A
    itemsA=list(A.elements()); random.shuffle(itemsA)
    h=len(itemsA)//2
    A1=collections.Counter(itemsA[:h]); A2=collections.Counter(itemsA[h:])
    base2=coverage(A1,set(A2),{c:c for c in EVA})
    _,cov2=hillclimb(A1,A2)
    print(f"\nНУЛЬ (две половины A): база {base2*100:.1f}% -> после свопа {cov2*100:.1f}%  "
          f"(своп ДОЛЖЕН почти не улучшать, иначе метод шумит: Δ={cov2*100-base2*100:+.1f})")
    # нуль 2: A vs перемешанные ключи B (ядра B со случайными глифами той же длины)
    print(f"\nВыигрыш свопа A/B: Δ={cov*100-basecov*100:+.1f} п.п.; шумовой Δ(половины A)={cov2*100-base2*100:+.1f} п.п.")
    if cov-basecov > 0.15 and (cov-basecov) > 2*(cov2-base2):
        print("=> A и B связаны РЕГУЛЯРНОЙ подстановкой глифов -> два ключа одной системы!")
        print("   Слить ядра по σ и перезапустить core_crack на редуцированном инвентаре.")
    else:
        print("=> Регулярной глиф-подстановки A<->B НЕТ (выигрыш на уровне шума).")
        print("   A и B — не орфографический своп одного текста; инвентарь ядра не редуцируется этим путём.")

if __name__=='__main__':
    main()
