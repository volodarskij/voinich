from bridge import *
from scipy.sparse import csr_matrix
def runid(ed):
    data,base=collect(ed)
    for cutoff in [20]:
        words=sorted(w for l,w in data if l=='A' and min(len(data[l,w]),len(data.get(('B',w),[])))>=cutoff)
        n=len(words)
        rng=np.random.default_rng(433)
        for mode in ('edges','exact'):
            K=np.zeros((n,n))
            def toks(u):return ('L'+u[:2],'R'+u[-2:]) if mode=='edges' else (u,)
            @lru_cache(None)
            def bg(p,d):
                c=base[p,d];h=Counter();s=sum(c.values())
                for u,v in c.items():
                    for t in toks(u):h[t]+=v/s
                return h
            for d in (-1,1):
                X=[];Y=[];V=[];index={}
                for j,l in enumerate(('A','B')):
                    for i,w in enumerate(words):
                        c=Counter();m=0
                        for direc,p,u,r in data[l,w]:
                            if direc!=d:continue
                            c.update(toks(u));c.subtract(bg(p,d));m+=1
                        for t,v in c.items():
                            X.append(j*n+i);Y.append(index.setdefault(t,len(index)));V.append(v/m)
                M=csr_matrix((V,(X,Y)),shape=(2*n,len(index)))
                K+=(M[:n]@M[n:].T).toarray()/2
            if cutoff==20 and mode=="edges":
                from itertools import combinations
                out=[]
                for i,j in combinations(range(n),2):
                    a,b=words[i],words[j]
                    if (a[0],a[-1])!=(b[0],b[-1]):continue
                    out.append(dict(a=a,b=b,score=round(K[i,i]+K[j,j]-K[i,j]-K[j,i],6)))
                write(D/(ed+"_identity.tsv"),sorted(out,key=lambda r:-r["score"]))
            for control in ('all','ends'):
                g=defaultdict(list)
                for i,w in enumerate(words):g[(w[0],w[-1]) if control=='ends' else ''].append(i)
                null=np.zeros(4999);total=0;obs=0;wins=0
                for ids in g.values():
                    if len(ids)<2:continue
                    perm=rng.permuted(np.broadcast_to(ids,(len(null),len(ids))),axis=1)
                    null+=K[ids,perm].sum(1)
                    obs+=K[ids,ids].sum();total+=len(ids)
                    wins+=sum(K[i,i]>np.mean(K[i,ids]) for i in ids)
                if total:print(ed,cutoff,mode,control,total,wins,round(obs/total,5),round(null.mean()/total,5),(1+sum(null>=obs-1e-10))/5000)
for e in ('ZL','IT'):runid(e)
