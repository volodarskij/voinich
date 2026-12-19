from lex import *
for ed in ['ZL','IT']:
    cases=defaultdict(list)
    for r in read(ed):
        if r.kind!='P0':continue
        prev=None
        for i,u in enumerate(r.words):
            if i and r.cuts[i-1]!='.':prev=None
            s=re.findall('[kt]',u)
            if not u or len(s)>1 or re.search('c[kt]h',u):prev=None;continue
            if not s:continue
            if prev is not None and i>prev+1:
                a=r.words[prev];b=r.words[i];middle=r.words[prev+1:i]
                if re.sub('[kt]','_',a)!=re.sub('[kt]','_',b) and not re.search('[pf]',a+b):
                    z=bool(re.search('[pf]',''.join(middle)))
                    match=int(('k' in a)==('k' in b))
                    cases[r.q,r.hand,r.ill,r.lang,r.start,prev==0,min(i-prev,5)].append((z,match,r.name,a,' '.join(middle),b))
            prev=i
    rng=np.random.default_rng(745);diff=0;total=0;null=np.zeros(9999);out=[]
    for group,obs in cases.items():
        n=len(obs);p=sum(o[0] for o in obs);h=sum(o[1] for o in obs)
        if not 0<p<n:continue
        m=sum(o[1] for o in obs if o[0])
        diff+=m-(h-m)*p/(n-p);total+=p
        fake=rng.hypergeometric(h,n-h,p,len(null))
        null+=fake-(h-fake)*p/(n-p)
        for z,match,line,a,mid,b in obs:out.append(dict(line=line,a=a,mid=mid,b=b,interrupt=int(z),match=match))
    print(ed,total,len(out),np.round([diff/total,*np.quantile(null/total,[.025,.975])],4),(1+sum(null<=diff+1e-10))/10000)
    write(D/(ed+'_interrupt.tsv'),out)
