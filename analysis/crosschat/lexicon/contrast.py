from lex import *
for ed in ['ZL','IT']:
    for train in ['','_end']:
        R=load(D/(ed+'_terminal'+train+'.tsv'))
        for f in ['root','left','left2']:
            rng=np.random.default_rng(42)
            for group in [('r','l'),('in','iin'),('m',)]:
                g=defaultdict(list)
                for r in R:
                    if r['feature']!=f or r['truth'] not in group:continue
                    a,b,c,d=[2**float(r[z]) for z in ('r','l','in','iin')]
                    g[r['q']].append(np.log2((a+b)/(c+d)))
                A=np.array([[sum(v),len(v)]for v in g.values()])
                s=A[rng.integers(len(A),size=(10000,len(A)))].sum(1)
                print(ed,train or 'mid',f,group[0],np.round([A[:,0].sum()/A[:,1].sum(),*np.quantile(s[:,0]/s[:,1],[.025,.975])],3))
