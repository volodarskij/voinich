# -*- coding: utf-8 -*-
"""
КАЧЕСТВЕННО НОВЫЙ метод (не было в кампании): ДИСТРИБУТИВНЫЕ ЭМБЕДДИНГИ.
Современные попытки «нейро-дешифровки» (Aldarrab 2020) молча провалились. Проверим ПОЧЕМУ,
и заодно — есть ли шанс у unsupervised-выравнивания Войнич↔латынь.

Ключевой вопрос: ЧТО кодирует эмбеддинг слова Войнича?
 - Если СЕМАНТИКУ/синтаксис (как в языке) — соседи в пространстве близки по РОЛИ →
   unsupervised MT (Procrustes/GW) имеет шанс: пространства изоморфны.
 - Если МОРФОЛОГИЮ колёс (префикс/суффикс) — соседи близки по ФОРМЕ, не смыслу →
   выравнивание перенесёт форму, а не смысл; unsupervised MT обречён.

Метод: PPMI+SVD эмбеддинги (окно ±2 слова) для Войнича и для латыни. Для каждого —
насколько соседство в пространстве предсказывается:
  (Войнич) меткой суффикса / меткой префикса / меткой ядра  vs
  (латынь) меткой суффикса (-us,-um,..) / POS-суррогатом.
Мера: доля k ближайших соседей, делящих ту же метку (kNN-purity), против нуля (случ. метки).
Высокая purity по суффиксу/префиксу у Войнича + низкая у латыни = эмбеддинг Войнича
= морфология, а не дистрибутивная семантика → диагноз, почему нейрометоды не берут.
"""
import os, sys, json, math, random, collections
import numpy as np
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paradigm import seg
random.seed(2026); np.random.seed(2026)
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
CORPUS=os.path.join(BASE,"analysis","corpus.json")
LATIN=os.path.join(BASE,"data","ref","latin.txt")
EVA=set('oeaydiklrtnqshcpfmg')

def voy_lines():
    d=json.load(open(CORPUS,encoding='utf-8'))
    return [[w for w in ln['words'] if w and all(c in EVA for c in w)] for ln in d['lines'] if ln['words']]

def lat_lines(n=6000):
    txt=open(LATIN,encoding='utf-8',errors='ignore').read().lower().replace('v','u').replace('j','i')
    ws=[''.join(c for c in w if c.isalpha()) for w in txt.split()]
    ws=[w for w in ws if len(w)>=2]
    return [ws[i:i+10] for i in range(0,min(len(ws),n*10),10)]

def embeddings(lines, vocab, dim=100, win=2):
    vi={w:i for i,w in enumerate(vocab)}; V=len(vocab)
    C=collections.Counter()
    for ln in lines:
        idx=[vi[w] for w in ln if w in vi]
        for p,i in enumerate(idx):
            for q in range(max(0,p-win),min(len(idx),p+win+1)):
                if q!=p: C[(i,idx[q])]+=1
    rows=np.zeros(V); cols=np.zeros(V); tot=0
    for (i,j),c in C.items(): rows[i]+=c; cols[j]+=c; tot+=c
    import scipy.sparse as sp
    data=[]; r=[]; cc=[]
    for (i,j),c in C.items():
        pmi=math.log((c*tot)/(rows[i]*cols[j]+1e-9)+1e-12)
        if pmi>0: data.append(pmi); r.append(i); cc.append(j)
    M=sp.csr_matrix((data,(r,cc)),shape=(V,V))
    from sklearn.decomposition import TruncatedSVD
    svd=TruncatedSVD(n_components=min(dim,V-1),random_state=0)
    E=svd.fit_transform(M)
    E=E/(np.linalg.norm(E,axis=1,keepdims=True)+1e-9)
    return E

def knn_purity(E, labels, k=10):
    S=E@E.T; np.fill_diagonal(S,-9)
    idx=np.argsort(-S,axis=1)[:,:k]
    pur=[]
    for i in range(len(E)):
        if labels[i] is None: continue
        nb=[labels[j] for j in idx[i] if labels[j] is not None]
        if nb: pur.append(sum(1 for x in nb if x==labels[i])/len(nb))
    return float(np.mean(pur)) if pur else 0.0

def null_purity(labels, k=10, reps=50):
    lab=[l for l in labels if l is not None]
    from collections import Counter
    c=Counter(lab); n=len(lab)
    # ожидаемая доля совпадений при случайном соседстве = sum p_l^2
    return sum((v/n)**2 for v in c.values())

def main():
    print("Дистрибутивные эмбеддинги: что кодирует пространство слов?\n")
    # Войнич
    vl=voy_lines()
    f=collections.Counter(w for ln in vl for w in ln)
    vocab=[w for w,c in f.most_common(1500) if c>=5]
    E=embeddings(vl, vocab)
    pref=[seg(w)[0] or None for w in vocab]
    suf=[seg(w)[2] or None for w in vocab]
    core=[seg(w)[1] or None for w in vocab]
    # оставим только частые метки
    def topmask(labs,top=12):
        c=collections.Counter(l for l in labs if l); keep={x for x,_ in c.most_common(top)}
        return [l if l in keep else None for l in labs]
    prefm=topmask(pref); sufm=topmask(suf); corem=topmask(core)
    print("ВОЙНИЧ (эмбеддинг слов, kNN-purity метки среди 10 соседей):")
    for name,lab in (("префикс-колесо",prefm),("суффикс-колесо",sufm),("ЯДРО",corem)):
        p=knn_purity(E,lab); n=null_purity(lab)
        print(f"  метка {name:16s}: purity={p:.3f}  нуль(случ.)={n:.3f}  превышение×{p/n:.1f}")
    # Латынь: метка = последние 2 буквы (суффикс-суррогат) vs первая буква
    ll=lat_lines()
    fl=collections.Counter(w for ln in ll for w in ln)
    vocL=[w for w,c in fl.most_common(1500) if c>=5]
    EL=embeddings(ll, vocL)
    sufL=[w[-2:] for w in vocL]; preL=[w[:2] for w in vocL]
    print("\nЛАТЫНЬ (контроль): kNN-purity")
    for name,lab in (("суффикс(-2 буквы)",topmask(sufL)),("префикс(2 буквы)",topmask(preL))):
        p=knn_purity(EL,lab); n=null_purity(lab)
        print(f"  метка {name:16s}: purity={p:.3f}  нуль(случ.)={n:.3f}  превышение×{p/n:.1f}")
    print("\nВердикт: если у Войнича purity по суффиксу/префиксу МНОГОКРАТНО выше нуля")
    print("(и выше, чем у латыни по её суффиксу) — эмбеддинг Войнича кодирует МОРФОЛОГИЮ колёс,")
    print("не дистрибутивную семантику => unsupervised-выравнивание перенесёт форму, не смысл.")
    print("Это диагноз, почему нейро-дешифровка (Aldarrab 2020) молча провалилась.")

if __name__=='__main__':
    main()
