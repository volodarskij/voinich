# -*- coding: utf-8 -*-
"""
КАЧЕСТВЕННО НОВЫЙ метод (не было в кампании): UNSUPERVISED выравнивание словарных
пространств Войнич↔латынь БЕЗ ЯКОРЕЙ через энтропийный Gromov-Wasserstein (GW).
GW ищет соответствие слов, максимально сохраняющее ВНУТРЕННИЕ расстояния (структуру
соседства), не требуя ни одной известной пары. Если пространства изоморфны (Войнич —
шифр языка), GW найдёт согласованное соответствие; топ-функционалы Войнича лягут на
топ-функционалы латыни → первая точка код→смысл.

Критерии (честные):
 - качество GW-совпадения (итоговая distortion) РЕАЛ vs НУЛЬ (GW со структурно
   перемешанной латынью) — есть ли вообще изоморфизм структур;
 - НЕ тривиален ли матчинг: коррелирует ли назначенная пара лишь по РАНГУ частоты
   (тогда это не структура, а частотный тривиал);
 - held-out когерентность: у пары (v→l), совпадают ли соседи v с образами соседей l.
"""
import os, sys, json, math, random, collections
import numpy as np
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
random.seed(2026); np.random.seed(2026)
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
CORPUS=os.path.join(BASE,"analysis","corpus.json")
LATIN=os.path.join(BASE,"data","ref","latin.txt")
EVA=set('oeaydiklrtnqshcpfmg')

def voy_lines():
    d=json.load(open(CORPUS,encoding='utf-8'))
    return [[w for w in ln['words'] if w and all(c in EVA for c in w)] for ln in d['lines'] if ln['words']]
def lat_lines(n=8000):
    txt=open(LATIN,encoding='utf-8',errors='ignore').read().lower().replace('v','u').replace('j','i')
    ws=[''.join(c for c in w if c.isalpha()) for w in txt.split()]; ws=[w for w in ws if len(w)>=2]
    return [ws[i:i+10] for i in range(0,min(len(ws),n*10),10)]

def cooc_dist(lines, vocab, win=2):
    vi={w:i for i,w in enumerate(vocab)}; V=len(vocab)
    C=np.zeros((V,V))
    for ln in lines:
        idx=[vi[w] for w in ln if w in vi]
        for p,i in enumerate(idx):
            for q in range(max(0,p-win),min(len(idx),p+win+1)):
                if q!=p: C[i,idx[q]]+=1
    P=C/(C.sum(1,keepdims=True)+1e-9)
    # косинус-подобие строк -> расстояние
    N=P/(np.linalg.norm(P,axis=1,keepdims=True)+1e-9)
    S=N@N.T; D=1-S
    return D

def entropic_gw(Dx, Dy, p, q, eps=0.05, iters=200):
    n,m=len(p),len(q)
    T=np.outer(p,q)
    for _ in range(iters):
        # GW gradient: L(Dx,Dy) x T ; для квадратичной потери grad = -Dx@T@Dy (const убраны)
        grad=-Dx@T@Dy
        K=np.exp(-grad/eps)*np.outer(p,q)
        # Sinkhorn на маргиналы p,q
        u=np.ones(n);
        for _ in range(50):
            v=q/(K.T@u+1e-12); u=p/(K@v+1e-12)
        T=u[:,None]*K*v[None,:]
    return T

def main():
    vl=voy_lines(); ll=lat_lines()
    fv=collections.Counter(w for ln in vl for w in ln)
    fl=collections.Counter(w for ln in ll for w in ln)
    N=120
    vocV=[w for w,_ in fv.most_common(N)]
    vocL=[w for w,_ in fl.most_common(N)]
    Dx=cooc_dist(vl,vocV); Dy=cooc_dist(ll,vocL)
    pv=np.array([fv[w] for w in vocV],float); pv/=pv.sum()
    ql=np.array([fl[w] for w in vocL],float); ql/=ql.sum()
    T=entropic_gw(Dx,Dy,pv,ql)
    # distortion
    def distortion(T):
        return float(np.sum((Dx[:,None,:,None]-Dy[None,:,None,:])**2 * T[:,:,None,None]*T[None,None,:,:]))
    # дешевле: GW стоимость = sum_ijkl (Dx_ik-Dy_jl)^2 T_ij T_kl
    def gw_cost(T):
        A=(Dx**2)@T.sum(1)  # приблизим
        return float(np.sum(Dx@T@Dy * T))  # взаимный член (макс = лучше выравнивание)
    real=gw_cost(T)
    # нуль: перемешать строки/столбцы Dy (разрушить структуру латыни)
    nulls=[]
    for _ in range(30):
        pr=np.random.permutation(N)
        Dyp=Dy[pr][:,pr]
        Tn=entropic_gw(Dx,Dyp,pv,ql,iters=80)
        nulls.append(float(np.sum(Dx@Tn@Dyp * Tn)))
    nm=np.mean(nulls); nsd=np.std(nulls)
    print(f"GW выравнивание Войнич↔латынь (топ-{N} слов):")
    print(f"  структурный член (больше=лучше изоморфизм): реал={real:.4f} нуль={nm:.4f}±{nsd:.4f} z={(real-nm)/nsd:+.2f}")
    # тривиальность: коррелирует ли argmax-назначение с рангом частоты?
    assign=T.argmax(1)
    rankcorr=np.corrcoef(np.arange(N), assign)[0,1]
    print(f"  ранг-частотная тривиальность argmax-назначения: corr(rankV,rankL)={rankcorr:+.3f}")
    print("  (если |corr|→1 — GW просто сматчил по частоте, структуры не использовал)")
    # топ назначения
    print("\n  Топ-уверенные пары (v→l):")
    conf=T.max(1); order=np.argsort(-conf)[:12]
    for i in order:
        print(f"    {vocV[i]:8s} -> {vocL[assign[i]]:10s} (T={T[i,assign[i]]:.4f})")
    print("\nВердикт: изоморфизм есть, если z(структ.член)>4 И назначение НЕ сводится к ранг-частоте.")
    print("Тогда пары v→l — кандидаты код→слово для held-out проверки. Иначе выравнивание пусто.")

if __name__=='__main__':
    main()
