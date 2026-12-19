from repeat import *
def run(ed,join,m,side):
    w,l,s,p=corpus(ed,join) if ed else (W,L,S,P)
    positions={i:k for k,v in p.items() for i in v}
    attach=defaultdict(set)
    for i,u in enumerate(w):
        if len(u)<=len(m):continue
        if side=='X' and u.endswith(m):attach[u[:-len(m)]].add(l[i][1])
        if side=='Y' and u.startswith(m):attach[u[len(m):]].add(l[i][1])
    rows=[]
    for i in s[2]:
        a,b=(i,i+1) if side=='X' else (i+1,i)
        x=w[a]
        rows.append((positions[b],x[-1] if side=='X' else x[0],x if attach.get(x,set())-{l[i][1]} else '',w[b]==m))
    names=sorted({x for _,_,x,k in rows if x and k})
    print(ed,join,m,side,len(attach),len(names),end=' ')
    if not ed and m=='ol':print(names,end=' ')
    for strict in (False,True):
        rng=np.random.default_rng(411)
        cells=defaultdict(list)
        for pos,edge,x,k in rows:cells[pos,edge if strict else ''].append((x,k))
        ids={x:i for i,x in enumerate(sorted(set(attach)))}
        sim=np.zeros((2000,len(ids)+1),bool)
        for v in cells.values():
            n=sum(k for x,k in v)
            if not n or not any(x for x,k in v):continue
            y=np.array([ids.get(x,-1) for x,k in v])
            picks=rng.permuted(np.broadcast_to(y,(2000,len(y))),axis=1)[:,:n]
            sim[np.arange(2000)[:,None],picks]=True
        counts=sim[:,:-1].sum(1)
        print(round(counts.mean(),2),round((1+sum(counts>=len(names)))/2001,4),end=' ')
    print()
for ed,j in [(None,False),('ZL',False),('ZL',True),('IT',False)]:
    for m in (['ol','al','or','ar','r','l'] if not ed else ['ol']):
        for side in 'XY':run(ed,j,m,side)
