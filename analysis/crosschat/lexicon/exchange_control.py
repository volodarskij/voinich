from lex import *
from itertools import combinations
V=['dain','dal','s','dam','daiin','dar','dair']
def run(ed,j):
    rows=[]
    for r in read(ed,join=j):
        if r.kind!='P0':continue
        for i in range(1,len(r.words)-1):
            a,x,b=r.words[i-1:i+2]
            if x not in V or not a or not b or r.cuts[i-1:i+1]!=['.','.']:continue
            rows.append((a,b,r.p,r.q,r.lang,V.index(x)))
    env=defaultdict(list)
    for i,(a,b,*_) in enumerate(rows):env[a,b].append(i)
    pairs=[];w=[];cluster=[]
    for key,ids in env.items():
        v=[(a,b)for a,b in combinations(ids,2) if rows[a][3]!=rows[b][3]]
        if not v:continue
        pairs+=v;w.extend([1/len(v)]*len(v));cluster.append(key)
    I,J=np.array(pairs).T;w=np.array(w);w/=sum(w)
    k=np.array([t[-1] for t in rows],np.int8)
    print(ed,j,len(cluster),'obs',round((k[I]==k[J])@w,3))
    rng=np.random.default_rng(855)
    for mode in ('page','left','right','edges','two','within'):
        g=defaultdict(list)
        for i,(a,b,p,q,l,x) in enumerate(rows):
            key={'page':p,'left':(a,l),'right':(b,l),'edges':(a[-1],b[0],l),'two':(a[-2:],b[:2],l),'within':(a[-1],b[0],p)}[mode]
            g[key].append(i)
        sim=np.broadcast_to(k,(9999,len(k))).copy()
        for v in g.values():
            if len(set(k[v]))>1:sim[:,v]=rng.permuted(sim[:,v],axis=1)
        same=sim[:,I]==sim[:,J];null=same@w
        print(mode,'movable',int((same.max(0)!=same.min(0)).sum()),'expected',round(null.mean(),3),'p',(1+sum(null>=(k[I]==k[J])@w-1e-10))/10000)
for e,j in [('ZL',False),('IT',False),('ZL',True)]:run(e,j)
