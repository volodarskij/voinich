from image_test import *
from itertools import permutations,product
y=labels('heads')
gs=[np.where((sheet==s)&(y>=0))[0] for s in sorted(set(sheet))]
gs=[g for g in gs if len(set(y[g]))>1]
test=[g for g in gs if g[0]>=N]
def score(g,t,pred):
    return np.mean([.5+.5*np.sign((t[i]-t[j])*round(pred[g[i]]-pred[g[j]],9)) for i,j in combinations(range(len(g)),2) if t[i]!=t[j]])
for ed,j in [('ZL',False),('ZL',True),('IT',False)]:
    w=defaultdict(set)
    for r in read(ed,join=j):
        if r.kind=='P0':w[r.p].update(r.words)
    X=np.array([[float(a in w[p])for a in ['dain','dal','s','dam']] for p in pages])
    def fit(train):
        V=train/np.maximum(np.linalg.norm(train,axis=1,keepdims=True),1)
        coef=sum(V[g].T@(y[g]-y[g].mean())/len(g) for g in gs if g[0]<N)
        return V@coef,coef
    for omit in ['none','dain','dal','s','dam']:
        Z=X.copy()
        if omit!='none':Z[:,['dain','dal','s','dam'].index(omit)]=0
        pred,coef=fit(Z)
        obs=[score(g,y[g],pred) for g in test]
        vals=[np.mean([score(g,v,pred)for g,v in zip(test,t)])for t in product(*(sorted(set(permutations(y[g])))for g in test))]
        print(ed,j,omit,np.round(coef,3),obs,sum(z>=np.mean(obs)-1e-8 for z in vals),len(vals))
        if omit=='none':
            write(D/(ed+('_join' if j else '')+'_four.tsv'),[dict(p=pages[i],sheet=sheet[i],heads=y[i],tokens=' '.join(t for t,b in zip(['dain','dal','s','dam'],X[i]) if b),prediction=round(pred[i],5)) for g in test for i in g])
