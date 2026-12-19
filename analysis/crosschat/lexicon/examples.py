from lex import *
out=[]
for ed in ['ZL','IT']:
    c={r['page']:set() for r in load(D/(ed+'_seeds.tsv'))}
    for r in read(ed):
        if r.kind=='P0' and r.p in c:c[r.p].update(filter(None,r.words))
    out.append({(p,p[:-1]+'v',u,v) for p in c if p.endswith('r') and p[:-1]+'v' in c for u in c[p] for v,k in edit(u).items() if k=='e~' and v not in c[p] and v in c[p[:-1]+'v']})
rows=[dict(recto=p,verso=q,a=u,b=v) for p,q,u,v in sorted(set.intersection(*out))]
write(D/'examples.tsv',rows)
