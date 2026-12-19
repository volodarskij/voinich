from lex import *
from itertools import combinations
V=['dain','dal','s','dam','daiin','dar','dair']
def run(ed,j):
    occ=defaultdict(list);count=defaultdict(Counter)
    for r in read(ed,join=j):
        if r.kind!='P0':continue
        for i,w in enumerate(r.words):
            if w not in V:continue
            c=count[w];c['n']+=1
            if i==0:c['first']+=1
            if i==len(r.words)-1:c['last']+=1
            if ',' in r.cuts[max(0,i-1):i+1]:c['weak']+=1
            if not 0<i<len(r.words)-1 or r.cuts[i-1:i+1]!=['.','.'] or not r.words[i-1] or not r.words[i+1]:continue
            occ[r.p].append((r.words[i-1],r.words[i+1],w,r.name,r.q))
    print(ed,j,[(w,count[w]['n'],count[w]['first'],count[w]['last'],count[w]['weak'])for w in V])
    rows=[];pool=[];env=defaultdict(list);groups=[]
    for p,v in occ.items():
        groups.append(np.arange(len(pool),len(pool)+len(v)))
        for a,b,w,l,q in v:
            env[a,b].append(len(pool));pool.append((p,w,l,q))
    pairs=[]
    for (a,b),ids in env.items():
        for i,k in combinations(ids,2):
            p,w,l,q=pool[i];u,z,m,h=pool[k]
            if q==h:continue
            pairs.append((i,k))
            rows.append(dict(left=a,right=b,one=w,two=z,line1=l,line2=m))
    write(D/(ed+('_join'if j else '')+'_exchange.tsv'),rows)
    k=np.array([V.index(x[1]) for x in pool],dtype=np.int8);rng=np.random.default_rng(77)
    sims=np.broadcast_to(k,(4999,len(k))).copy()
    for g in groups:
        if len(g)>1:sims[:,g]=rng.permuted(sims[:,g],axis=1)
    i,b=np.array(pairs).T
    print('windows',len(k),'pairs',len(pairs))
    for label,check in [('different4',lambda a,b:(a<4)&(b<4)&(a!=b)),('positive-negative',lambda a,b:(a<4)&(b<4)&((a<2)!=(b<2))),('same7',lambda a,b:a==b),('different7',lambda a,b:a!=b)]:
        obs=check(k[i],k[b]).sum();null=check(sims[:,i],sims[:,b]).sum(1)
        print(label,obs,round(null.mean(),2),np.quantile(null,[.025,.975]),(1+sum(null>=obs))/5000)
for ed,j in [('ZL',False),('IT',False),('ZL',True)]:run(ed,j)
