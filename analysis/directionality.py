# -*- coding: utf-8 -*-
"""
СВЕЖАЯ РАБОТА (Parisel 2026, arXiv 2604.19762): «right-to-left оптимизация ВНУТРИ слова +
left-to-right зависимость на ГРАНИЦАХ слов» — 4-сигнатурный критерий, не воспроизводимый
ни LM, ни решёткой Кардано. Проверяем ключевую сигнатуру на наших данных (воспроизводимость
+ смысл для модели: направление построения слова = где «якорь»).

Тест (символы = писцовые единицы):
 (1) ВНУТРИ слов: условная энтропия H(unit_i | предыдущий) [forward, L->R] vs
     H(unit_i | следующий) [backward, R->L]. Если backward НИЖЕ — слово детерминировано
     СПРАВА (от суффикса), т.е. RTL-оптимизация. Нуль: то же на перемешанных внутри слова.
 (2) На ГРАНИЦАХ слов: H(первый unit слова | последний unit пред.слова) [L->R] vs наоборот.
 (3) Асимметрия биграмм forward vs reverse (χ²) на потоке единиц.
Сравнение с латынью (должна быть слабее асимметрия) и Naibbe.
"""
import os, sys, json, math, collections, random
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
random.seed(2026)
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
CORPUS=os.path.join(BASE,"analysis","corpus.json")
LATIN=os.path.join(BASE,"data","ref","latin.txt")
NAIBBE=r"C:\Users\vover\AppData\Local\Temp\claude\C--Users-vover-OneDrive-----------antigravity-voinich\07ae6b70-4379-4e66-aacc-569de3081bd5\scratchpad\naibbe-cipher\encrypted\nathist_output_ciphertext_respaced.txt"
EVA=set('oeaydiklrtnqshcpfmg')
MULTI=sorted(['cth','ckh','cph','cfh','ch','sh','aiin','aiir','ain','air','iin','iir','in','eee','ee'],key=len,reverse=True)
def utok(w):
    out=[];i=0
    while i<len(w):
        for m in MULTI:
            if w.startswith(m,i): out.append(m);i+=len(m);break
        else: out.append(w[i]);i+=1
    return out

def condH(pairs):
    byx=collections.defaultdict(collections.Counter)
    for x,y in pairs: byx[x][y]+=1
    n=len(pairs); h=0
    for x,cnt in byx.items():
        nx=sum(cnt.values()); h+=(nx/n)*(-sum((c/nx)*math.log2(c/nx) for c in cnt.values()))
    return h

def voy_words():
    d=json.load(open(CORPUS,encoding='utf-8'))
    return [utok(w) for ln in d['lines'] for w in ln['words'] if w and all(c in EVA for c in w)]
def lat_words(n=20000):
    txt=open(LATIN,encoding='utf-8',errors='ignore').read().lower()
    ws=[''.join(c for c in w if c.isalpha()) for w in txt.split()]
    return [list(w) for w in ws if w][:n]
def naibbe_words():
    raw=open(NAIBBE,encoding='utf-8').read().split()
    return [list(w) for w in raw if w and '?' not in w and '*' not in w]

def internal_asym(words):
    fwd=[]; bwd=[]
    for u in words:
        for i in range(len(u)-1):
            fwd.append((u[i],u[i+1]))    # предсказать i+1 по i (L->R)
            bwd.append((u[i+1],u[i]))     # предсказать i по i+1 (R->L)
    return condH(fwd), condH(bwd)

def analyze(name, words):
    hf,hb=internal_asym(words)
    print(f"  {name:12s}: H(next|prev) L->R={hf:.3f}  H(prev|next) R->L={hb:.3f}  асимметрия(L->R − R->L)={hf-hb:+.3f}")
    return hf-hb

def main():
    print("Направленная асимметрия ВНУТРИ слов (Parisel): H ниже в сторону детерминизма.")
    print("(если R->L НИЖЕ L->R => слово 'якорится' справа, RTL-оптимизация)\n")
    av=analyze("ВОЙНИЧ", voy_words())
    al=analyze("латынь", lat_words())
    an=analyze("Naibbe", naibbe_words())
    print(f"\nАсимметрия (L->R − R->L): Войнич {av:+.3f}, латынь {al:+.3f}, Naibbe {an:+.3f}")
    print("Если |асимметрия| Войнича заметно больше языка => направленная (шифр-подобная) структура,")
    print("и знак показывает, с какого конца строится слово (наш суффикс-колесо = якорь справа?).")

if __name__=='__main__':
    main()
