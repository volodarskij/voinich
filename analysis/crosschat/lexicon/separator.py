from lex import *
for ed in ('ZL','IT'):
    lines=[r for r in read(ed) if r.kind=='P0']
    end=[];mid=[]
    for a,b in zip(lines,lines[1:]):
        if a.p==b.p and a.words[-1]:
            end.append(dict(p=a.p,line=a.name,w=a.words[-1],next=b.name,first=b.words[0],new=int(b.start),marked=int(a.end)))
    for a in lines:
        for i,(w,u) in enumerate(zip(a.words,a.words[1:])):
            if w and u and a.cuts[i]=='.':mid.append(dict(p=a.p,line=a.name,w=w,first=u,new=int(u[0] in 'pf')))
    write(D/(ed+'_end.tsv'),end)
    rng=np.random.default_rng(815)
    print(ed,'p/f first',Counter((a.start,a.words[0][:1] in ('p','f')) for a in lines if a.words[0]))
    def test(rows,tag,pred):
        groups=defaultdict(list)
        for t in rows:groups[t['p']].append(t)
        obs=0;null=np.zeros(19999);n=0;movable=0
        for g in groups.values():
            k=sum(pred(t) for t in g);h=sum(t['new']for t in g)
            if not k:continue
            obs+=sum(t['new']for t in g if pred(t));n+=k
            null+=rng.hypergeometric(h,len(g)-h,k,len(null))
            if 0<h<len(g) and k<len(g):movable+=k
        print(tag,obs,n,'movable',movable,'expected',round(null.mean(),2),'p',min(1,2*(1+min(sum(null<=obs),sum(null>=obs)))/20000))
    test(end,'positive',lambda t:t['marked'])
    for w in ['dam','s','dain','dal','daiin','m']:
        match=lambda t:t['w']==w if w!='m' else t['w'].endswith('m')
        test(end,w,match)
        if w=='dam':test([t for t in end if t['w'].endswith('m')],'dam vs m',match)
        test(mid,w+' internal',match)
