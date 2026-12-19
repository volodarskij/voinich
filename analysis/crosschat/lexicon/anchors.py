from lex import *
from itertools import combinations
def setup(ed):
    rows=[r for r in read(ed) if r.kind=='P0' and r.lang in ('A','B')]
    freq={l:Counter(w for r in rows if r.lang==l for w in r.words if w) for l in 'AB'}
    counts={w:min(freq['A'][w],freq['B'][w]) for w in freq['A'] if freq['B'][w]}
    return rows,counts
def vectors(rows,anchors,dist):
    v=defaultdict(Counter);n=Counter();base=defaultdict(Counter);total=Counter();occ=Counter()
    for r in rows:
        for i,w in enumerate(r.words):
            if not w:continue
            for d in dist:
                j=i+d
                if not 0<=j<len(r.words):continue
                a,b=sorted([i,j])
                if not all(r.words[a:b+1]) or any(t!='.' for t in r.cuts[a:b]):continue
                u=r.words[j];key=r.lang,w;g=r.p,d
                occ[key,g]+=1;total[g]+=1;n[key]+=1
                if u in anchors:
                    col=(int(d>0),u)
                    v[key][col]+=1/abs(d);base[g][col]+=1/abs(d)
    for (key,g),k in occ.items():
        for col,h in base[g].items():v[key][col]-=k*h/total[g]
    ids={c:i for i,c in enumerate(sorted({c for t in v.values() for c in t}))}
    def vec(l,w):
        x=np.zeros(len(ids))
        for c,h in v[l,w].items():x[ids[c]]=h
        return x/max(np.linalg.norm(x),1e-10)
    return vec
def evaluate(K,groups,seed=423):
    rng=np.random.default_rng(seed);sim=np.zeros(4999);scores=[]
    for g in groups.values():
        if len(g)<2:continue
        g=np.array(g);a,b=np.triu_indices(len(g),1)
        h=K[np.ix_(g,g)]
        perm=rng.permuted(np.broadcast_to(np.arange(len(g)),(len(sim),len(g))),axis=1)
        def pair(x,y):
            delta=h[a,x]+h[b,y]-h[a,y]-h[b,x]
            return .5+.5*np.sign(np.round(delta,10))
        scores.extend(pair(a,b))
        sim+=pair(perm[:,a],perm[:,b]).sum(1)
    if scores:print('pairs',len(scores),'accuracy',round(np.mean(scores),4),'ties',scores.count(.5),'p',(1+sum(sim>=sum(scores)))/5000)
def run(ed):
    rows,c=setup(ed)
    for low,high in [(3,20),(20,60)]:
        targets=sorted(w for w,n in c.items() if low<=n<high)
        anchors={w for w,n in c.items() if n>=high}
        groups=defaultdict(list)
        for i,w in enumerate(targets):groups[w[0],w[-1]].append(i)
        print(ed,low,len(targets),len(anchors))
        for dist in [(-2,-1,1,2),(-1,1),(-2,2)]:
            v=vectors(rows,anchors,dist)
            X,Y=[np.array([v(l,w)for w in targets])for l in 'AB']
            K=X@Y.T
            print(dist,end=' ');evaluate(K,groups)
            if len(dist)==4:
                print('fake',end=' ');evaluate(np.eye(len(K)),groups)
                out=[]
                for g in groups.values():
                    for i,j in combinations(g,2):
                        out.append(dict(a=targets[i],b=targets[j],margin=round(K[i,i]+K[j,j]-K[i,j]-K[j,i],6)))
                write(D/f'{ed}_{low}_anchors.tsv',sorted(out,key=lambda r:-r['margin']))
if __name__=='__main__':
    for e in ('ZL','IT'):run(e)
