from lex import *
for ed in ['ZL','IT']:
    rng=np.random.default_rng(108)
    for position in ('end','mid'):
        for fixed in ('page','quire'):
            groups=defaultdict(list)
            for r in read(ed):
                if r.kind!='P0':continue
                for j,(u,v) in enumerate(zip(r.words,r.words[1:])):
                    if (j==len(r.words)-2)!=(position=='end') or r.cuts[j]!='.':continue
                    a=re.fullmatch('(.*a)(iin|in|r|l)',u);b=re.fullmatch('(.*a)(iin|in|r|l|m)',v)
                    if a and b:groups[r.p if fixed=='page' else (r.q,r.lang),b[1]].append((b[2]=='m',a[2]=='iin' and a[1]==b[1]))
            obs=0;null=np.zeros(9999);move=0
            for v in groups.values():
                n=len(v);m=sum(a for a,b in v);i=sum(b for a,b in v)
                if not m or not i:continue
                obs+=sum(a and b for a,b in v);null+=rng.hypergeometric(m,n-m,i,len(null))
                move+=int(m<n and i<n)
            print(ed,position,fixed,obs,round(null.mean(),2),move,(1+sum(null>=obs))/10000)
