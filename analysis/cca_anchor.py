# -*- coding: utf-8 -*-
"""
ИДЕЯ РЕД-ТИМА (Р2): прежний image-anchor умер под Бонферрони (112 фолио × слоты × черты =
тысячи локальных тестов). Возможна ПЕРЕКОРРЕКЦИЯ: слабый глобальный сигнал распылён.
Замена: ОДИН глобальный тест — канон. корреляция (CCA) между матрицей
  X = страница × частоты ядро-кодов (топ-K)
  Y = страница × визуальные признаки растения (one-hot herbal_features)
Значимость первой канонич. корреляции ρ1 — пермутацией СТРОК Y внутри A/B-страт
(убивает конфаунд языка Каррье). Плюс held-out: обучить CCA на половине страниц,
проверить корреляцию проекций на другой половине (защита от переобучения на p>>n).

Успех: ρ1(реал) > 95-го перцентиля пермутационного нуля И held-out ρ>0 => якорь
образ↔текст ЖИВ на глобальном уровне (Бонферрони его похоронил). Иначе — подтверждаем нуль.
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
FEAT=os.path.join(BASE,"analysis","herbal_features.json")
EVA=set('oeaydiklrtnqshcpfmg')

def page_data():
    d=json.load(open(CORPUS,encoding='utf-8'))
    cores=collections.OrderedDict(); lang={}; lv=collections.defaultdict(collections.Counter)
    for ln in d['lines']:
        fo=ln['folio']; cores.setdefault(fo,collections.Counter()); lv[fo][ln.get('lang')]+=1
        for w in ln['words']:
            if w and all(c in EVA for c in w):
                st=seg(w)[1]
                if st: cores[fo][st]+=1
    for fo,c in lv.items(): lang[fo]=c.most_common(1)[0][0]
    return cores, lang

def cca_rho(X, Y, k=1, reg=1e-2):
    """первые k канонич. корреляций через SVD отбеленных матриц"""
    Xc=X-X.mean(0); Yc=Y-Y.mean(0)
    def whiten(M):
        U,s,Vt=np.linalg.svd(M,full_matrices=False)
        keep=s>1e-8
        return U[:,keep]  # ортонормальные левые вектора = отбеленные столбцы-пространства
    Ux=whiten(Xc); Uy=whiten(Yc)
    if Ux.shape[1]==0 or Uy.shape[1]==0: return np.zeros(k)
    M=Ux.T@Uy
    s=np.linalg.svd(M, compute_uv=False)
    s=np.clip(s,0,1)
    out=np.zeros(k); out[:min(k,len(s))]=s[:k]
    return out

def build():
    cores, lang=page_data()
    feats=json.load(open(FEAT,encoding='utf-8'))
    folios=[f for f in feats if f in cores and sum(cores[f].values())>=25]
    # X: топ-K ядер, лог-частоты, нормировка по странице
    tot=collections.Counter()
    for f in folios: tot.update(cores[f])
    keys=[k for k,_ in tot.most_common(60)]
    X=np.array([[math.log1p(cores[f].get(k,0)) for k in keys] for f in folios])
    X=X/(X.sum(1,keepdims=True)+1e-9)
    # Y: one-hot признаков
    fields=sorted({k for f in folios for k in feats[f]})
    cats=[]
    for fld in fields:
        vals=sorted({str(feats[f].get(fld)) for f in folios})
        for v in vals:
            if v in ('none','none_visible','False','None'): continue
            cats.append((fld,v))
    Y=np.array([[1.0 if str(feats[f].get(fld))==v else 0.0 for fld,v in cats] for f in folios])
    keepcol=Y.sum(0)>=3
    Y=Y[:,keepcol]
    L=np.array([lang[f] for f in folios])
    return X,Y,L,folios,keys,cats

def main():
    X,Y,L,folios,keys,cats=build()
    print(f"Страниц: {len(folios)}  X(ядра): {X.shape}  Y(признаки): {Y.shape}  языки: {collections.Counter(L)}")
    rho=cca_rho(X,Y,k=3)
    print(f"\nРеальные канонич. корреляции ρ1,ρ2,ρ3 = {rho[0]:.3f}, {rho[1]:.3f}, {rho[2]:.3f}")
    # пермутация строк Y ВНУТРИ A/B-страт
    idxA=np.where(L=='A')[0]; idxB=np.where(L=='B')[0]
    nulls=[]
    for _ in range(2000):
        perm=np.arange(len(folios))
        pa=idxA.copy(); np.random.shuffle(pa); perm[idxA]=pa
        pb=idxB.copy(); np.random.shuffle(pb); perm[idxB]=pb
        nulls.append(cca_rho(X, Y[perm], k=1)[0])
    nulls=np.array(nulls)
    p=(np.sum(nulls>=rho[0])+1)/(len(nulls)+1)
    print(f"Пермут-нуль ρ1 (перестановка Y внутри страт): {nulls.mean():.3f} ± {nulls.std():.3f}")
    print(f"  => p(ρ1) = {p:.4f}  (сигнал, если p<0.05)")
    # held-out: обучить веса на train, применить на test
    rng=np.random.RandomState(0); order=rng.permutation(len(folios))
    half=len(folios)//2; tr,te=order[:half],order[half:]
    Xc=X-X.mean(0); Yc=Y-Y.mean(0)
    def weights(Xt,Yt,reg=1e-1):
        Sxx=Xt.T@Xt/len(Xt)+reg*np.eye(Xt.shape[1])
        Syy=Yt.T@Yt/len(Yt)+reg*np.eye(Yt.shape[1])
        Sxy=Xt.T@Yt/len(Xt)
        A=np.linalg.solve(Sxx,Sxy)
        B=np.linalg.solve(Syy,Sxy.T)
        # первый левый/правый вектор через SVD от отбеленного кросс-ков
        M=np.linalg.solve(np.linalg.cholesky(Sxx),Sxy)
        M=np.linalg.solve(np.linalg.cholesky(Syy),M.T).T
        U,s,Vt=np.linalg.svd(M)
        wx=np.linalg.solve(np.linalg.cholesky(Sxx).T,U[:,0])
        wy=np.linalg.solve(np.linalg.cholesky(Syy).T,Vt[0])
        return wx,wy
    try:
        wx,wy=weights(Xc[tr],Yc[tr])
        a=Xc[te]@wx; b=Yc[te]@wy
        r_te=np.corrcoef(a,b)[0,1]
        print(f"\nHeld-out корреляция проекций (train->test): r = {r_te:+.3f}")
        # нуль held-out
        hn=[]
        for _ in range(500):
            pe=te.copy(); np.random.shuffle(pe)
            hn.append(abs(np.corrcoef(Xc[te]@wx, Yc[pe]@wy)[0,1]))
        hn=np.array(hn); php=(np.sum(hn>=abs(r_te))+1)/(len(hn)+1)
        print(f"  нуль |r| = {hn.mean():.3f} ± {hn.std():.3f}  => p = {php:.4f}")
    except Exception as e:
        print("held-out CCA не сошёлся:", e)
    print("\nВердикт Р2: якорь образ↔текст ЖИВ, если p(ρ1)<0.05 И held-out r значимо >0.")
    print("Иначе — нуль image-anchor подтверждён уже и глобальным тестом (не артефакт Бонферрони).")

if __name__=='__main__':
    main()
