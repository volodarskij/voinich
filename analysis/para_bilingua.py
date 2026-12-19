# -*- coding: utf-8 -*-
"""
ИДЕЯ ПАНЕЛИ (криптоаналитик, К3): КОПИЙНАЯ избыточность — абзацы-дубликаты как
псевдо-билингва. Рецептурные тексты повторяются; два экземпляра одного абзаца под
разными гомофонами = готовая пара для выравнивания ядро↔ядро.

Сигнатура пары-дубликата под гомофонией:
 - последовательности ДЛИН слов коррелируют,
 - последовательности ОБЁРТОК (префикс,суффикс) совпадают часто,
 - при этом ЯДРА на тех же позициях РАЗНЫЕ (иначе это просто литеральный повтор).

Метод: все пары абзацев (>=15 слов), выравнивание со сдвигом -3..+3, скор =
0.5*corr(длины) + 0.5*совпадение обёрток; нуль = те же пары с перешафленным
порядком слов одного из абзацев (сохраняет частоты, убивает последовательность).
Контроль инструмента: Naibbe-корпус (без дубликатов в Плинии) — ожидаем нуль хитов.
Успех: хиты z>4 сверх нуля у Войнича >> Naibbe; из хитов извлекаем пары ядро↔ядро,
проверяем транзитивность, меряем редукцию инвентаря ядра.
"""
import re, os, sys, math, random, collections, statistics
import numpy as np
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paradigm import seg
random.seed(2026); np.random.seed(2026)

SRC=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\data\ZL3b-n.txt"
NAIBBE=r"C:\Users\vover\AppData\Local\Temp\claude\C--Users-vover-OneDrive-----------antigravity-voinich\07ae6b70-4379-4e66-aacc-569de3081bd5\scratchpad\naibbe-cipher\encrypted\nathist_output_ciphertext_respaced.txt"
locus=re.compile(r'^<(f[0-9]+[rv][0-9]?)\.(\d+[a-z]?)[,;]([@&+*=])(P[a-z0-9])>')

def strip(s):
    s=re.sub(r'<[^>]*>','',s); s=re.sub(r'\[([^\]:]*)(?::[^\]]*)?\]',r'\1',s)
    s=re.sub(r'\{[^}]*\}','',s); s=re.sub(r'@\d+;','?',s); return s

def load_paragraphs():
    paras=[]; cur=None; curmeta=None
    for line in open(SRC,encoding='utf-8'):
        m=locus.match(line)
        if not m: continue
        typ=m.group(3)
        txt=strip(line[m.end():]).replace(',','.')
        ws=[w for w in re.split(r'[.\s]+',txt.strip()) if w and '?' not in w and '*' not in w]
        if typ in '@*':
            if cur: paras.append((curmeta,cur))
            cur=list(ws); curmeta=m.group(1)
        elif cur is not None:
            cur.extend(ws)
            if typ=='=':
                paras.append((curmeta,cur)); cur=None
    if cur: paras.append((curmeta,cur))
    return paras

def load_naibbe_paragraphs(words_per_para=45):
    raw=[l for l in open(NAIBBE,encoding='utf-8').read().split('\n') if l.strip()]
    ws=[w for l in raw for w in l.split() if w and '?' not in w and '*' not in w]
    return [("nb",ws[i:i+words_per_para]) for i in range(0,len(ws)-words_per_para,words_per_para)]

def feats(ws):
    lens=np.array([len(w) for w in ws],dtype=float)
    wr=[]; co=[]
    for w in ws:
        p,st,s=seg(w); wr.append((p,s)); co.append(st)
    return lens, wr, co

def pair_score(f1, f2, max_off=3):
    lens1,wr1,co1=f1; lens2,wr2,co2=f2
    best=(-9,0)
    for off in range(-max_off,max_off+1):
        if off>=0: a0,b0=off,0
        else: a0,b0=0,-off
        L=min(len(wr1)-a0, len(wr2)-b0)
        if L<12: continue
        l1=lens1[a0:a0+L]; l2=lens2[b0:b0+L]
        sd1,sd2=l1.std(),l2.std()
        r=float(np.corrcoef(l1,l2)[0,1]) if sd1>0 and sd2>0 else 0.0
        wm=sum(1 for k in range(L) if wr1[a0+k]==wr2[b0+k])/L
        sc=0.5*r+0.5*wm
        if sc>best[0]: best=(sc,off)
    return best

def scan(name, paras, n_null=40):
    P=[(meta,feats(ws),ws) for meta,ws in paras if len(ws)>=15]
    print(f"\n=== {name}: абзацев >=15 слов: {len(P)} ===")
    scores=[]
    for i in range(len(P)):
        for j in range(i+1,len(P)):
            sc,off=pair_score(P[i][1],P[j][1])
            if sc>-9: scores.append((sc,i,j,off))
    # нуль: случайные пары с шафлом слов одного абзаца
    rng=random.Random(7)
    nulls=[]
    idx=list(range(len(P)))
    for t in range(n_null*100):
        i,j=rng.sample(idx,2)
        ws2=list(P[j][2]); rng.shuffle(ws2)
        sc,_=pair_score(P[i][1], feats(ws2))
        if sc>-9: nulls.append(sc)
    nm=statistics.mean(nulls); nsd=statistics.pstdev(nulls)
    z=[( (sc-nm)/nsd, sc,i,j,off) for sc,i,j,off in scores]
    z.sort(reverse=True)
    hits=[x for x in z if x[0]>4]
    print(f"  пар: {len(scores)}, нуль: mean={nm:.3f} sd={nsd:.3f}")
    print(f"  ХИТОВ z>4: {len(hits)} (ожидание при гауссовом нуле: {len(scores)*3.17e-5:.1f})")
    for zz,sc,i,j,off in hits[:10]:
        lens1,wr1,co1=P[i][1]; lens2,wr2,co2=P[j][1]
        if off>=0: a0,b0=off,0
        else: a0,b0=0,-off
        L=min(len(wr1)-a0,len(wr2)-b0)
        wm=sum(1 for k in range(L) if wr1[a0+k]==wr2[b0+k])/L
        cm=sum(1 for k in range(L) if co1[a0+k]==co2[b0+k])/L
        fullm=sum(1 for k in range(L) if P[i][2][a0+k]==P[j][2][b0+k])/L
        print(f"    z={zz:.1f} {P[i][0]}~{P[j][0]} off={off} L={L} обёртки={wm:.2f} ядра={cm:.2f} слова-целиком={fullm:.2f}")
    # интерпретация хитов: псевдо-билингва = обёртки высоко, ядра НИЗКО
    pseudo=[]
    for zz,sc,i,j,off in hits:
        lens1,wr1,co1=P[i][1]; lens2,wr2,co2=P[j][1]
        if off>=0: a0,b0=off,0
        else: a0,b0=0,-off
        L=min(len(wr1)-a0,len(wr2)-b0)
        wm=sum(1 for k in range(L) if wr1[a0+k]==wr2[b0+k])/L
        cm=sum(1 for k in range(L) if co1[a0+k]==co2[b0+k])/L
        if wm>0.5 and cm<0.3: pseudo.append((zz,i,j,off,L))
    print(f"  из них ПСЕВДО-БИЛИНГВА (обёртки>0.5, ядра<0.3): {len(pseudo)}")
    return P, hits, pseudo

def main():
    paras=load_paragraphs()
    print(f"Войнич: абзацев всего {len(paras)}, слов {sum(len(ws) for _,ws in paras)}")
    P,hits,pseudo=scan("ВОЙНИЧ", paras)
    scan("NAIBBE (контроль: дубликатов быть не должно)", load_naibbe_paragraphs())
    if pseudo:
        print("\n--- Извлечение пар ядро<->ядро из псевдо-билингвы ---")
        eq=collections.Counter()
        for zz,i,j,off,L in pseudo:
            _,_,co1=P[i][1]; _,_,co2=P[j][1]
            if off>=0: a0,b0=off,0
            else: a0,b0=0,-off
            for k in range(L):
                a,b=co1[a0+k],co2[b0+k]
                if a and b and a!=b: eq[tuple(sorted((a,b)))]+=1
        print("  топ-пары ядро~ядро:", eq.most_common(20))
    else:
        print("\n=> Псевдо-билингвы НЕТ: дубликатные абзацы с разными ядрами не найдены.")

if __name__=='__main__':
    main()
