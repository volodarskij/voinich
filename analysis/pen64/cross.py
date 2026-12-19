from experiment import *

def metrics(book,op,mode,side,v,a,n,cells,wt,dev,col,mask=None):
    if mask is None:mask=np.ones(len(wt),dtype=bool)
    scores=.5+dev[mask].sum(0)/wt[mask].sum()
    qq=Counter()
    for c,u,d in zip(cells,mask,dev[:,0]):
        if u:qq[c[0]]+=d
    return dict(book=book,op=op,mode=mode,side=side,target=col,n=n[mask].sum(),cells=mask.sum(),
          acc=round(scores[0],6),null05=round(np.quantile(scores[1:-1],.05),6),null95=round(np.quantile(scores[1:-1],.95),6),
          p_higher=round((1+(scores[1:-1]>=scores[0]-1e-10).sum())/(len(scores)-1),6),
          p_lower=round((1+(scores[1:-1]<=scores[0]+1e-10).sum())/(len(scores)-1),6),
          injected=round(scores[-1],6),qplus=sum(w>0 for w in qq.values()),qminus=sum(w<0 for w in qq.values()))

def run(book,rows,op,mode,sides='LR',reps=499):
    raw=collect(rows,op)[0];g=defaultdict(list);cross=(mode in ['transfer','clear'])
    length={r.name:len(r.words) for r in rows}
    for (q,p,key),rs in raw.items():
        for r in rs:
            if cross and not variant(r.w,'E'):continue
            if mode=='clear' and variant(r.right,op):continue
            if mode.startswith('clean'):
                if variant((r.left if sides=='L' else r.right),op):continue
            if mode.endswith('noq') and r.right.startswith('q'):continue
            if mode.endswith('strip') and r.right.startswith('qo'):r=r._replace(right=r.right[1:])
            if mode.endswith('zone'):key=(r.key,min((r.j-1)*3//length[r.row],2))
            g[q,p,key].append(r)
    v,a,n,cells=pairs(g)
    Y,wt=prepare(v,a,n,64022,reps,checks=True)
    X=np.hstack([getX(v,s) for s in sides])
    if mode=='cleanQ':
        X=np.array([[float(r.right.startswith('q'))] for r in v])
    X=X-np.repeat(np.add.reduceat(X,a,axis=0)/n[:,None],n,axis=0)
    Q=np.array([r.q for r in v])
    E=np.array([variant(r.w,'E')[1] if cross else 0 for r in v])
    if cross:
        rng=np.random.default_rng(6462)
        for start,m in zip(a,n):
            assert len(set(E[start:start+m]))==1
            latent=np.array([2.5*int(r.right.startswith('q')^bool(E[start])) for r in v[start:start+m]])+rng.normal(size=m)
            Y[start:start+m,-1]=0
            Y[start+latent.argsort()[-int(Y[start:start+m,0].sum()):],-1]=1
    for flip in range(1+int(cross)):
        pred=np.zeros(Y.shape)
        for e in sorted(set(E)):
            total=X[E==e].T@Y[E==e].astype(float)
            cov=X[E==e].T@X[E==e]+12*np.eye(X.shape[1])
            for q in sorted(set(Q)):
                test=(Q==q)&(E==(e^flip)); remove=(Q==q)&(E==e)
                if not any(test):continue
                Z=X[remove];pred[test]=X[test]@np.linalg.inv(cov-Z.T@Z)@(total-Z.T@Y[remove])
        pred=pred.round(9)
        dev=np.zeros((len(a),Y.shape[1]))
        for j,(s,m) in enumerate(zip(a,n)):
            for t in range(s+1,s+m):
                dev[j]+=np.sum((Y[t]-Y[s:t])*np.sign(pred[t]-pred[s:t]),axis=0)/(2*m)
        for col,mask in [('other' if flip else 'same',None)]+([('e'*(e+1)+'_to_'+'e'*((e^flip)+1),E[a]==(e^flip)) for e in [0,1]] if cross else []):
            z=metrics(book,op,mode,sides,v,a,n,cells,wt,dev,col,mask)
            if flip:z['invertEE']=round(1-z['acc'],6)
            else:z['invertEE']='-'
            yield z

def main():
    out=[]
    for book in ['ZL','IT']:
        rows=[r for r in iv.read(book) if r.kind.startswith('P')]
        for op in 'PK':
            for mode,side in [('transfer','LR'),('clear','R')]:
                out.extend(run(book,rows,op,mode,side))
        for mode,side in [('clean','L'),('clean','R'),('cleanzone','L'),('cleanzone','R'),('cleanQ','R'),('cleanstrip','R'),('cleannoq','R')]:
            out.extend(run(book,rows,'P',mode,side,999))
        save('cross.tsv',out)
if __name__=='__main__':main()
