from lex import *
def collect(ed,herb=False):
    data=defaultdict(list);base=defaultdict(Counter)
    for r in read(ed):
        if r.kind!='P0' or r.lang not in ('A','B') or herb and r.ill!='H':continue
        for i,w in enumerate(r.words):
            if not w:continue
            for d in (-1,1):
                j=i+d
                if not 0<=j<len(r.words) or r.cuts[min(i,j)]!='.' or not r.words[j]:continue
                u=r.words[j]
                base[r.p,d][u]+=1
                data[r.lang,w].append((d,r.p,u,r.name))
    return data,base
def run(ed,herb=False):
    data,base=collect(ed,herb)
    pairs=[]
    for a,b in [('old','olk'),('chk','chd')]:
        for lang,w in sorted(data):
            if lang=='A' and w.startswith(a) and len(w)>3 and ('B',b+w[3:]) in data:pairs.append((w,b+w[3:]))
    if not herb:
        write(D/(ed+'_bridge.tsv'),[dict(A=a,B=b,**{l: ' '.join(f'{r}({d:+}){u}' for d,p,u,r in data.get((l[0],w),[])) for l,w in [('A_env',a),('B_env',b),('B_same',a)]}) for a,b in pairs])
    print(ed,herb,len(pairs),pairs)
    rng=np.random.default_rng(413)
    for mode in ('edges','exact','fake'):
        def tokens(u):
            return [('L',u[:2]),('R',u[-2:])] if mode=='edges' else [('W',u)]
        @lru_cache(None)
        def bg(p,d):
            c=base[p,d];h=Counter()
            for u,n in c.items():
                for x in tokens(u):h[x]+=n/sum(c.values())
            return h
        def profile(l,w,d):
            if mode=='fake':return {w[3:]:1}
            c=Counter();n=0
            for direction,p,u,r in data[l,w]:
                if direction!=d:continue
                c.update(tokens(u));c.subtract(bg(p,d));n+=1
            return {k:v/n for k,v in c.items()} if n else {}
        def sim(x,y):return sum(v*y.get(k,0) for k,v in x.items())
        K=np.zeros((len(pairs),len(pairs)));same=defaultdict(float)
        for d in [-1,1]:
            aa=[profile('A',a,d) for a,b in pairs];bb=[profile('B',b,d) for a,b in pairs]
            for i,(a,b) in enumerate(pairs):
                for j,y in enumerate(bb):K[i,j]+=sim(aa[i],y)/2
                if data.get(('B',a)):same[i]+=sim(aa[i],profile('B',a,d))/2
        for sub in [False,True]:
            ids=np.array([i for i,(a,b) in enumerate(pairs) if not sub or a[3:] in ('al','ar','aiin','ain')],int)
            if not len(ids):continue
            null=np.zeros(9999)
            for x in ['old','chk']:
                g=ids[[pairs[i][0].startswith(x) for i in ids]]
                if len(g):
                    perm=rng.permuted(np.broadcast_to(g,(len(null),len(g))),axis=1)
                    null+=K[g,perm].sum(1)/len(ids)
            s=K[ids,ids].mean()
            delta=[K[i,i]-same[i] for i in ids if i in same]
            print(mode,sub,len(ids),round(s,5),round(null.mean(),5),(1+sum(null>=s-1e-10))/10000,'vs same',len(delta),sum(v>0 for v in delta),round(np.mean(delta),5) if delta else '-')
if __name__=='__main__':
    for e in ('ZL','IT'):
        run(e);run(e,True)
