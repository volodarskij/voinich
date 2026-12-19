import os,sys,re,csv
os.environ['OPENBLAS_NUM_THREADS']='1'
from pathlib import Path
import numpy as np
from collections import defaultdict
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]/'stage38'))
import iv
names='qo o y k ii sh ee dy'.split()
groups=[[0,1,2],[3],[4],[5],[6],[7]]
methods=['PCA','FA','AE','ridge']
def get(ed):
    with open(D.parent/f'state_{ed}.tsv') as f: rows=list(csv.DictReader(f,delimiter='\t'))
    pages=[r['leaf']+r['side'] for r in rows]
    q=np.array([r['q'] for r in rows])
    assert len(set(pages))==110 and all(a[:-1]==b[:-1] for a,b in zip(pages[::2],pages[1::2]))
    words=defaultdict(list)
    for r in iv.read(ed):
        if r.kind=='P0':words[r.p].extend(w for w in r.words if w)
    def freq(ws):
        def rate(pat,hit):
            x=[w for w in ws if re.search(pat,w)]
            return (sum(bool(re.search(hit,w)) for w in x)+.5)/(len(x)+1)
        return [rate('^(qo|o|y)?[kt]','^'+s) for s in ['qo','o','y']]+[
        rate('^[^kt]*[kt][^kt]*$','k'),rate('ai*n$','aiin$'),rate('^[cs]h','^sh'),rate('e','ee'),rate('y$','dy$')]
    return pages,q,np.array([freq(words[p]) for p in pages])
def ae(x,seed):
    # Two-dimensional tanh bottleneck, reconstruct the complete input after masking a family.
    rng=np.random.default_rng(seed)
    y=np.tile(x,(len(groups),1));z=y.copy()
    for b,g in zip(np.split(z,len(groups)),groups):b[:,g]=0
    w=rng.normal(0,.15,(8,2));v=rng.normal(0,.15,(2,8))
    for _ in range(450):
        h=np.tanh(z@w);d=(h@v-y)/len(y)
        w,v=w-.12*(z.T@((d@v.T)*(1-h*h))+.015*w),v-.12*(h.T@d+.015*v)
    return w,v
def fit(x):
    S=x.T@x/len(x)
    e,U=np.linalg.eigh(S);u=U[:,::-1][:,:2]
    noise=e[:-2].mean()
    L=u*np.sqrt(np.maximum(e[::-1][:2]-noise,.001))
    P=L@L.T+noise*np.eye(8)
    psi=np.full(8,noise)
    for _ in range(100):
        B=np.linalg.solve(L@L.T+np.diag(psi),L)
        T=S@B
        L=T@np.linalg.inv(np.eye(2)-L.T@B+B.T@T)
        psi=np.maximum(.05,np.diag(S-T@L.T))
    return P,L@L.T+np.diag(psi),[ae(x,i) for i in range(5)],S+.5*np.eye(8),u,e
def predict(z,model):
    P,F,A,R,_,_=model
    out=np.zeros((4,*z.shape))
    for g in groups:
        a=np.setdiff1d(np.arange(8),g)
        for k,M in [(0,P),(1,F),(3,R)]:
            out[k][:,g]=z[:,a]@np.linalg.solve(M[np.ix_(a,a)],M[np.ix_(a,g)])
        out[2][:,g]=np.mean([np.tanh(z[:,a]@w[a])@v[:,g] for w,v in A],axis=0)
    return out
def run(ed):
    pages,q,X=get(ed)
    mu=X.mean(0);sd=X.std(0)
    model=fit((X-mu)/sd)
    u,e=model[-2:]
    print(ed,'PCA variance',np.round(e[::-1][:2]/e.sum(),3))
    print('loadings',dict(zip(names,np.round(u,2).tolist())))
    def save(name,cols,a):
        with open(D/(ed+'_'+name+'.tsv'),'w') as f:
            print('page','quire',*cols,sep='\t',file=f)
            for p,k,v in zip(pages,q,a):print(p,k,*np.round(v,6),sep='\t',file=f)
    save('scores',names+['pc1','pc2'],np.column_stack([X,(X-mu)/sd@u]))
    target=np.zeros_like(X);pred=np.zeros((4,*X.shape));res=np.zeros_like(pred)
    for k in sorted(set(q)):
        test=q==k;tr=X[~test];m=tr.mean(0);s=tr.std(0)
        z=(X[test]-m)/s
        target[test]=z
        pred[:,test]=predict(z,fit((tr-m)/s))
        res[:,test]=X[test]-pred[:,test]*s
    rev=np.arange(len(X))^1
    def center(x):
        y=x.copy()
        for k in set(q):
            for side in [0,1]:
                sel=(q==k)&(np.arange(len(q))%2==side)
                y[...,sel,:]-=x[...,sel,:].mean(-2,keepdims=True)
        return y
    def corr(x):
        a,b=x[::2],x[1::2]
        return (a*b).sum(0)/np.sqrt((a*a).sum(0)*(b*b).sum(0))
    print('within quire r/v before',np.round(corr(center(X)),2))
    for j in range(3):
        save('residual_'+methods[j],names,res[j,rev])
        print('after',methods[j],np.round(corr(center(res[j,rev])),2))
    with open(D/(ed+'_test.tsv'),'w') as f:
        print('scope','source','method','overall','positive_quires',*names,sep='\t',file=f)
        for scope,t,p in [('global',target,pred),('within',center(target),center(pred))]:
            for label,idx in [('same',np.arange(len(X))),('opposite',rev)]:
                for method,v in zip(methods,p):
                    err=(t-v[idx])**2
                    score=1-err.sum()/np.sum(t*t)
                    by=1-err.sum(0)/(t*t).sum(0)
                    wins=sum(err[q==k].sum()<(t[q==k]**2).sum() for k in set(q))
                    print(scope,label,method,round(score,4),wins,*np.round(by,4),sep='\t',file=f)
                    if label=='opposite':print(scope,method,round(score,3),wins,np.round(by,2))
if __name__=='__main__':
    for ed in ['ZL','IT']:run(ed)
