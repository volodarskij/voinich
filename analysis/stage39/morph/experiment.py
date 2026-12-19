#!/usr/bin/env python3
"""Cross-validated prediction of EVA final ai*n. Python 3 + NumPy."""
import os, sys
for var in "OPENBLAS_NUM_THREADS OMP_NUM_THREADS MKL_NUM_THREADS BLIS_NUM_THREADS NUMEXPR_NUM_THREADS".split():
    os.environ[var]="1"
sys.dont_write_bytecode=True
import csv, re
from pathlib import Path
from collections import defaultdict
from dataclasses import dataclass
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent))
import iv
PAT=re.compile(r'(.*)a(i*)n')
K=4
SEED=390129
MODELS="frequency style last form position edges memory".split()
def save(name, rows):
    with open(D/(name+'.tsv'),'w',encoding='utf-8') as fp:
        w=csv.writer(fp,delimiter='\t',lineterminator='\n')
        for row in rows:
            w.writerow([f'{x:.8f}' if isinstance(x,(float,np.floating)) else x for x in row])

@dataclass
class Item:
    q:str
    side:str
    line:str
    index:int
    stem:str
    k:int
    prev:int
    features:list

def collect(book,join):
    out=[]
    for row in iv.read(book,join):
        if row.kind!='P0': continue
        masks=[re.sub('ai*n$','a#n',w) or '?' for w in row.words]
        prev=-1
        for i,w in enumerate(row.words):
            m=PAT.fullmatch(w)
            if not m: continue
            b=m[1]
            k=min(3,len(m[2]))
            rem=len(masks)-i-1
            L=masks[i-1] if i else '^'
            R=masks[i+1] if rem else '$'
            same=prev>=0 and out[prev].stem==b
            gap=min(3,i-out[prev].index) if prev>=0 else 0
            pk=out[prev].k if prev>=0 else '-'
            # Consecutive groups of one-hot columns, with prior SD per coefficient.
            features=[
                [(.65,row.lang),(.5,row.hand),(.5,row.ill)],
                [(.5,b[-1:])],
                [(.24,b[:1]),(.23,b[-2:]),(.27,b),(.20,min(len(b),5))],
                [(.19,min(3,i)),(.19,min(3,rem)),(.13,row.start),(.13,row.end),
                 (.15,min(len(masks)//4,4)),(.15,row.cuts[i-1] if i else '^'),
                 (.15,row.cuts[i] if rem else '$')],
                [(.18,L[-1:]),(.14,L[-2:]),(.18,R[:1]),(.14,R[:2]),
                 (.16,gap),(.18,same)],
                [(.20,pk),(.13,(pk,gap)),(.16,(pk,same))]
            ]
            out.append(Item(row.q,row.p,row.name,i,b,k,prev,features))
            prev=len(out)-1
    return out

def encode(data,scale):
    columns=[]; sigmas=[15.]; ends=[1]
    columns.append(np.zeros(len(data),dtype=np.int32))
    for j,g in enumerate(data[0].features):
        for h,(sigma,_) in enumerate(g):
            code={}
            values=[code.setdefault(x.features[j][h][1],len(code)) for x in data]
            columns.append(np.array(values,dtype=np.int32)+len(sigmas))
            sigmas.extend([sigma*scale]*len(code))
        ends.append(len(sigmas))
    return np.array(columns),np.array(sigmas),ends

def fit(X,Y,sd):
    """L-BFGS on identifiable class contrasts, preconditioned for frequent terms."""
    flat=X.ravel().astype(np.intp)
    freq=np.bincount(flat,minlength=len(sd))
    common=np.where(freq>=70)[0]
    design=np.zeros((len(sd),len(Y)),dtype=np.int8)
    ix=np.arange(len(Y))
    design[X,ix]=1
    reg=sd**-2
    C=design[common].astype(float)
    gram=C@C.T
    p=np.bincount(Y,minlength=K)+.5
    p=p/p.sum()
    eig,U=np.linalg.eigh(np.diag(p)-np.outer(p,p))
    U=U[:,1:]
    eig=eig[1:]
    # Rotation leaves the objective unchanged. A common shift of all logits
    # only increases the ridge penalty and has optimal coefficient zero.
    P=np.linalg.inv(np.linalg.cholesky(np.diag(reg[common])[None,:,:]+eig[:,None,None]*gram))
    scale=(reg[None,:]+eig[:,None]*freq)**-.5
    def transform(z):
        W=z.reshape((K-1,-1))
        A=W*scale
        A[:,common]=(W[:,common,None].transpose(0,2,1)@P)[:,0,:]
        return A
    def fun(z):
        A=transform(z)
        logits=U@np.stack([np.take(w,X,mode="clip").sum(0) for w in A])
        logits-=logits.max(0)
        E=np.exp(logits)
        sums=E.sum(0)
        obj=np.sum(np.log(sums)-logits[Y,ix])+.5*np.sum(A**2*reg)
        d=E/sums
        d[Y,ix]-=1
        grad=A*reg
        for k,r in enumerate(U.T@d):
            grad[k]+=np.bincount(flat,weights=np.tile(r,len(X)),minlength=len(sd))
        G=grad*scale
        G[:,common]=(P@grad[:,common,None])[:,:,0]
        return obj,G.ravel()
    z=np.zeros((K-1,len(sd)))
    z[:,0]=(U.T@np.log(p))/P[:,0,0]
    z=z.ravel()
    f,g=fun(z)
    history=[]
    for it in range(220):
        if np.max(abs(g))<.00002: break
        v=g.copy()
        pairs=[]
        for s,t,rho in reversed(history):
            a=rho*np.dot(s,v)
            v-=a*t
            pairs.append(a)
        if history:
            s,t,rho=history[-1]
            v/=rho*np.dot(t,t)
        for (s,t,rho),a in zip(history,reversed(pairs)):
            v+=s*(a-rho*np.dot(t,v))
        dot=np.dot(v,g)
        step=1.
        while True:
            val,gn=fun(z-step*v)
            if val<=f-1.e-4*step*dot: break
            step*=.5
            assert step>1.e-10
        s=-step*v
        t=gn-g
        if np.dot(s,t)>1e-14:
            history=(history+[(s,t,1/np.dot(s,t))])[-9:]
        z+=s
        f,g=val,gn
    assert np.max(abs(g))<.00002
    return U@transform(z),it,float(max(abs(g)))

def predict(data,scale,by_leaf=False):
    X,sd,ends=encode(data,scale)
    Y=np.array([x.k for x in data])
    groups=np.array([str(int(re.search('[0-9]+',x.side)[0])%10) if by_leaf else x.q for x in data])
    cols=[np.sum(X[:,0]<end) for end in ends]
    result=np.zeros((len(data),len(MODELS),K))
    new=np.zeros(len(Y),dtype=bool)
    its=[]; residuals=[]
    for grp in sorted(set(groups)):
        test=groups==grp
        train=~test
        known={x.stem for i,x in enumerate(data) if train[i]}
        new[test]=[data[i].stem not in known for i in np.flatnonzero(test)]
        Xtr=np.ascontiguousarray(X[:,train])
        Xte=np.ascontiguousarray(X[:,test])
        freq=np.bincount(Y[train],minlength=K)+.5
        result[test,0,:]=freq/freq.sum()
        for j in range(1,len(MODELS)):
            W,it,resid=fit(Xtr[:cols[j]],Y[train],sd[:ends[j]])
            its.append(it); residuals.append(resid)
            logits=np.stack([w[Xte[:cols[j]]].sum(0) for w in W])
            exp=np.exp(logits-logits.max(0))
            result[test,j,:]=(exp/exp.sum(0)).T
    assert np.allclose(result.sum(2),1) and np.min(result)>0
    return result,new,max(its),max(residuals)

def scores(data,prob,new,label):
    Y=np.array([x.k for x in data])
    Q=np.array([x.q for x in data])
    Dstem=np.array([x.stem=='d' for x in data])
    prev=np.array([x.prev>=0 and data[x.prev].stem!=x.stem for x in data])
    slices={'all':Y>=0,'exceptT':Q!='T','d':Dstem,'new':new,'prev_diff':prev,
            '12':np.isin(Y,[1,2]),'d12':Dstem & np.isin(Y,[1,2])}
    for subset,sel in slices.items():
        p=prob[sel].copy()
        y=Y[sel]; ix=np.arange(len(y))
        if subset.endswith('12'):
            p[:,:,[0,3]]=0.
            p/=p.sum(2,keepdims=True)
        loss=-np.log2(p[ix,:,y])
        err=(p.argmax(2)!=y[:,None]).astype(float)
        groups,codes=np.unique(Q[sel],return_inverse=True)
        n=len(groups); gen=np.random.default_rng(SEED)
        draws=gen.multinomial(n,[1/n]*n,10000)
        cnt=np.bincount(codes)
        den=draws@cnt
        total_by_group=np.stack([np.bincount(codes,v) for v in loss.T]).T
        boots=(draws@total_by_group)/den[:,None]
        for j,model in enumerate(MODELS):
            before=max(0,j-1)
            lo,hi=np.percentile(boots[:,before]-boots[:,j],[2.5,97.5])
            summary.append((label,subset,len(y),n,model,loss[:,j].mean(),err[:,j].mean(),
                            (loss[:,before]-loss[:,j]).mean(),lo,hi))
            if subset=='all':
                for z,group in enumerate(groups):
                    r=codes==z
                    detail.append((label,group,cnt[z],model,loss[r,j].mean(),err[r,j].mean(),
                                   (loss[r,before]-loss[r,j]).mean()))
        for j,t in ((0,6),(1,3),(1,6),(3,5),(3,6)):
            lo,hi=np.percentile(boots[:,j]-boots[:,t],[2.5,97.5])
            contrasts.append((label,subset,len(y),MODELS[j],MODELS[t],(loss[:,j]-loss[:,t]).mean(),lo,hi,
                              (err[:,j]-err[:,t]).mean()))

if __name__=='__main__':
    summary=[('variant','sample','N','quires','model','bits','error','gain_bits','lo','hi')]
    detail=[('variant','quire','N','model','bits','error','gain_bits')]
    contrasts=[('variant','sample','N','from','to','gain_bits','lo','hi','error_drop')]
    audit=[('variant','N','k0','k1','k2','k3plus','new_stems_tokens','max_iterations','max_gradient')]
    for label,book,join,scale,leaf in (
       ('ZL','ZL',False,1.,False),('IT','IT',False,1.,False),('join','ZL',True,1.,False),
       ('leaf','ZL',False,1.,True),('shrink','ZL',False,.5,False),('wide','ZL',False,2.,False)):
        data=collect(book,join)
        prob,new,it,resid=predict(data,scale,leaf)
        audit.append((label,len(data),*np.bincount([x.k for x in data]),new.sum(),it,resid))
        print(audit[-1],flush=True)
        if label=='ZL':
            recs=[['line','token1','quire','stem','k','new','previous_token1']+
                  [f'{m}_{k}' for m in MODELS for k in range(K)]]
            for i,x in enumerate(data):
                recs.append([x.line,x.index+1,x.q,x.stem,x.k,int(new[i]),
                             data[x.prev].index+1 if x.prev>=0 else '']+list(prob[i].ravel()))
            save('heldout',recs)
        scores(data,prob,new,label)
        for fname,rows in [('scores',summary),('by_quire',detail),('contrasts',contrasts),('audit',audit)]:
            save(fname,rows)
