"""Exploratory effects and prospective resampling for the frozen split."""
from common import *
import numpy as np
letters='oeaydiklrtnqshcmg'
donors=list(letters)+['ch','sh','qo']
cases=['KT','ADD','VARIABLE']+donors

def accepts(c,u):
    if c=='KT':return True
    if c=='ADD':return u.startswith(('ch','sh','a','o')) and not u.startswith(('ok','ot','op','of'))
    if c=='VARIABLE':
        return u.startswith(('ch','sh','d','o','y')) and not u.startswith(('ok','ot','op','of')) and (len(u)>=6 or (u.startswith('o') and len(re.findall('[oeay]+',u))>=2) or u.startswith('d'))
    return u.startswith(('ch','sh','d','o','y')) and not u.startswith(('ok','ot','op','of'))

def source(c,w):
    if not w:return False
    if c=='KT':return w[0] in 'kt'
    if c=='ADD':return accepts(c,w)
    if c=='VARIABLE':return accepts(c,w[1:]) and w[0] not in 'pf'
    return w.startswith(c) and accepts(c,w[len(c):])

def scores(pp):
    # pilot known target slots; drop paragraphs with no valid first control.
    groups=defaultdict(list)
    for p in pp:
        w=p[0].words[0]
        a=[r.words[0] for r in p[1:] if r.words[0]]
        if not w or not a:continue
        y=int(w.startswith(('p','f')))
        v=[1,y]
        for c in cases:
            v.append(y*(not accepts(c,w[1:]))+sum(source(c,z) for z in a)/len(a))
        groups[leaf(p[0])].append(v)
    return np.array([np.sum(v,axis=0) for v in groups.values()])

def main():
    pp=paras(rows());A=scores(pp)
    print('pilot',len(A),len(pp),'known',A.sum(axis=0)[:2])
    print('case, supply upper point, projected rejection under pilot DGP')
    rng=np.random.default_rng(413)
    n=2*len(A)
    samples=A[rng.integers(len(A),size=(5000,n))]
    Z=samples[:,:,2:]-0.5*samples[:,:,1:2]
    reject=Z.mean(axis=1)+2.58/np.sqrt(n)*np.std(Z,axis=1,ddof=1)<0
    for j,c in enumerate(cases):
        print(c,round(A[:,2+j].sum()/A[:,1].sum(),3),round(reject[:,j].mean(),3))
    print('reject every single donor',reject[:,3:].all(axis=1).mean())
    print('k,t counts at start vs ordinary')
    print(sum(p[0].words[0].startswith(('k','t')) for p in pp),sum(sum(r.words[0].startswith(('k','t')) for r in p[1:])/(len(p)-1) for p in pp))
    print('inner rates unweighted by length, valid words')
    for start in [True,False]:
        for c in ['p','f','k','t','ch','sh','l']:
            a=[]
            for p in pp:
                m=[w for r in (p[:1] if start else p[1:]) for w in r.words[1:] if w]
                if m:a.append([np.mean([w.startswith(c) for w in m]),np.mean([w.startswith(c+'ch') for w in m])])
            print(start,c,*np.round(1000*np.mean(a,axis=0),1))

def controls():
    pp=paras(rows())
    # Assay calibration with known donor at and near 50%, and above/below.
    data=defaultdict(list)
    for p in pp:
        w=p[0].words[0]
        a=[r.words[0] for r in p[1:] if r.words[0]]
        if not w or not a:continue
        z=int(w.startswith(('p','f')))
        mask=w.startswith('p') and accepts('d',w[1:])
        v=[1,z]
        for c in cases:v.append(sum(source(c,b) for b in a)/len(a))
        v.extend([z-mask,int(w.startswith('f'))])
        data[leaf(p[0])].append(v)
    A=np.array([np.sum(v,axis=0) for v in data.values()])
    rng=np.random.default_rng(22819)
    n=2*len(A)
    samples=A[rng.integers(len(A),size=(5000,n))]
    def rej(D):return D.mean(axis=1)+2.58/np.sqrt(n)*D.std(axis=1,ddof=1)<0
    y=samples[:,:,1:2]
    single=samples[:,:,5:-2]+samples[:,:,-2:-1]
    print('P-fixed, f-free: point, projected rejection under pilot DGP', (A[:,5:-2].sum(axis=0).max()+A[:,-2].sum())/A[:,1].sum(),rej(single-.5*y).all(axis=1).mean())
    print('control: model, actual convertible, reject H0 >=.5, expected .5 calibration; .2 power')
    for c in ('KT','d','ADD'):
        j=2+cases.index(c)
        s=A[:,j].sum()/A[:,0].sum()
        for frac in [1,.5,.2]:
            r=s*(1/frac-1)/(1-s)
            if r>1:continue
            # One independent old word/paragraph via Bernoulli per actual
            # control rate. Aggregate per paragraph before cluster resampling.
            leaves=list(data)
            V=np.zeros((len(data),max(map(len,data.values()))))
            for i,g in enumerate(leaves):
                V[i,:len(data[g])]=[r+(1-r)*row[j] for row in data[g]]
            idx=rng.integers(len(A),size=(5000,n))
            X=V[idx]
            target=(rng.random(X.shape)<X).sum(axis=-1)
            D=A[idx,j]-.5*target
            print(c,frac,round(rej(D).mean(),4))
if __name__=='__main__':main();controls()
