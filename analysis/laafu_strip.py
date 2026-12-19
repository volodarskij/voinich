# -*- coding: utf-8 -*-
"""
ГИПОТЕЗА КРИПТОГРАФА+КРИТИКА: LAAFU (позиционная морфология) — это КЛЮЧ/ШУМ поверх текста,
а не сам текст. Позиционно-детерминированные глифы (line-initial y-, виселицы, «weirdo»)
несут ~0 лингвистической энтропии и РАЗБАВЛЯЮТ все тесты. Если снять позиционный слой,
остаток должен стать ЯЗЫКОПОДОБНЕЕ (выше порядок слов ΔMI, ниже энтропия неопределённости).

Варианты очистки и метрики (ΔMI = взаимная инфо соседних слов, язык 0.2-0.44):
 (a) полный текст
 (b) только СРЕДНЕ-строчные слова (снять 1-е и последнее слово строки — там LAAFU сильнее)
 (c) снять ПЕРВУЮ единицу каждого слова (позиционно-переменный онсет/префикс-слот)
 (d) снять ПОСЛЕДНЮЮ единицу (суффикс-слот)
 (e) снять и первую, и последнюю (только ядро)
Если какой-то вариант РЕЗКО поднимает ΔMI к языковому диапазону — слой снят, под ним язык.
"""
import os, sys, json, math, collections, random
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
random.seed(2025)
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
CORPUS=os.path.join(BASE,"analysis","corpus.json")
MULTI=sorted(['cth','ckh','cph','cfh','ch','sh','aiin','aiir','ain','air','iin','iir','in','eee','ee'],key=len,reverse=True)
EVA=set('oeaydiklrtnqshcpfmg')
def utok(w):
    out=[];i=0
    while i<len(w):
        for m in MULTI:
            if w.startswith(m,i): out.append(m);i+=len(m);break
        else: out.append(w[i]);i+=1
    return out
def load_lines():
    d=json.load(open(CORPUS,encoding='utf-8'))
    return [[w for w in ln['words'] if all(c in EVA for c in w)] for ln in d['lines'] if ln['words']]

def H2(sq):
    bi=collections.Counter(zip(sq,sq[1:])); uni=collections.Counter(sq[:-1]); m=sum(bi.values())
    return -sum((c/m)*math.log2(c/uni[a]) for (a,b),c in bi.items()) if m else 0
def dMI(words):
    base=H2(words); sh=list(words); random.shuffle(sh); return H2(sh)-base
def stats(name, wordlists):
    words=[w for wl in wordlists for w in wl if w]
    f=collections.Counter(words); hap=sum(1 for v in f.values() if v==1)/len(f)
    tt=len(f)/len(words)
    print(f"  {name:34s} токенов={len(words):6d} TT={tt:.3f} hapax={hap:.3f} ΔMI={dMI(words):.3f}")
    return dMI(words)

def main():
    lines=load_lines()
    # представим слова в писцовых единицах (кортеж)
    U=[[utok(w) for w in ws] for ws in lines]

    print("Порядок слов (ΔMI) под снятием позиционного слоя LAAFU:")
    print("  (язык: ΔMI 0.2-0.44; полный Войнич ~0.17)\n")
    a=stats("(a) полный текст", [[tuple(u) for u in ws] for ws in U])
    b=stats("(b) только средне-строчные", [[tuple(u) for u in ws[1:-1]] for ws in U if len(ws)>2])
    c=stats("(c) снять 1-ю единицу (онсет)", [[tuple(u[1:]) for u in ws] for ws in U])
    d=stats("(d) снять послед. единицу", [[tuple(u[:-1]) for u in ws] for ws in U])
    e=stats("(e) только ядро (без 1-й и посл.)", [[tuple(u[1:-1]) for u in ws] for ws in U])
    print()
    best=max([('b',b),('c',c),('d',d),('e',e)],key=lambda x:x[1])
    print(f"Базовый ΔMI(полный)={a:.3f}. Лучший вариант очистки: ({best[0]}) ΔMI={best[1]:.3f}")
    if best[1] > a+0.08 and best[1] > 0.25:
        print("=> РЕЗКИЙ рост порядка слов после снятия слоя -> LAAFU был ключом/шумом, под ним ЯЗЫК.")
        print("   Следующий шаг: полный held-out дешифратор на очищенном потоке.")
    else:
        print("=> Роста порядка слов НЕТ -> снятие LAAFU не открывает язык. Слой не 'прячет' синтаксис.")

if __name__=='__main__':
    main()
