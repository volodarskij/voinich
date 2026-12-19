# -*- coding: utf-8 -*-
"""
ВНЕШНИЕ ДАННЫЕ (Davis 2020, Table 1): разметка 5 ПИСЦОВ по фолио — независимая от текста
переменная, которой у нас не было. Критический вопрос: система Войнича определяется ПИСЦОМ
(тогда «колёса»/ядра = орфография/идиолект руки, артефакт письма) или инвариантна к писцу
(тогда это единая система/шифр поверх писцов)?

Тесты:
 (1) насколько профиль ядер/аффиксов различает ПИСЦОВ (JS-дивергенция между писцами) vs
     различает A/B (Currier). Если писец ≈ A/B — «язык Каррье» это просто рука.
 (2) внутри ОДНОГО писца S1 (много фолио, диалект A) — стабильны ли колёса? (baseline)
 (3) S2/S3/S4/S5 (все диалект B) — различаются ли между собой сильнее, чем случайные
     половины одного писца? Если S2..S5 взаимозаменяемы — B = один почерк-регистр.
Вывод: локализует, где кончается «одна система» и меняется параметр (рука vs шифр-настройка).
"""
import os, sys, json, math, collections, random, statistics
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paradigm import seg
random.seed(2026)
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
CORPUS=os.path.join(BASE,"analysis","corpus.json")
EVA=set('oeaydiklrtnqshcpfmg')

# Davis 2020 Table 1: folio -> scribe. Кодируем по диапазонам + исключения.
def scribe_of(folio):
    m=folio[1:]
    num=int(''.join(c for c in m if c.isdigit()))
    # исключения-бифолио (по отчёту)
    exc={26:2,31:2,33:2,34:2,39:2,40:2,41:5,43:2,46:2,48:5,50:2,55:2,58:3,65:3,66:5,95:3,96:3}
    if num in exc: return f"S{exc[num]}"
    if 1<=num<=24: return "S1"
    if 25<=num<=32: return "S1"
    if 33<=num<=40: return "S2"   # база Q5 (искл. выше)
    if 41<=num<=48: return "S1"
    if 49<=num<=56: return "S1"
    if num==57: return "S1"
    if 67<=num<=73: return "S4"   # зодиак/астро
    if 75<=num<=84: return "S2"   # балнеология
    if 85<=num<=86: return "S2"
    if 87<=num<=90: return "S1"
    if 94:
        pass
    if num in (94,97): return "S1"
    if 103<=num<=116: return "S1" # starred paragraphs
    return "S1"

def load():
    d=json.load(open(CORPUS,encoding='utf-8'))
    by_scribe=collections.defaultdict(lambda: {'pre':collections.Counter(),'core':collections.Counter(),'suf':collections.Counter()})
    by_lang=collections.defaultdict(lambda: {'pre':collections.Counter(),'core':collections.Counter(),'suf':collections.Counter()})
    for ln in d['lines']:
        sc=scribe_of(ln['folio']); lang=ln.get('lang')
        for w in ln['words']:
            if w and all(c in EVA for c in w):
                p,st,s=seg(w)
                if st:
                    by_scribe[sc]['pre'][p]+=1; by_scribe[sc]['core'][st]+=1; by_scribe[sc]['suf'][s]+=1
                    by_lang[lang]['pre'][p]+=1; by_lang[lang]['core'][st]+=1; by_lang[lang]['suf'][s]+=1
    return by_scribe, by_lang

def js(p,q):
    keys=set(p)|set(q); sp=sum(p.values()) or 1; sq=sum(q.values()) or 1
    P={k:p.get(k,0)/sp for k in keys}; Q={k:q.get(k,0)/sq for k in keys}
    M={k:(P[k]+Q[k])/2 for k in keys}
    def kl(a,b): return sum(a[k]*math.log2(a[k]/b[k]) for k in keys if a[k]>0)
    return (kl(P,M)+kl(Q,M))/2

def main():
    by_scribe, by_lang = load()
    scribes=sorted([s for s in by_scribe if sum(by_scribe[s]['core'].values())>=300])
    print("Токенов ядра по писцам:")
    for s in scribes: print(f"  {s}: {sum(by_scribe[s]['core'].values())}")
    print("\nJS-дивергенция профиля по слоту (0=идентичны):")
    for slot in ('pre','core','suf'):
        print(f"\n  [{slot}] попарно между писцами:")
        for i in range(len(scribes)):
            for j in range(i+1,len(scribes)):
                a,b=scribes[i],scribes[j]
                print(f"    {a}~{b}: {js(by_scribe[a][slot],by_scribe[b][slot]):.3f}")
        # A vs B для сравнения
        A=by_lang.get('A'); B=by_lang.get('B')
        if A and B: print(f"    [A~B Currier]: {js(A[slot],B[slot]):.3f}")
    print("\nИнтерпретация:")
    print(" - если JS(колёса pre/suf) между писцами МАЛА, а JS(ядро) — тоже мала => колёса и")
    print("   ядро инвариантны к руке => единая система поверх писцов (шифр, не идиолект).")
    print(" - если JS(ядро) между S1(A) и S2..S5(B) велика, а среди S2..S5(B) мала => 'язык B'")
    print("   = один регистр (совпадает с группой писцов B), A/B — не два языка, а рука+регистр.")

if __name__=='__main__':
    main()
