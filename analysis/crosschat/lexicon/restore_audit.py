from restore import *
from itertools import permutations,product
def audit(e,j,extra):
    vocab=['dain','dal','s','dam']+(['daiin','dar','dair'] if extra else [])
    rows,X,cols=dataset(e,j,vocab)
    y=np.eye(len(vocab))[[vocab.index(r['w']) for r in rows]]
    train=np.array([not r['outside'] for r in rows])
    opts=[];targets=[]
    for s in sorted(set(sheet[N:])):
        pp=[p for p,t in zip(pages,sheet) if t==s and Y[p]>=0]
        opts.append(sorted(set(permutations(Y[p] for p in pp))))
        targets.append(pp)
    print(e,j,extra,'n',len(list(product(*opts))))
    for use in ['01','012']:
        A=X[:,[i for i,c in enumerate(cols) if c[0] in use]]
        B=np.column_stack((A,X[:,cols.index('3heads')]))
        base=fit(A[train],y[train],A[~train])
        evals=np.vstack([np.column_stack((A[~train],np.full(sum(~train),k-1)))for k in range(3)])
        pred=fit(B[train],y[train],evals).reshape(3,sum(~train),len(vocab))
        gains=np.log2((y[~train]*pred).sum(2)/(y[~train]*base).sum(1))
        ps=np.array([r['p'] for r in rows if r['outside']]);g={p:gains[:,ps==p].mean(1)for p in sorted(set(ps))}
        obs=np.mean([v[Y[p]]for p,v in g.items()])
        null=[np.mean([g[p][h]for pp,xx in zip(targets,z)for p,h in zip(pp,xx)if p in g])for z in product(*opts)]
        print(use,round(obs,5),sum(v>=obs-1e-8 for v in null),len(null),'vary',[(p,Y[p],round(float(g[p][Y[p]]),3))for pp,op in zip(targets,opts)if len(op)>1 for p in pp if p in g])
for e,j in [('ZL',False),('IT',False),('ZL',True)]:
    for extra in [False,True]:audit(e,j,extra)
