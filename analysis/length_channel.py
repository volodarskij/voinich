# -*- coding: utf-8 -*-
"""
ИДЕЯ ПАНЕЛИ (криптоаналитик, К1): КАНАЛ ДЛИН — содержание сидит не в глифах, а в
последовательности ДЛИН слов (null cipher / стеганография а-ля Бэкон); глифы —
комбинаторный заполнитель (что объяснило бы независимость колёс).

Тесты (все против: (i) внутристрочного шафла (сохраняет частоты длин), (ii) латыни,
(iii) Naibbe — у обоих длины = побочный продукт):
 1. MI(len_i;len_{i+1}) и автокорреляция длин лагов 1..5 внутри строк.
 2. Энтропия блоков бинаризованного потока (порог по медиане) блоками 3..6 —
    у бэконовского бифида блок 5 аномально структурен.
 3. Индекс совпадений потока длин по строкам (периодичность построчного ключа).
Успех: Войнич >> шафл-нуля И >> латыни/Naibbe => отдельный канал, атаковать его.
"""
import os, sys, json, math, random, collections, statistics
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
random.seed(2026)
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
CORPUS=os.path.join(BASE,"analysis","corpus.json")
NAIBBE=r"C:\Users\vover\AppData\Local\Temp\claude\C--Users-vover-OneDrive-----------antigravity-voinich\07ae6b70-4379-4e66-aacc-569de3081bd5\scratchpad\naibbe-cipher\encrypted\nathist_output_ciphertext_respaced.txt"
LATIN=os.path.join(BASE,"data","ref","latin.txt")
EVA=set('oeaydiklrtnqshcpfmg')
MULTI=sorted(['cth','ckh','cph','cfh','ch','sh','aiin','aiir','ain','air','iin','iir','in','eee','ee'],key=len,reverse=True)
def utok(w):
    out=[];i=0
    while i<len(w):
        for m in MULTI:
            if w.startswith(m,i): out.append(m);i+=len(m);break
        else: out.append(w[i]);i+=1
    return out

def voy_lines():
    d=json.load(open(CORPUS,encoding='utf-8'))
    return [[len(utok(w)) for w in ln['words'] if w and all(c in EVA for c in w)]
            for ln in d['lines'] if len(ln['words'])>=4]

def naibbe_lines():
    raw=[l for l in open(NAIBBE,encoding='utf-8').read().split('\n') if l.strip()]
    return [[len(w) for w in l.split() if w] for l in raw if len(l.split())>=4]

def latin_lines(n=5000):
    txt=open(LATIN,encoding='utf-8',errors='ignore').read().lower()
    ws=[''.join(c for c in w if c.isalpha()) for w in txt.split()]
    ws=[w for w in ws if w]
    out=[];i=0
    while i<len(ws) and len(out)<n:
        k=random.randint(6,10); out.append([len(w) for w in ws[i:i+k]]); i+=k
    return out

def mi_adjacent(lines):
    pairs=[(a,b) for ln in lines for a,b in zip(ln,ln[1:])]
    n=len(pairs)
    px=collections.Counter(a for a,b in pairs); py=collections.Counter(b for a,b in pairs)
    pxy=collections.Counter(pairs)
    return sum((c/n)*math.log2((c/n)/((px[a]/n)*(py[b]/n))) for (a,b),c in pxy.items())

def shuffled(lines):
    out=[]
    for ln in lines:
        l2=list(ln); random.shuffle(l2); out.append(l2)
    return out

def block_entropy(lines, k):
    med=statistics.median([x for ln in lines for x in ln])
    bits=[1 if x>med else 0 for ln in lines for x in ln]
    blocks=collections.Counter(tuple(bits[i:i+k]) for i in range(0,len(bits)-k,k))
    n=sum(blocks.values())
    return -sum((c/n)*math.log2(c/n) for c in blocks.values())/k

def report(name, lines):
    mi=mi_adjacent(lines)
    nulls=[mi_adjacent(shuffled(lines)) for _ in range(20)]
    nm=statistics.mean(nulls); nsd=statistics.pstdev(nulls) or 1e-9
    z=(mi-nm)/nsd
    b5=block_entropy(lines,5); b4=block_entropy(lines,4); b6=block_entropy(lines,6)
    b5n=[]
    for _ in range(10): b5n.append(block_entropy(shuffled(lines),5))
    b5z=(b5-statistics.mean(b5n))/(statistics.pstdev(b5n) or 1e-9)
    print(f"  {name:22s} MI_adj={mi:.4f} (нуль {nm:.4f}±{nsd:.4f}, z={z:+.1f}) | H/бит блок4/5/6={b4:.3f}/{b5:.3f}/{b6:.3f} (z5={b5z:+.1f})")
    return z

def main():
    print("Канал ДЛИН слов: структура последовательности длин сверх шафл-нуля\n")
    zv=report("ВОЙНИЧ (писц.ед.)", voy_lines())
    zn=report("NAIBBE (шифр)", naibbe_lines())
    zl=report("ЛАТЫНЬ (язык)", latin_lines())
    print(f"\nВердикт: канал длин есть, если z(Войнич) >> z(латынь) и >> z(Naibbe).")
    print(f"z: Войнич {zv:+.1f} | Naibbe {zn:+.1f} | латынь {zl:+.1f}")

if __name__=='__main__':
    main()
