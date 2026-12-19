from lex import *
for ed in ['ZL','IT']:
    v=load(D/(ed+'_interrupt.tsv'))
    meta={r.name:r for r in read(ed) if r.kind=='P0'}
    words=defaultdict(list)
    for r in meta.values():
        for i,u in enumerate(r.words):
            if re.fullmatch('[^kt]*[kt][^kt]*',u):words[r.p,re.sub('[kt]','_',u),r.start,i==0].append(int('k' in u))
    for mode in ('plain','length','page','noncompound'):
        g=defaultdict(list)
        for t in v:
            r=meta[t['line']];mid=t['mid'];a=t['a'];b=t['b']
            if mode=='noncompound' and re.search('c[pf]h',mid):continue
            inds=[i for i in range(len(r.words)) if r.words[i:i+2+len(mid.split())]==[a,*mid.split(),b]]
            if len(inds)!=1:continue
            first=inds[0]==0
            left,right=[words[r.p,re.sub('[kt]','_',w),r.start,f] for w,f in [(a,first),(b,False)]]
            p,q=np.mean(left),np.mean(right)
            excess=int(t['match'])-(p*q+(1-p)*(1-q))
            group=(r.p if mode=='page' else (r.q,r.hand,r.ill,r.lang),r.start,first,min(len(mid.split()),4),len(mid)//4 if mode=='length' else 0)
            g[group].append((int(t['interrupt']),int(t['match']),excess))
        total=0;z=np.zeros(2);mobile=0
        for obs in g.values():
            a=np.array(obs);flag=a[:,0]==1
            if flag.all() or not flag.any():continue
            total+=sum(flag);mobile+=sum(a[flag,2]!=0)
            z+=sum(flag)*(a[flag,1:].mean(0)-a[~flag,1:].mean(0))
        print(ed,mode,total,mobile,np.round(z/total,4))
