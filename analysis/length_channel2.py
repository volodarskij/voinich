# -*- coding: utf-8 -*-
"""
К1-продолжение: канал длин РЕАЛЕН (z=+29.8 >> латынь +11.3 >> Naibbe +3.1),
но надо снять два известных конфаундера:
 (1) само-цитирование: соседи-ED1 похожи => длины похожи => MI длин растёт даром.
     Контроль: генератор Тимма (gen_battery.generate) — чистое само-цитирование.
     + Войнич без соседних пар с ED<=1.
 (2) LAAFU: длина зависит от позиции в строке => позиционный градиент даёт MI.
     Контроль: только середина строки (слова 2..-2) + перестановка ВНУТРИ позиций.
Остаток после обоих контролей = настоящий независимый канал длин.
"""
import os, sys, json, math, random, collections, statistics
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
random.seed(2026)
from gen_battery import load, generate
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
EVA=set('oeaydiklrtnqshcpfmg')
MULTI=sorted(['cth','ckh','cph','cfh','ch','sh','aiin','aiir','ain','air','iin','iir','in','eee','ee'],key=len,reverse=True)
def utok(w):
    out=[];i=0
    while i<len(w):
        for m in MULTI:
            if w.startswith(m,i): out.append(m);i+=len(m);break
        else: out.append(w[i]);i+=1
    return out
def ed1(a,b):
    if a==b: return 0
    la,lb=len(a),len(b)
    if abs(la-lb)>1: return 2
    if la==lb: return sum(1 for x,y in zip(a,b) if x!=y)
    if la>lb: a,b=b,a
    i=j=0;sk=0
    while i<len(a) and j<len(b):
        if a[i]==b[j]: i+=1;j+=1
        else:
            sk+=1
            if sk>1: return 2
            j+=1
    return 1

def mi_pairs(pairs):
    n=len(pairs)
    if n<100: return float('nan')
    px=collections.Counter(a for a,b in pairs); py=collections.Counter(b for a,b in pairs)
    pxy=collections.Counter(pairs)
    return sum((c/n)*math.log2((c/n)/((px[a]/n)*(py[b]/n))) for (a,b),c in pxy.items())

def z_vs_null(word_lines, pair_filter=None, n_null=20):
    """word_lines: строки слов; pair_filter(w1,w2)->bool оставить пару"""
    def collect(lines):
        ps=[]
        for ln in lines:
            for w1,w2 in zip(ln,ln[1:]):
                if pair_filter and not pair_filter(w1,w2): continue
                ps.append((len(utok(w1)),len(utok(w2))))
        return ps
    real=mi_pairs(collect(word_lines))
    nulls=[]
    for _ in range(n_null):
        sh=[]
        for ln in word_lines:
            l2=list(ln); random.shuffle(l2); sh.append(l2)
        nulls.append(mi_pairs(collect(sh)))
    nm=statistics.mean(nulls); nsd=statistics.pstdev(nulls) or 1e-9
    return real, nm, (real-nm)/nsd

def main():
    vlines=load()  # [(folio,lang,words)]
    wl=[[w for w in ws if w and all(c in EVA for c in w)] for _,_,ws in vlines]
    wl=[l for l in wl if len(l)>=4]
    glines=generate(vlines)
    gl=[[w for w in ws if w and all(c in EVA for c in w)] for _,_,ws in glines]
    gl=[l for l in gl if len(l)>=4]

    print("MI длин соседних слов (реал vs внутристрочный шафл), контроль конфаундеров:\n")
    r,n,z=z_vs_null(wl); print(f"  Войнич полный:            MI={r:.4f} нуль={n:.4f} z={z:+.1f}")
    r,n,z=z_vs_null(gl); print(f"  Генератор Тимма:          MI={r:.4f} нуль={n:.4f} z={z:+.1f}   <- само-цитирование")
    r,n,z=z_vs_null([l[2:-2] for l in wl if len(l)>=8]); print(f"  Войнич середина строк:    MI={r:.4f} нуль={n:.4f} z={z:+.1f}   <- снят LAAFU-край")
    r,n,z=z_vs_null(wl, pair_filter=lambda a,b: ed1(a,b)>1); print(f"  Войнич без пар ED<=1:     MI={r:.4f} нуль={n:.4f} z={z:+.1f}   <- снято копирование")
    r,n,z=z_vs_null([l[2:-2] for l in wl if len(l)>=8], pair_filter=lambda a,b: ed1(a,b)>1)
    print(f"  Войнич сред.+без ED1:     MI={r:.4f} нуль={n:.4f} z={z:+.1f}   <- ОБА контроля")
    print("\nЕсли после обоих контролей z падает к уровню латыни (~+11) или ниже — канал длин")
    print("объясняется известными слоями. Если остаётся >> — настоящий отдельный канал.")

if __name__=='__main__':
    main()
