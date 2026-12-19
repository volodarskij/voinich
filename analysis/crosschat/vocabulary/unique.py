from test import *
tab=[]
for ed in ('ZL','IT'):
    loc=defaultdict(set)
    for r in read(ed):
        if r.kind=='P0':
            for w in r.words:
                if w:loc[w].add(r.name)
    tab.append(loc)
for r in load(D/'ZL_words.tsv'):
    p=r['leaf']
    for w in r['forms'].split():
        if all({a.split('.')[0] for a in t[w]}=={p+'r',p+'v'} for t in tab):
            print(p,w,*[','.join(sorted(t[w])) for t in tab],sep='\t')
pages=[r['leaf'] for r in load(D/'ZL_words.tsv')]
meta={r.p:(r.q,r.hand,r.lang,r.ill) for r in read('ZL') if r.kind=='P0'}
mat=np.zeros((55,55),int)
for w in tab[0].keys() & tab[1].keys():
    s,t=[{a.split('.')[0] for a in b[w]} for b in tab]
    if s!=t or len(s)!=2:continue
    for a in s:
        b=next(iter(s-{a}))
        if a.endswith('r') and b.endswith('v') and a[:-1] in pages and b[:-1] in pages:
            mat[pages.index(a[:-1]),pages.index(b[:-1])]+=1
rng=np.random.default_rng(411)
null=np.zeros(19999,int)
for key in sorted(set(meta[p+'r'] for p in pages)):
    g=[i for i,p in enumerate(pages) if meta[p+'r']==key]
    null+=mat[g,rng.permuted(np.broadcast_to(g,(19999,len(g))),axis=1)].sum(1)
print(mat.trace(),null.mean(),np.quantile(null,[.025,.975]),(1+sum(null>=mat.trace()))/20000,file=sys.stderr)
