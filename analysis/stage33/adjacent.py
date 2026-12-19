from margins import *
from itertools import combinations
K='d a r _ o _ n e ch y l _ _ f s _ _ p _ _ t'.split()
def rank(P,order):
    z={x:i for i,x in enumerate(order)}
    return sum(int(z[a]<z[b]) if a in z and b in z else .5 for a,b in combinations(P,2))/math.comb(len(P),2)
def compare(P,ed):
    T=defaultdict(list)
    for r in read(ed):
        if r.kind[0]=='P': T[r.p].append(r)
    for variant in ['direct','reverse','two']:
        out=[]
        for p,R in T.items():
            W=[(a.name,i+1,w) for a in R for i,w in enumerate(a.words) if variant!='two' or i>=len(a.words)-2]
            if variant=='reverse':W=sorted(W,key=lambda z:(int(z[0].split('.')[1]),-z[1]))
            C=Counter(x for _,_,w in W for x in parse(w) if x in P)
            for i,(name,loc,w) in enumerate(W):
                if not w.startswith('dar'):continue
                seq=list(dict.fromkeys(x for _,_,u in W[i:]+W[:i] for x in parse(u) if x in P))
                fs=[z[0] for z in C.most_common()]
                out.append(dict(edition=ed,test=variant,page=p,locus=name,word=loc,w=w,order=' '.join(seq),score=round(rank(P,seq),6),freq=' '.join(fs),fscore=round(rank(P,fs),6)))
        found=[a for a in out if a['locus']=='f1r.3' and a['w']=='daraiin']
        if not found:print('no target',ed,variant,[x for x in out if x['locus']=='f1r.3']);continue
        one=found[0];other=[a for a in out if a['page']!='f1r']
        print('target',one)
        print('at least',sum(a['score']>=one['score'] for a in other),'of',len(other),'median',np.median([a['score'] for a in other]),'pages',len(set(a['page'] for a in other)))
        if len(P)==10:write(B/f"first/{ed}-{variant}.tsv",out)
def neighbors(U,x0=2490,y0=640,step=100,full=False,seed=132):
    d=fol('f1r')
    G=defaultdict(list)
    for j,g,box,*_ in d['glyphs']:
        if g not in U or not box:continue
        x,y,a,b=box;G[g].append(((x+a)/2,(y+b)/2,d['words'][j][0],d['words'][j][3]))
    M=[];T=[]
    for i,k in enumerate(K):
        if k not in U:continue
        y=y0+step*i
        row=[]
        for v in U:
            if not G[v]:print('MARK UNAVAILABLE',v);return
            dist,u=min((math.hypot(z[0]-x0,z[1]-y),z) for z in G[v])
            row.append(math.log(max(1,dist)))
            if k==v:T.append(dict(i=i,letter=k,x0=x0,y0=y,x=u[0],y=u[1],word=u[2],text=u[3],distance=round(dist,2)))
        M.append(row)
    if full:write(B/'first/nearest.tsv',T)
    M=np.array(M)
    rng=np.random.default_rng(seed)
    N=50000
    for keep in [False,True]:
        ix=np.arange(len(U));A=np.tile(ix,(N,1));at=np.array([v in ('f','p','t') for v in U])
        for sl in ([~at,at] if keep else [ix>=0]):
            A[:,sl]=rng.permuted(A[:,sl],axis=1)
        cost=M[ix,A].mean(1)
        obs=M.trace()/len(U)
        print('spatial',len(U),x0,y0,step,'high fixed group',keep,'geomean pixels %.2f perm %.2f p=%.5f'%(math.exp(obs),math.exp(cost.mean()),(1+(cost<=obs+1e-10).sum())/(N+1)))
        if full and keep:
            def arrange(C):
                # nearest unused sign in each group, top to bottom
                seq=[]
                for i,high in enumerate(at):seq.append(min((j for j in ix if j not in seq and at[j]==high),key=lambda j:C[i,j]))
                return seq
            def pv(seq):return round((1+(cost<=M[ix,seq].mean()+1e-10).sum())/(N+1),6)
            seq=arrange(M)
            print('greedy', [U[j] for j in seq],pv(seq))
            pv2=[pv(arrange(M+rng.normal(0,.15,M.shape))) for j in range(500)]
            print('500 controls with log jitter sigma=.15',sum(p<=.025 for p in pv2),'median',np.median(pv2))
if __name__=='__main__':
    U=[x for x in K if x!='_']
    for V in [U,[x for x in U if x not in ('e','n')]]:
        print(V)
        for ed in FILES:compare(V[3:],ed)
        for a in [V,V[3:]]:neighbors(a,full=(a==U[3:]))
    for x0,y0,st in product([2440,2540],[600,680],[90,110]):neighbors(U[3:],x0,y0,st)
