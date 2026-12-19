from lex import *
for ed in ['ZL','IT']:
    words=defaultdict(list)
    for r in read(ed):
        if r.kind=='P0' and len(r.words)>=2:
            for j in [0,1]:
                w=r.words[-1-j]
                if w:words[r.p,w].append((j,r.name))
    g=defaultdict(list);out=[]
    for (p,w),occ in words.items():
        for v,x in sorted(set((w[:k]+w[k+1:],x) for k,x in enumerate(w))):
            for a,l in occ:
                for b,m in words.get((p,v),[]):
                    if a==b or l==m:continue
                    kind=x if x in 'ei' else 'other'
                    g[kind].append(a)
                    out.append(dict(p=p,long=w,short=v,x=x,long_at=l,short_at=m,success=a))
    print(ed,[(k,sum(v),len(v))for k,v in g.items()])
    write(D/f'{ed}_edge.tsv',out)
