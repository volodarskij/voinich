from lex import *
for ed in ['ZL','IT']:
    rows=[r for r in read(ed) if r.kind=='P0']
    occ=defaultdict(set);idx=defaultdict(list);nums=[];out=[]
    for i,r in enumerate(rows):
        idx[r.p].append(i);nums.append(r.line)
        for w in set(r.words)-{''}:occ[r.q,w].add(i)
        if r.q=='M' and 'olkaiin' in r.words:
            f=fol(r.p)
            y=next(a[3][1] for a in f['lines'] if a[0]==r.name)
            out.append(dict(line=r.name,rank=len(idx[r.p]),y=y,relative=round(y/f['height'],3)))
    write(D/(ed+'_line27.tsv'),out)
    keys=[k for k,v in occ.items() if 4<=len(v)<=8 and len({rows[i].p for i in v})>=4]
    target=keys.index(('M','olkaiin'))
    print(ed,len(keys))
    A=np.array([sorted(occ[k])+[len(rows)]*(8-len(occ[k])) for k in keys])
    nums=np.array(nums)
    def score(y):
        x=np.concatenate([y,[999]])[A];x.sort(axis=1)
        return np.any((x[:,:-3]==x[:,3:])&(x[:,3:]!=999),axis=1)
    print('observed', [k for k,z in zip(keys,score(nums)) if z])
    for block in (1000,10):
        g=np.zeros(len(rows),int);h=0
        for v in idx.values():
            for a in range(0,len(v),block):
                g[v[a:a+block]]=h;h+=1
        rng=np.random.default_rng(433)
        ord0=np.argsort(np.argsort(g,kind='stable'))
        sims=np.array([score(nums[np.lexsort((rng.random(len(g)),g))[ord0]]) for _ in range(1999)])
        print(block,'target',sims[:,target].sum(),'global',sims.any(1).sum(),'of',len(sims))
