from lex import *
for ed in ('ZL','IT'):
    c=defaultdict(Counter);meta={}
    for r in read(ed):
        if r.kind=='P0':
            c[r.p].update(w for w in r.words if w)
            meta[r.p]=(r.q,r.hand,r.lang,r.ill)
    leaves=[r['leaf'] for r in load(D.parent/'state_ZL.tsv') if r['side']=='r']
    groups=defaultdict(list)
    for i,l in enumerate(leaves):
        assert meta[l+'r']==meta[l+'v']
        groups[meta[l+'r']].append(i)
    rng=np.random.default_rng(38);N=len(leaves)
    perm=np.zeros((19999,N),int)
    for g in groups.values():perm[:,g]=rng.permuted(np.broadcast_to(g,(19999,len(g))),axis=1)
    for source,target in [("r","v"),("v","r")]:
      for binary in [False, True]:
        print(ed,source,binary)
        M=defaultdict(lambda:np.zeros((N,N)))
        for i,l in enumerate(leaves):
            p=l+source;gen=defaultdict(set)
            for u in c[p]:
                for v,rule in edit(u).items():
                    if v in c[p]:continue
                    if rule=="e~":
                        gen["e"].add(v)
                        gen["run" if re.sub("e+","e",u)==re.sub("e+","e",v) else "single"].add(v)
                    if rule=="i":
                        gen["i"].add(v)
                        if not re.fullmatch("dai*n",u):gen["i_other"].add(v)
            for j in groups[meta[p]]:
                t=c[leaves[j]+target]
                if binary:t=Counter(t.keys())
                den=sum(n for w,n in t.items() if w not in c[p])
                for rule,S in gen.items():M[rule][i,j]=sum(t[w] for w in S)/den
        for rule,m in sorted(M.items()):
            avg=m.trace()/N;null=m[np.arange(N),perm].mean(1)
            print(ed,rule,round(avg,5),round(null.mean(),5), (1+sum(null>=avg-1e-10))/20000)
        pairs=[(i,leaves.index('f'+str(int(l[1:])+1))) for g in groups.values() for i in g for l in [leaves[i]] if 'f'+str(int(l[1:])+1) in [leaves[j] for j in g]]
        for rule in ('e','i'):
            m=M[rule]
            print('adjacent',rule,len(pairs),np.round(np.mean([[m[i,i],m[i,j],m[j,i]]for i,j in pairs],axis=0),5))
