from lex import *
for ed in ['ZL','IT']:
    rows=read(ed,True)
    P=Counter(w for r in rows if r.kind=='P0' and r.q not in 'OS' for w in r.words if w)
    labels={r.name:''.join(r.words) for r in rows if r.kind in ['Lf','Lc'] and all(r.words)}
    ann=[{r['locus']:r for r in load(D.parents[1]/'stage30'/('annot_'+c+'.tsv'))} for c in 'ab']
    groups=defaultdict(list);rng=np.random.default_rng(413)
    for k,w in labels.items():
        if not all(k in a for a in ann):continue
        u,v=[a[k] for a in ann]
        if u['row']!=v['row'] or (u['kind']=='J')!=(v['kind']=='J') or 'X' in (u['kind'],v['kind']):continue
        groups[k.split('.')[0]].append((k,w,u['kind']=='J',u['row']))
    records=[]
    for mode in ('equal','equal_o','whole'):
        for method in ('absence','neighbours','compound'):
            panels=defaultdict(list)
            for page,z in groups.items():
                for k,w,jar,row in z:
                    if not jar:continue
                    other=[x for _,x,j,_ in z if not j and (mode=='whole' or len(x)==len(w)) and (mode!='equal_o' or x.startswith('o')==w.startswith('o'))]
                    if not other:continue
                    def f(x):
                        if method=='absence':return int(P[x]>0)
                        if method=='neighbours':return sum(P[t]>0 for t in edit(x))/len(edit(x))
                        return int(any(P[x[:i]] and P[x[i:]] for i in range(2,len(x)-1)))
                    vals=np.array([f(x) for x in other])
                    a=np.mean((vals>f(w))+.5*(vals==f(w)))
                    panels[page].append(a)
                    records.append(dict(id=k,word=w,row=row,mode=mode,method=method,score=a,n=len(vals)))
            print(ed,mode,method,len(panels),sum(map(len,panels.values())),round(np.mean([np.mean(v) for v in panels.values()]),3))
    write(D/(ed+'_jars.tsv'),records)
    for n in (1,2,3):
        sims=[]
        for page,z in groups.items():
            f=lambda w:{w[i:i+n] for i in range(len(w)-n+1)}
            jars=[(r,f(w))for _,w,j,r in z if j]
            target=[(r,f(w))for _,w,j,r in z if not j]
            if len(jars)<2:continue
            mat=np.array([[np.mean([len(x&v)/max(1,len(x|v)) for s,v in target if r==s]) if any(s==r for s,v in target) else 0 for r,_ in jars] for _,x in jars])
            perms=rng.permuted(np.broadcast_to(np.arange(len(jars)),(9999,len(jars))),axis=1)
            sims.append(np.r_[mat.trace()/len(jars),mat[np.arange(len(jars)),perms].mean(1)])
        s=np.mean(sims,0)
        print(ed,'jar-row',n,len(sims),s[0],s[1:].mean(),np.mean(s>=s[0]-1e-10))
