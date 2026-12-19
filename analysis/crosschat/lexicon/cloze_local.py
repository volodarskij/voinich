from lex import *
V={'dain','dal','s','dam','daiin','dar','dair'}
def run(ed):
    other={r.name:r for r in read('ZL' if ed=='IT' else 'IT') if r.kind=='P0'}
    T=[]
    for r in read(ed):
        if r.kind!='P0':continue
        for i in range(1,len(r.words)-1):
            a,x,b=r.words[i-1:i+2]
            if not a or not b or r.cuts[i-1:i+1]!=['.','.']:continue
            T.append((r.q,r.name,i,a,x,b))
    out=[]
    for q in sorted(set(t[0]for t in T)):
        both=defaultdict(Counter);left=defaultdict(Counter);right=defaultdict(Counter);prior=Counter();examples=defaultdict(list)
        for h,line,i,a,x,b in T:
            if h==q or not x:continue
            both[a,b][x]+=1;left[a][x]+=1;right[b][x]+=1;prior[x]+=1;examples[a,b].append(line)
        for h,line,i,a,x,b in T:
            if h!=q or len(both[a,b])!=1:continue
            guess=next(iter(both[a,b]));l=left[a];r=right[b];n=sum(l.values());m=sum(r.values())
            base=max(l.keys()|r.keys(),key=lambda z:(l[z]/n+r[z]/m,prior[z],z))
            words=other[line].words if line in other else []
            variants=[words[j] for j in range(1,len(words)-1) if words[j-1]==a and words[j+1]==b]
            out.append(dict(q=q,line=line,at=i+1,left=a,right=b,actual=x,guess=guess,base=base,prior=prior.most_common(1)[0][0],confirm='/'.join(variants),examples=','.join(examples[a,b])))
    write(D/(ed+'_cloze.tsv'),out)
    print(ed,'possible',len(T),'unknown',sum(not r['actual']for r in out))
    for mode in ('all','new','strict','shared'):
        v=[r for r in out if r['actual'] and (mode=='all' or mode=='shared' and r['confirm']==r['actual'] or mode in ('new','strict') and r['guess'] not in V and (mode=='new' or r['guess'] not in [r['left'],r['right']]))]
        print(mode,len(v),[sum(r[k]==r['actual']for r in v)for k in ('guess','base','prior')],len({(r['left'],r['right'])for r in v}))
for e in ('ZL','IT'):run(e)
