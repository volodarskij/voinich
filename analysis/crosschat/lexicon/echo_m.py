from lex import *
for ed in ['ZL','IT']:
    data=defaultdict(list);out=[]
    for r in read(ed):
        if r.kind!='P0':continue
        for i,w in enumerate(r.words):
            if not w:continue
            if i==len(r.words)-1:
                if not w.endswith('m')or len(w)<2:continue
                for d in [1,2,3]:
                    if i<d or not all(r.words[i-d:]) or any(c!='.'for c in r.cuts[i-d:]):continue
                    a=r.words[i-d]
                    if not a.startswith(w[:-1]):continue
                    if a[len(w)-1:] not in ('r','l','in','iin'):continue
                    data[r.q,r.lang,w[:-1]].append((d,a[len(w)-1:]))
                    out.append(dict(line=r.name,d=d,fragment=' '.join(r.words[i-d:]),alt=a[len(w)-1:]))
    print(ed,len(out),Counter((t['d'],t['alt'])for t in out))
    if out:write(D/(ed+'_echo.tsv'),out)
    rng=np.random.default_rng(108)
    groups=defaultdict(list)
    for r in read(ed):
        if r.kind!='P0' or len(r.words)<2 or not r.words[-2] or r.cuts[-1]!='.' or not r.words[-1]:continue
        groups[r.p].append((r.words[-2],r.words[-1]))
    for suffix in ('iin','in','r','l'):
        obs=0;null=np.zeros(9999);sites=[]
        for p,v in groups.items():
            a,b=zip(*v)
            ids={u:i for i,u in enumerate(sorted(set(a)))}
            x=np.array([ids[u]for u in a])
            t=np.array([ids.get(w[:-1]+suffix,-1)if len(w)>1 and w.endswith('m')else -1 for w in b])
            if not np.any(t>=0):continue
            obs+=sum(x==t);sites.extend([a[i] for i in np.where(x==t)[0]])
            null+=(rng.permuted(np.broadcast_to(x,(9999,len(x))),axis=1)==t).sum(1)
        print(ed,suffix,obs,round(null.mean(),2),(1+sum(null>=obs))/10000,Counter(sites))
