"""Choose the ray counter on singly attested labels, always leave out the scan."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import csv,sys
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
from stars import BASE, N, groups, marks, matching, simulate, table
import ray_path
from rays import K, banned, scores


def features(rows,extra=None):
    names=[r[0] for r in rows]
    power=scores();paths=ray_path.get()
    with (BASE/'outline_power.tsv').open() as f:
        cc={r['address']:r for r in csv.DictReader(f,delimiter='\t')}
    out={}
    out['prior']=np.tile(np.eye(len(K))[None,:,:],(len(rows),1,1))*2
    for collection in ['plain','other','path','shape']:
        cols=[]
        if collection=='shape':
            for j in ('0','1','2','3'):
                a=np.array([[float(cc[name][j+'_'+str(k)]) for k in K] for name in names])
                cols.append(a/np.maximum(np.sum(a,axis=1,keepdims=True),.002))
        if collection=='path':
            for i in range(2):
                for costs in (['3','4'],['5','6','7','0'],['1','2']):
                    for threshold in (['4','5','0'],['6','1','7'],['2','3']):
                        a=np.array([[paths[name][str(i)+j+l] for j in costs for l in threshold] for name in names])
                        g=a[:,:,None]-K[None,None,:]
                        cols.append(np.mean(g==0,axis=1))
                        cols.append(np.exp(-.6*g**2).mean(axis=1))
        if collection in ('plain','other'):
            for key in ('peak2','peak0','sum2','sum0','peak1','sum1') if collection=='plain' else ('peak3','peak4','peak5','sum3','sum4','sum5'):
                v=np.array([power[name][key] for name in names])
                cols.append((v-v.mean(axis=1,keepdims=True))/(v.std(axis=1,keepdims=True)+.03))
                cols.append((v==v.max(axis=1,keepdims=True)).astype(float))
        out[collection]=np.stack(cols,axis=2)
    if extra:out.update(extra(rows))
    return out


def likelihood(x,w):
    logits=x@w
    vals=np.exp(logits-logits.max(axis=1,keepdims=True))
    return vals/vals.sum(axis=1,keepdims=True)


def fit(x,y,rate):
    w=np.zeros(x.shape[2])
    def cost(u):
        p=likelihood(x,u)
        return -np.log(p[y]).sum()+.5*rate*(u@u)
    for it in range(35):
        p=likelihood(x,w)
        d=((p-y)[:,:,None]*x).sum(axis=(0,1))+rate*w
        if np.max(abs(d))<1e-6:return w
        u=(p[:,:,None]*x).sum(axis=1)
        a=(np.sqrt(p)[:,:,None]*x).reshape(-1,len(w))
        delta=np.linalg.solve(a.T@a-u.T@u+rate*np.eye(len(w)),d)
        initial=cost(w)
        step=1.
        while cost(w-step*delta)>initial+1e-9:
            step*=.5
            assert step>1e-6
        w-=step*delta
    raise RuntimeError('No maximum likelihood solution')


def run(rows,design,train,rate):
    scans=np.array([r[4] for r in rows])
    truth=np.array([r[9] for r in rows])[:,None]==K[None,:]
    prob=np.zeros((len(scans),len(K)))
    for p in sorted(set(scans)):
        test=scans==p
        learn=train&(~test)
        assert learn.sum() and truth[learn].sum()==learn.sum()
        w=fit(design[learn],truth[learn],rate)
        prob[test]=likelihood(design[test],w)
    return prob


def check(rows,prob):
    true=np.array([r[9] for r in rows]);answer=K[prob.argmax(1)]
    ok=answer==true
    return [len(rows),int(ok.sum()),*[int(ok[true==k].sum()) for k in K],
            *[int(sum(answer==k)) for k in K],round(-float(np.log2(prob[true[:,None]==K[None,:]]).mean()),5)]


def develop(extra=None,methods=None,fn='ray_score_cv.tsv'):
    hold=banned()
    rows=[r for r in marks() if r[9] and r[0] not in hold]
    assert len(rows)==124
    f=features(rows,extra);out=[]
    for group in methods or ['prior','prior plain','prior plain other','prior path','prior plain path',
                             'prior plain other path','prior plain other path shape','plain other path']:
        design=np.concatenate([f[k] for k in group.split()],axis=2)
        for rate in (1,4,16):
            p=run(rows,design,np.ones(len(rows),bool),rate)
            out.append([group.replace(' ','+'),rate,*check(rows,p)])
    table(fn,'method penalty n ok h5 h6 h7 h8 h9 h10 p5 p6 p7 p8 p9 p10 bits',out)
    for r in sorted(out,key=lambda r:(-r[3],r[-1]))[:9]:print(*r)
    return out


if __name__=='__main__':develop()
