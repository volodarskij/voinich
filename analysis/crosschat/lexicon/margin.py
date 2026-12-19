from lex import *
for ed in ['ZL','IT']:
    data=[];cache={}
    for t in load(D/(ed+'_end.tsv')):
        p=t['p']
        if p not in cache:
            f=fol(p)
            box={r[0]:r[3][2]/f['width'] for r in f['lines'] if r[1]=='P' and r[3]}
            cache[p]=box,np.quantile(list(box.values()),.9) if box else 1
        box,limit=cache[p]
        if t['line'] not in box:continue
        x=box[t['line']]
        data.append(dict(p=p,line=t['line'],w=t['w'],end=int(t['new']),m=int(t['w'].endswith('m')),x=x,slack=limit-x))
    write(D/(ed+'_margin.tsv'),data)
    rng=np.random.default_rng(744)
    for n in (1,10,20,40):
        g=defaultdict(list)
        for t in data:g[t['p'],int(n*t['x'])].append(t)
        obs=0;null=np.zeros(9999);mov=0
        for v in g.values():
            k=sum(t['end']for t in v);a=sum(t['m']for t in v)
            obs+=sum(t['end']*t['m'] for t in v)
            null+=rng.hypergeometric(k,len(v)-k,a,len(null))
            if 0<k<len(v) and 0<a<len(v):mov+=a
        print(ed,n,obs,round(null.mean(),2),mov,(1+sum(null<=obs))/10000)
    for e in [0,1]:
        for x,y in [(-1,0),(0,.03),(.03,.1),(.1,2)]:
            v=[t['m']for t in data if t['end']==e and x<=t['slack']<y]
            print(e,x,sum(v),len(v),round(np.mean(v),3))
