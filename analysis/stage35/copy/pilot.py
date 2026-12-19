from base import *
S=['am','ar','aiin','ain','al','air']
def parse(w):
    return next(((w[:-len(s)],i) for i,s in enumerate(S) if w.endswith(s)),(None,-1))
def pairs(rows):
    observed=[]; edges=[];prev=None; ll=[]
    for r in rows:
        positions=[]
        for i,w in enumerate(r.words):
            prefix,s=parse(w)
            if s<0:continue
            j=len(observed)
            role='end' if i==len(r.words)-1 else 'first' if i==0 else 'inside'
            observed.append((r.p,role,prefix,s))
            for k,ii in positions:
                if '<->' in r.cuts[ii:i]:continue
                if i-ii<=4:edges.append(('L'+str(i-ii),k,j))
            if prev is not None and r.p==prev.p:
                for k,ii in ll:
                    d=(len(prev.words)-ii)-(len(r.words)-i)
                    if abs(d)<=1:edges.append(('Up'+str(abs(d)),k,j))
            positions.append((j,i))
        prev=r;ll=positions
    return observed,edges
def perm(observed,group,seed=30,n=500):
    g=defaultdict(list)
    for i,t in enumerate(observed):g[group(*t)].append(i)
    rng=np.random.default_rng(seed)
    y=np.array([t[-1] for t in observed],dtype=np.int8)
    Y=np.tile(y,(n+1,1))
    for ix in g.values():
        if len(set(y[ix]))>1:Y[1:,ix]=rng.permuted(Y[1:,ix],axis=1)
    return Y
def show(observed,edges,Y):
    f=np.array([t[2] for t in observed])
    e=np.array([t[1]=='end' for t in observed])
    dist,I,J=map(np.array,zip(*edges))
    for tag,a in [('all',I>=0),('different',f[I]!=f[J]),('d-target',f[J]=='d'),('d-source',(f[I]=='d')&(f[J]!='d')),('end',e[J]),('end-d',e[J]&(f[J]=='d')),('same',f[I]==f[J])]:
        for d in ['L1','L2','L3','L4','Up0','Up1']:
            b=(dist==d)&a
            t=(Y[:,I[b]]==Y[:,J[b]]).sum(axis=1)
            print(tag,d,b.sum(),t[0],round(t[1:].mean(),1),round((t[0]-t[1:].mean())/(1e-10+t[1:].std()),2))
    print("lateral first contingency")
    a=dist=='L1'
    for i,s in enumerate(S):
        counts=lambda idx:np.array([np.sum((Y[idx,I[a]]==i)&(Y[idx,J[a]]==j),axis=-1) for j in range(len(S))])
        print(s,counts(0),np.round(counts(slice(1,None)).mean(axis=-1),2))
if __name__=='__main__':
    obs,edges=pairs(data())
    show(obs,edges,perm(obs,lambda p,r,f,s:(p,r,f)))
    show(obs,edges,perm(obs,lambda p,r,f,s:(p,r)))
