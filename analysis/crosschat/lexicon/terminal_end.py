from lex import *
for ed in ['ZL','IT']:
    data=[];c=defaultdict(Counter)
    for r in read(ed):
        if r.kind!='P0':continue
        for j,w in enumerate(r.words):
            if not j or not w or r.cuts[j-1]=='<->':continue
            pos='end' if j==len(r.words)-1 else 'gap' if r.cuts[j]=='<->' else 'pre' if j==len(r.words)-2 else 'mid'
            m=re.fullmatch('(.*a)([^a]*)',w)
            if not m:continue
            root,t=m.groups()
            c[pos][t]+=1
            if t in ['m','r','l','in','iin','n','i','y','']:
                data.append((r.q,r.p,pos,root,t,r.words[j-1],r.name))
    print(ed)
    for pos,d in c.items():print(pos,sum(d.values()),d.most_common(10))
    for pos in ['mid','end']:
        print(pos,[(t,sum(1 for q,p,h,u,v,a,l in data if h==pos and t==v and u=='da')) for t in ['m','r','l','in','iin']])
    labels=['r','l','in','iin'];out=[]
    for feature in ['root','left','left2']:
        for q in sorted({d[0] for d in data}):
            bag=defaultdict(Counter);pool=Counter();test=[]
            for b,p,h,u,t,a,l in data:
                if t not in labels+['m']:continue
                x={'root':u,'left':a,'left2':a[-2:]}[feature]
                if not x:continue
                if b!=q and h=='end' and t!='m':
                    bag[t][x]+=1;pool[x]+=1
                if b==q and h=='end':test.append((p,t,l,x))
            for p,t,l,x in test:
                prior=(pool[x]+.5)/(sum(pool.values())+.5*(len(pool)+1))
                probs=np.array([(bag[z][x]+100*prior)/(sum(bag[z].values())+100) for z in labels])
                out.append(dict(q=q,p=p,line=l,feature=feature,truth=t,value=x,**dict(zip(labels,np.log2(probs/probs.mean())))))
        for t in labels+['m']:
            vals=[r for r in out if r['truth']==t and r['feature']==feature]
            A=np.array([[r[z] for z in labels] for r in vals])
            print(feature,t,len(A),np.round(A.mean(0),3))
    write(D/(ed+'_terminal_end.tsv'),out)
